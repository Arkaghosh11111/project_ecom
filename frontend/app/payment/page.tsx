'use client';

import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { useEffect, useState } from 'react';
import { authenticatedFetch } from '../../lib/authenticatedFetch';
import { API_BASE_URL } from '../../lib/api';

type Product = {
  id: number;
  name: string;
  description: string;
  price: string;
  stock: number;
};

export default function PaymentPage() {
  const [products, setProducts] = useState<Product[]>([]);
  const [isLoaded, setIsLoaded] = useState(false);
  const [isOrderPlaced, setIsOrderPlaced] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [orderError, setOrderError] = useState('');
  const [orderId, setOrderId] = useState<number | null>(null);
  const [confirmedTotal, setConfirmedTotal] = useState<number | null>(null);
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

  const placeOrder = async () => {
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
        body: JSON.stringify({ product_ids: products.map((product) => product.id) }),
      });
      const data = await response.json();
      if (!response.ok) {
        throw new Error(data.error || 'Unable to place your order.');
      }

      localStorage.removeItem('checkoutProducts');
      setOrderId(data.id);
      setConfirmedTotal(Number(data.total));
      setIsOrderPlaced(true);
    } catch (submitError) {
      setOrderError(
        submitError instanceof Error ? submitError.message : 'Unable to place your order.',
      );
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <main className="min-h-screen bg-gray-50 px-4 py-10 text-gray-900 sm:px-8">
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
            <h2 className="text-xl font-semibold">Cash on Delivery</h2>
            <p className="mt-2 text-gray-600">
              {orderId !== null && `Order #${orderId} - `}
              Pay {(confirmedTotal ?? total).toFixed(2)} in cash when your order arrives.
            </p>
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
          <section className="rounded-xl bg-white p-6 shadow-sm">
            <h2 className="mb-4 text-xl font-semibold">Order summary</h2>
            <ul className="divide-y divide-gray-200">
              {products.map((product) => (
                <li key={product.id} className="flex items-start justify-between gap-4 py-4">
                  <div>
                    <h3 className="font-medium">{product.name}</h3>
                    <p className="mt-1 text-sm text-gray-600">{product.description}</p>
                  </div>
                  <span className="whitespace-nowrap font-semibold">
                    ${Number(product.price).toFixed(2)}
                  </span>
                </li>
              ))}
            </ul>
            <div className="mt-4 flex justify-between border-t border-gray-200 pt-4 text-lg font-bold">
              <span>Total</span>
              <span>${total.toFixed(2)}</span>
            </div>
            <div className="mt-6 rounded-lg border border-gray-200 p-4">
              <p className="font-semibold">Payment method</p>
              <p className="mt-2 text-gray-700">Cash on Delivery</p>
              <p className="mt-1 text-sm text-gray-600">
                Pay in cash when your order arrives.
              </p>
            </div>
            <button
              type="button"
              onClick={placeOrder}
              disabled={isSubmitting}
              className="mt-6 w-full rounded-lg bg-amber-400 px-5 py-3 font-semibold text-black hover:bg-amber-300 disabled:cursor-wait disabled:opacity-60"
            >
              {isSubmitting ? 'Placing order...' : 'Place order'}
            </button>
            {orderError && (
              <p role="alert" className="mt-3 text-center text-sm text-red-700">
                {orderError}
              </p>
            )}
            <p className="mt-3 text-center text-sm text-gray-500">
              Demo checkout only. The order is recorded, but no payment is processed.
            </p>
          </section>
        )}
      </div>
    </main>
  );
}
