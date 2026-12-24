'use client';

import Link from 'next/link';
import Image from 'next/image';
import { useRouter } from 'next/navigation';
import { useEffect, useState } from 'react';
import { authenticatedFetch } from '../../lib/authenticatedFetch';
import { API_BASE_URL } from '../../lib/api';
import { formatCurrency } from '../../lib/currency';

type Product = {
  id: number;
  name: string;
  description: string;
  price: string;
  stock: number;
  image_url?: string;
  sizes: string[];
  category_id?: number | null;
  category_name?: string | null;
  size_prices?: Record<string, string>;
  size_stocks?: Record<string, number | string>;
  size_options?: Array<{ size: string; price: string; stock: number }>;
  selectedSize?: string;
};

export default function ProductsPage() {
  const [products, setProducts] = useState<Product[]>([]);
  const [selectedProducts, setSelectedProducts] = useState<Product[]>([]);
  const [wishlistProducts, setWishlistProducts] = useState<Product[]>([]);
  const [selectedSizes, setSelectedSizes] = useState<Record<number, string>>({});
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState('');
  const [wishlistError, setWishlistError] = useState('');
  const router = useRouter();
  const canShowProducts = !isLoading && !error;
  const hasDemoProducts = products.some((product) => product.id < 0);
  const displayedProducts = products;

  useEffect(() => {
    setSelectedProducts(
      JSON.parse(localStorage.getItem('checkoutProducts') ?? '[]') as Product[],
    );

    const loadProducts = async () => {
      try {
        const response = await fetch(`${API_BASE_URL}/products/`);
        if (!response.ok) {
          throw new Error('Unable to load products. Please try again later.');
        }

        const data: Product[] = await response.json();
        setProducts(data);
        setSelectedSizes(
          Object.fromEntries(
            data.map((product) => [product.id, product.sizes[0] ?? '']),
          ),
        );
      } catch (loadError) {
        setError(
          loadError instanceof Error
            ? loadError.message
            : 'Unable to load products. Please try again later.',
        );
      } finally {
        setIsLoading(false);
      }
    };

    const loadWishlist = async () => {
      const token = localStorage.getItem('accessToken');
      if (!token) {
        setWishlistProducts([]);
        return;
      }

      try {
        const response = await authenticatedFetch(`${API_BASE_URL}/wishlist/`);
        if (!response.ok) {
          throw new Error('Unable to load your wishlist.');
        }

        const data: Product[] = await response.json();
        setWishlistProducts(data);
      } catch (loadError) {
        setWishlistError(
          loadError instanceof Error ? loadError.message : 'Unable to load your wishlist.',
        );
      }
    };

    void loadProducts();
    void loadWishlist();
  }, []);

  const togglePurchase = (product: Product) => {
    const selectedSize = selectedSizes[product.id] ?? product.sizes[0] ?? '';
    const productWithSize = {
      ...product,
      selectedSize,
      price: getSelectedPrice(product, selectedSize),
    };
    const nextProducts = selectedProducts.some((item) => item.id === product.id)
      ? selectedProducts.filter((item) => item.id !== product.id)
      : [...selectedProducts, productWithSize];

    setSelectedProducts(nextProducts);
    localStorage.setItem('checkoutProducts', JSON.stringify(nextProducts));
  };

  const handlePurchaseClick = (product: Product) => {
    if (!localStorage.getItem('accessToken')) {
      router.push('/login');
      return;
    }

    togglePurchase(product);
  };

  const getSelectedPrice = (product: Product, size: string) => {
    const option = product.size_options?.find((item) => item.size === size);
    if (option) return option.price;
    if (product.size_prices && size in product.size_prices) {
      return product.size_prices[size];
    }
    return product.price;
  };

  const getSelectedStock = (product: Product, size: string) => {
    const option = product.size_options?.find((item) => item.size === size);
    if (option) return option.stock;
    const sizeStock = product.size_stocks?.[size];
    return sizeStock === undefined ? product.stock : Number(sizeStock);
  };

  const handleSizeChange = (product: Product, size: string) => {
    setSelectedSizes((current) => ({ ...current, [product.id]: size }));
    setSelectedProducts((current) => {
      if (!current.some((item) => item.id === product.id)) return current;
      const next = current.map((item) =>
        item.id === product.id
          ? { ...item, selectedSize: size, price: getSelectedPrice(product, size) }
          : item,
      );
      localStorage.setItem('checkoutProducts', JSON.stringify(next));
      return next;
    });
  };

  const handleWishlistClick = async (product: Product) => {
    const token = localStorage.getItem('accessToken');
    if (!token) {
      router.push('/login');
      return;
    }

    const isInWishlist = wishlistProducts.some((item) => item.id === product.id);
    setWishlistError('');

    try {
      const response = await authenticatedFetch(
        isInWishlist
          ? `${API_BASE_URL}/wishlist/${product.id}/`
          : `${API_BASE_URL}/wishlist/`,
        {
          method: isInWishlist ? 'DELETE' : 'POST',
          headers: isInWishlist ? undefined : { 'Content-Type': 'application/json' },
          ...(isInWishlist ? {} : { body: JSON.stringify({ product_id: product.id }) }),
        },
      );
      if (!response.ok) {
        throw new Error('Unable to update your wishlist.');
      }

      setWishlistProducts((current) =>
        isInWishlist
          ? current.filter((item) => item.id !== product.id)
          : [...current, product],
      );
    } catch (wishlistUpdateError) {
      setWishlistError(
        wishlistUpdateError instanceof Error
          ? wishlistUpdateError.message
          : 'Unable to update your wishlist.',
      );
    }
  };

  return (
    <main className="min-h-screen bg-gray-50 px-4 py-10 text-gray-900 sm:px-8">
      <div className="mx-auto max-w-7xl">
        <Link href="/home" className="text-sm font-medium text-gray-600 hover:text-black">
          &larr; Back to home
        </Link>

        <header className="mb-8 mt-4">
          <h1 className="text-3xl font-bold sm:text-4xl">All Products</h1>
          <p className="mt-2 text-gray-600">Browse the latest from Streetwear.</p>
          <p className="mt-2 text-sm text-gray-600">
            <Link href="/wishlist" className="font-medium text-gray-800 hover:underline">
              View wishlist ({wishlistProducts.length})
            </Link>
          </p>
        </header>

        {isLoading ? (
          <p role="status" className="py-12 text-center text-gray-600">Loading products...</p>
        ) : error ? (
          <p role="alert" className="rounded-lg bg-red-50 p-4 text-red-700">{error}</p>
        ) : (
          <>
            {canShowProducts && hasDemoProducts && (
              <p className="mb-5 rounded-lg bg-amber-50 p-4 text-sm text-amber-900">
                Store products and demo products are shown together.
              </p>
            )}
            {wishlistError && (
              <p role="alert" className="mb-5 rounded-lg bg-red-50 p-4 text-red-700">
                {wishlistError}
              </p>
            )}
            <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
              {displayedProducts.map((product) => (
                <article key={product.id} className="rounded-xl bg-white p-6 shadow-sm">
                  {product.id < 0 && (
                    <span className="mb-3 inline-block rounded-full bg-amber-100 px-3 py-1 text-xs font-medium text-amber-900">
                      Demo
                    </span>
                  )}
                  {product.image_url ? (
                    <Image
                      src={product.image_url}
                      alt={product.name}
                      width={640}
                      height={480}
                      unoptimized
                      className="mb-4 aspect-[4/3] w-full rounded-lg object-cover"
                    />
                  ) : (
                    <div
                      aria-label={`No image available for ${product.name}`}
                      className="mb-4 flex aspect-[4/3] items-center justify-center rounded-lg bg-gray-100 text-sm text-gray-500"
                    >
                      No image
                    </div>
                  )}
                  <h2 className="text-xl font-semibold">{product.name}</h2>
                  {product.category_name && (
                    <p className="mt-1 text-sm font-medium text-amber-700">
                      {product.category_name}
                    </p>
                  )}
                  <p className="mt-2 min-h-12 text-sm text-gray-600">{product.description}</p>
                  {product.sizes.length > 0 && (
                    <label className="mt-4 block text-sm font-medium text-gray-700">
                      Size
                      <select
                        value={selectedSizes[product.id] ?? ''}
                        onChange={(event) => handleSizeChange(product, event.target.value)}
                        className="mt-1 block w-full rounded-lg border border-gray-300 bg-white px-3 py-2"
                      >
                        {product.sizes.map((size) => (
                          <option key={size} value={size}>{size}</option>
                        ))}
                      </select>
                    </label>
                  )}
                  <p className="mt-5 text-lg font-bold">
                    {formatCurrency(Number(getSelectedPrice(
                      product,
                      selectedSizes[product.id] ?? product.sizes[0] ?? '',
                    )))}
                  </p>
                  <p className="mt-1 text-sm text-gray-500">
                    {getSelectedStock(
                      product,
                      selectedSizes[product.id] ?? product.sizes[0] ?? '',
                    ) > 0
                      ? `${getSelectedStock(
                        product,
                        selectedSizes[product.id] ?? product.sizes[0] ?? '',
                      )} in stock`
                      : 'Out of stock'}
                  </p>
                  <div className="mt-5 flex flex-wrap gap-2">
                    <button
                      type="button"
                      onClick={() => handlePurchaseClick(product)}
                      disabled={getSelectedStock(
                        product,
                        selectedSizes[product.id] ?? product.sizes[0] ?? '',
                      ) <= 0}
                      className="rounded-lg bg-black px-4 py-2 text-sm font-medium text-white hover:bg-gray-800 disabled:cursor-not-allowed disabled:bg-gray-400"
                    >
                      {selectedProducts.some((item) => item.id === product.id)
                        ? 'Remove from purchase'
                        : 'Buy'}
                    </button>
                    <button
                      type="button"
                      onClick={() => handleWishlistClick(product)}
                      aria-pressed={wishlistProducts.some((item) => item.id === product.id)}
                      className="rounded-lg border border-gray-300 px-4 py-2 text-sm font-medium hover:bg-gray-100"
                    >
                      {wishlistProducts.some((item) => item.id === product.id)
                        ? 'Remove from wishlist'
                        : 'Add to wishlist'}
                    </button>
                  </div>
                </article>
              ))}
            </div>
          </>
        )}
      </div>
      {selectedProducts.length > 0 && (
        <div className="fixed inset-x-0 bottom-0 border-t border-gray-200 bg-white/95 p-4 shadow-lg backdrop-blur">
          <div className="mx-auto flex max-w-7xl items-center justify-between gap-4">
            <p className="font-medium">
              {selectedProducts.length} product{selectedProducts.length === 1 ? '' : 's'} selected
            </p>
            <button
              type="button"
              onClick={() => router.push('/payment')}
              className="rounded-lg bg-amber-400 px-5 py-3 font-semibold text-black hover:bg-amber-300"
            >
              Proceed to payment
            </button>
          </div>
        </div>
      )}
    </main>
  );
}
