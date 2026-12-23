'use client';

import Link from 'next/link';
import Script from 'next/script';
import { useRouter } from 'next/navigation';
import { type FormEvent, useEffect, useState } from 'react';
import { authenticatedFetch } from '../../lib/authenticatedFetch';
import { API_BASE_URL } from '../../lib/api';
import { formatCurrency } from '../../lib/currency';

type PaymentMethod = 'razorpay' | 'cash_on_delivery';

type ShippingAddress = {
  shipping_full_name: string;
  shipping_phone: string;
  shipping_address_line1: string;
  shipping_address_line2: string;
  shipping_city: string;
  shipping_state: string;
  shipping_postal_code: string;
  shipping_country: string;
};

type Product = {
  id: number;
  name: string;
  description: string;
  price: string;
  stock: number;
  selectedSize?: string;
};

type PendingVerification = {
  order_id: number;
  razorpay_order_id: string;
  razorpay_payment_id: string;
  razorpay_signature: string;
};

type RazorpayResponse = Omit<PendingVerification, 'order_id'>;

type RazorpayCheckoutOptions = {
  key: string;
  amount: number;
  currency: string;
  name: string;
  description: string;
  order_id: string;
  config: {
    display: {
      blocks: {
        preferred: {
          name: string;
          instruments: { method: string }[];
        };
      };
      sequence: string[];
      preferences: { show_default_blocks: boolean };
    };
  };
  handler: (response: RazorpayResponse) => void;
  modal: { ondismiss: () => void };
};

type RazorpayCheckout = {
  open: () => void;
  on: (event: string, callback: (response: { error?: { description?: string } }) => void) => void;
};

declare global {
  interface Window {
    Razorpay?: new (options: RazorpayCheckoutOptions) => RazorpayCheckout;
  }
}

export default function PaymentPage() {
  const [products, setProducts] = useState<Product[]>([]);
  const [isLoaded, setIsLoaded] = useState(false);
  const [isOrderPlaced, setIsOrderPlaced] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [isGatewayLoaded, setIsGatewayLoaded] = useState(false);
  const [gatewayLoadError, setGatewayLoadError] = useState('');
  const [paymentMethod, setPaymentMethod] = useState<PaymentMethod>('razorpay');
  const [shippingAddress, setShippingAddress] = useState<ShippingAddress>({
    shipping_full_name: '',
    shipping_phone: '',
    shipping_address_line1: '',
    shipping_address_line2: '',
    shipping_city: '',
    shipping_state: '',
    shipping_postal_code: '',
    shipping_country: 'India',
  });
  const [confirmedPaymentMethod, setConfirmedPaymentMethod] = useState<PaymentMethod | null>(null);
  const [orderError, setOrderError] = useState('');
  const [orderId, setOrderId] = useState<number | null>(null);
  const [confirmedTotal, setConfirmedTotal] = useState<number | null>(null);
  const [pendingVerification, setPendingVerification] = useState<PendingVerification | null>(null);
  const router = useRouter();

  useEffect(() => {
    if (!localStorage.getItem('accessToken')) {
      router.replace('/login');
      setIsLoaded(true);
      return;
    }

    setProducts(
      JSON.parse(localStorage.getItem('checkoutProducts') ?? '[]') as Product[],
    );
    setIsLoaded(true);
  }, [router]);

  const total = products.reduce((sum, product) => sum + Number(product.price), 0);

  const updateShippingAddress = (field: keyof ShippingAddress, value: string) => {
    setShippingAddress((current) => ({ ...current, [field]: value }));
  };

  const placeCashOnDeliveryOrder = async () => {
    const token = localStorage.getItem('accessToken');
    if (!token) {
      router.replace('/login');
      return;
    }

    setIsSubmitting(true);
    setOrderError('');
    try {
      const response = await authenticatedFetch(`${API_BASE_URL}/orders/`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          product_ids: products.map((product) => product.id),
          product_sizes: Object.fromEntries(
            products.map((product) => [product.id, product.selectedSize ?? '']),
          ),
          shipping_address: shippingAddress,
        }),
      });
      const data = await response.json();
      if (!response.ok) {
        throw new Error(data.error || 'Unable to place your order.');
      }

      localStorage.removeItem('checkoutProducts');
      setOrderId(data.id);
      setConfirmedTotal(Number(data.total));
      setConfirmedPaymentMethod('cash_on_delivery');
      setIsOrderPlaced(true);
    } catch (submitError) {
      setOrderError(
        submitError instanceof Error ? submitError.message : 'Unable to place your order.',
      );
    } finally {
      setIsSubmitting(false);
    }
  };

  const verifyPayment = async (payment: PendingVerification) => {
    setIsSubmitting(true);
    setOrderError('');
    try {
      const response = await authenticatedFetch(`${API_BASE_URL}/payments/razorpay/verify/`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payment),
      });
      const data = await response.json();
      if (!response.ok) {
        throw new Error(data.error || 'Unable to confirm your payment.');
      }

      localStorage.removeItem('checkoutProducts');
      setOrderId(data.id);
      setConfirmedTotal(Number(data.total));
      setConfirmedPaymentMethod('razorpay');
      setPendingVerification(null);
      setIsOrderPlaced(true);
    } catch (verificationError) {
      setOrderError(
        `${verificationError instanceof Error ? verificationError.message : 'Unable to confirm your payment.'} Retry confirmation; do not start another payment.`,
      );
    } finally {
      setIsSubmitting(false);
    }
  };

  const startRazorpayPayment = async () => {
    if (pendingVerification) {
      await verifyPayment(pendingVerification);
      return;
    }

    if (!window.Razorpay) {
      setOrderError('Razorpay checkout is not available. Refresh the page and try again.');
      return;
    }

    setIsSubmitting(true);
    setOrderError('');
    try {
      const response = await authenticatedFetch(`${API_BASE_URL}/payments/razorpay/orders/`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          product_ids: products.map((product) => product.id),
          product_sizes: Object.fromEntries(
            products.map((product) => [product.id, product.selectedSize ?? '']),
          ),
          shipping_address: shippingAddress,
        }),
      });
      const data = await response.json();
      if (!response.ok) {
        throw new Error(data.error || 'Unable to start your payment.');
      }

      const checkout = new window.Razorpay({
        key: data.key_id,
        amount: data.amount,
        currency: data.currency,
        name: 'Streetwear',
        description: `Order #${data.id}`,
        order_id: data.razorpay_order_id,
        config: {
          display: {
            blocks: {
              preferred: {
                name: 'Pay using UPI, Netbanking or Card',
                instruments: [
                  { method: 'upi' },
                  { method: 'netbanking' },
                  { method: 'card' },
                ],
              },
            },
            sequence: ['block.preferred'],
            preferences: { show_default_blocks: false },
          },
        },
        handler: (gatewayResponse) => {
          void verifyPayment({ order_id: data.id, ...gatewayResponse });
        },
        modal: { ondismiss: () => setIsSubmitting(false) },
      });
      checkout.on('payment.failed', (failure) => {
        setOrderError(failure.error?.description || 'Payment failed. Please try again.');
        setIsSubmitting(false);
      });
      checkout.open();
    } catch (paymentError) {
      setOrderError(
        paymentError instanceof Error ? paymentError.message : 'Unable to start your payment.',
      );
      setIsSubmitting(false);
    }
  };

  const handleCheckout = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (paymentMethod === 'cash_on_delivery') {
      void placeCashOnDeliveryOrder();
    } else {
      void startRazorpayPayment();
    }
  };

  return (
    <main className="min-h-screen bg-gray-50 px-4 py-10 text-gray-900 sm:px-8">
      <Script
        src="https://checkout.razorpay.com/v1/checkout.js"
        strategy="afterInteractive"
        onLoad={() => setIsGatewayLoaded(true)}
        onError={() => setGatewayLoadError('Unable to load Razorpay checkout. Please refresh and try again.')}
      />
      <div className="mx-auto max-w-3xl">
        <Link href="/products" className="text-sm font-medium text-gray-600 hover:text-black">
          &larr; Back to products
        </Link>
        <h1 className="mb-2 mt-4 text-3xl font-bold">
          {isOrderPlaced ? 'Order confirmed' : 'Payment'}
        </h1>
        <p className="mb-8 text-gray-600">
          {isOrderPlaced
            ? 'Your order has been placed successfully.'
            : 'Review your selected items before checkout.'}
        </p>

        {!isLoaded ? (
          <p role="status" className="py-8 text-center text-gray-600">Loading your order...</p>
        ) : isOrderPlaced ? (
          <section aria-live="polite" className="rounded-xl bg-white p-8 text-center shadow-sm">
            <div className="mx-auto mb-4 flex h-14 w-14 items-center justify-center rounded-full bg-green-100 text-2xl text-green-700">
              &#10003;
            </div>
            <h2 className="text-xl font-semibold">
              {confirmedPaymentMethod === 'razorpay' ? 'Payment successful' : 'Cash on Delivery'}
            </h2>
            <p className="mt-2 text-gray-600">
              {orderId !== null && `Order #${orderId} - `}
              {confirmedPaymentMethod === 'razorpay'
                ? `Paid ${formatCurrency(confirmedTotal ?? total)} with Razorpay.`
                : `Pay ${formatCurrency(confirmedTotal ?? total)} in cash when your order arrives.`}
            </p>
            <div className="mt-4 text-sm text-gray-600">
              <p className="font-semibold text-gray-900">Delivery address</p>
              <p>{shippingAddress.shipping_full_name} · {shippingAddress.shipping_phone}</p>
              <p>{shippingAddress.shipping_address_line1}</p>
              {shippingAddress.shipping_address_line2 && (
                <p>{shippingAddress.shipping_address_line2}</p>
              )}
              <p>
                {shippingAddress.shipping_city}, {shippingAddress.shipping_state}{' '}
                {shippingAddress.shipping_postal_code}
              </p>
              <p>{shippingAddress.shipping_country}</p>
            </div>
            <p className="mt-2 text-gray-600">Your products will be delivered soon.</p>
            <Link
              href="/home"
              className="mt-6 inline-block rounded-lg bg-black px-5 py-3 font-medium text-white hover:bg-gray-800"
            >
              Continue shopping
            </Link>
          </section>
        ) : products.length === 0 ? (
          <div className="rounded-xl bg-white p-8 text-center shadow-sm">
            <p className="text-gray-600">You haven&apos;t selected any products to buy.</p>
            <Link
              href="/products"
              className="mt-5 inline-block rounded-lg bg-black px-5 py-3 font-medium text-white hover:bg-gray-800"
            >
              Browse products
            </Link>
          </div>
        ) : (
          <form onSubmit={handleCheckout} className="rounded-xl bg-white p-6 shadow-sm">
            <h2 className="mb-4 text-xl font-semibold">Order summary</h2>
            <ul className="divide-y divide-gray-200">
              {products.map((product) => (
                <li key={product.id} className="flex items-start justify-between gap-4 py-4">
                  <div>
                    <h3 className="font-medium">{product.name}</h3>
                    <p className="mt-1 text-sm text-gray-600">{product.description}</p>
                    {product.selectedSize && (
                      <p className="mt-1 text-sm text-gray-600">Size: {product.selectedSize}</p>
                    )}
                  </div>
                  <span className="whitespace-nowrap font-semibold">
                    {formatCurrency(Number(product.price))}
                  </span>
                </li>
              ))}
            </ul>
            <div className="mt-4 flex justify-between border-t border-gray-200 pt-4 text-lg font-bold">
              <span>Total</span>
              <span>{formatCurrency(total)}</span>
            </div>
            <fieldset className="mt-6 rounded-lg border border-gray-200 p-4">
              <legend className="px-1 font-semibold">Delivery address</legend>
              <div className="grid gap-4 sm:grid-cols-2">
                <label className="block text-sm font-medium text-gray-700">
                  Full name
                  <input
                    required
                    autoComplete="name"
                    value={shippingAddress.shipping_full_name}
                    onChange={(event) =>
                      updateShippingAddress('shipping_full_name', event.target.value)
                    }
                    className="mt-1 block w-full rounded-lg border border-gray-300 px-3 py-2"
                  />
                </label>
                <label className="block text-sm font-medium text-gray-700">
                  Phone number
                  <input
                    required
                    type="tel"
                    autoComplete="tel"
                    value={shippingAddress.shipping_phone}
                    onChange={(event) =>
                      updateShippingAddress('shipping_phone', event.target.value)
                    }
                    className="mt-1 block w-full rounded-lg border border-gray-300 px-3 py-2"
                  />
                </label>
                <label className="block text-sm font-medium text-gray-700 sm:col-span-2">
                  Address
                  <input
                    required
                    autoComplete="address-line1"
                    value={shippingAddress.shipping_address_line1}
                    onChange={(event) =>
                      updateShippingAddress('shipping_address_line1', event.target.value)
                    }
                    className="mt-1 block w-full rounded-lg border border-gray-300 px-3 py-2"
                  />
                </label>
                <label className="block text-sm font-medium text-gray-700 sm:col-span-2">
                  Apartment, suite, etc. (optional)
                  <input
                    autoComplete="address-line2"
                    value={shippingAddress.shipping_address_line2}
                    onChange={(event) =>
                      updateShippingAddress('shipping_address_line2', event.target.value)
                    }
                    className="mt-1 block w-full rounded-lg border border-gray-300 px-3 py-2"
                  />
                </label>
                <label className="block text-sm font-medium text-gray-700">
                  City
                  <input
                    required
                    autoComplete="address-level2"
                    value={shippingAddress.shipping_city}
                    onChange={(event) =>
                      updateShippingAddress('shipping_city', event.target.value)
                    }
                    className="mt-1 block w-full rounded-lg border border-gray-300 px-3 py-2"
                  />
                </label>
                <label className="block text-sm font-medium text-gray-700">
                  State
                  <input
                    required
                    autoComplete="address-level1"
                    value={shippingAddress.shipping_state}
                    onChange={(event) =>
                      updateShippingAddress('shipping_state', event.target.value)
                    }
                    className="mt-1 block w-full rounded-lg border border-gray-300 px-3 py-2"
                  />
                </label>
                <label className="block text-sm font-medium text-gray-700">
                  Postal code
                  <input
                    required
                    autoComplete="postal-code"
                    value={shippingAddress.shipping_postal_code}
                    onChange={(event) =>
                      updateShippingAddress('shipping_postal_code', event.target.value)
                    }
                    className="mt-1 block w-full rounded-lg border border-gray-300 px-3 py-2"
                  />
                </label>
                <label className="block text-sm font-medium text-gray-700">
                  Country
                  <input
                    required
                    autoComplete="country-name"
                    value={shippingAddress.shipping_country}
                    onChange={(event) =>
                      updateShippingAddress('shipping_country', event.target.value)
                    }
                    className="mt-1 block w-full rounded-lg border border-gray-300 px-3 py-2"
                  />
                </label>
              </div>
            </fieldset>
            <div className="mt-6 rounded-lg border border-gray-200 p-4">
              <p className="font-semibold">Payment method</p>
              <div className="mt-3 flex flex-col gap-3 sm:flex-row">
                <button
                  type="button"
                  aria-pressed={paymentMethod === 'razorpay'}
                  disabled={isSubmitting || pendingVerification !== null}
                  onClick={() => setPaymentMethod('razorpay')}
                  className={`rounded-lg border px-4 py-3 text-left ${paymentMethod === 'razorpay' ? 'border-black bg-gray-100' : 'border-gray-300'}`}
                >
                  <span className="block font-medium">Razorpay</span>
                  <span className="mt-1 block text-sm text-gray-600">Pay securely online in INR</span>
                </button>
                <button
                  type="button"
                  aria-pressed={paymentMethod === 'cash_on_delivery'}
                  disabled={isSubmitting || pendingVerification !== null}
                  onClick={() => setPaymentMethod('cash_on_delivery')}
                  className={`rounded-lg border px-4 py-3 text-left ${paymentMethod === 'cash_on_delivery' ? 'border-black bg-gray-100' : 'border-gray-300'}`}
                >
                  <span className="block font-medium">Cash on Delivery</span>
                  <span className="mt-1 block text-sm text-gray-600">Pay when your order arrives</span>
                </button>
              </div>
            </div>
            <button
              type="submit"
              disabled={isSubmitting || (paymentMethod === 'razorpay' && !isGatewayLoaded)}
              className="mt-6 w-full rounded-lg bg-amber-400 px-5 py-3 font-semibold text-black hover:bg-amber-300 disabled:cursor-wait disabled:opacity-60"
            >
              {isSubmitting
                ? pendingVerification
                  ? 'Confirming payment...'
                  : 'Opening checkout...'
                : pendingVerification
                  ? 'Retry payment confirmation'
                  : paymentMethod === 'razorpay'
                    ? 'Pay securely with Razorpay'
                    : 'Place order'}
            </button>
            {gatewayLoadError && paymentMethod === 'razorpay' && (
              <p role="alert" className="mt-3 text-center text-sm text-red-700">
                {gatewayLoadError}
              </p>
            )}
            {orderError && (
              <p role="alert" className="mt-3 text-center text-sm text-red-700">
                {orderError}
              </p>
            )}
            <p className="mt-3 text-center text-sm text-gray-500">
              Payments are securely processed by Razorpay. Prices are charged in INR.
            </p>
          </form>
        )}
      </div>
    </main>
  );
}
