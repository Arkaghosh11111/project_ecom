'use client';

import Link from 'next/link';
import { useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import { authenticatedFetch } from '../../lib/authenticatedFetch';
import { API_BASE_URL } from '../../lib/api';
import { formatCurrency } from '../../lib/currency';

type Product = {
  id: number;
  name: string;
  description: string;
  price: string;
  stock: number;
};

export default function WishlistPage() {
  const [products, setProducts] = useState<Product[]>([]);
  const [isLoaded, setIsLoaded] = useState(false);
  const [error, setError] = useState('');
  const router = useRouter();

  useEffect(() => {
    const token = localStorage.getItem('accessToken');
    if (!token) {
      router.replace('/login');
      setIsLoaded(true);
      return;
    }

    const loadWishlist = async () => {
      try {
        const response = await authenticatedFetch(`${API_BASE_URL}/wishlist/`);
        if (!response.ok) {
          throw new Error('Unable to load your wishlist.');
        }

        const data: Product[] = await response.json();
        setProducts(data);
      } catch (loadError) {
        setError(
          loadError instanceof Error ? loadError.message : 'Unable to load your wishlist.',
        );
      } finally {
        setIsLoaded(true);
      }
    };

    void loadWishlist();
  }, [router]);

  const removeProduct = async (productId: number) => {
    const token = localStorage.getItem('accessToken');
    if (!token) {
      router.replace('/login');
      return;
    }

    setError('');
    try {
      const response = await authenticatedFetch(`${API_BASE_URL}/wishlist/${productId}/`, {
        method: 'DELETE',
      });
      if (!response.ok) {
        throw new Error('Unable to remove the product from your wishlist.');
      }

      setProducts((current) => current.filter((product) => product.id !== productId));
    } catch (removeError) {
      setError(
        removeError instanceof Error
          ? removeError.message
          : 'Unable to remove the product from your wishlist.',
      );
    }
  };

  return (
    <main className="min-h-screen bg-gray-50 px-4 py-10 text-gray-900 sm:px-8">
      <div className="mx-auto max-w-5xl">
        <Link href="/products" className="text-sm font-medium text-gray-600 hover:text-black">
          &larr; Back to products
        </Link>
        <header className="mb-8 mt-4">
          <h1 className="text-3xl font-bold sm:text-4xl">My Wishlist</h1>
          <p className="mt-2 text-gray-600">Products you have saved for later.</p>
        </header>

        {!isLoaded ? (
          <p role="status" className="py-12 text-center text-gray-600">
            Loading your wishlist...
          </p>
        ) : error ? (
          <p role="alert" className="rounded-lg bg-red-50 p-4 text-red-700">{error}</p>
        ) : products.length === 0 ? (
          <section className="rounded-xl bg-white p-8 text-center shadow-sm">
            <p className="text-gray-600">Your wishlist is empty.</p>
            <Link
              href="/products"
              className="mt-5 inline-block rounded-lg bg-black px-5 py-3 font-medium text-white hover:bg-gray-800"
            >
              Browse products
            </Link>
          </section>
        ) : (
          <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
            {products.map((product) => (
              <article key={product.id} className="rounded-xl bg-white p-6 shadow-sm">
                <h2 className="text-xl font-semibold">{product.name}</h2>
                <p className="mt-2 min-h-12 text-sm text-gray-600">{product.description}</p>
                <p className="mt-5 text-lg font-bold">
                  {formatCurrency(Number(product.price))}
                </p>
                <p className="mt-1 text-sm text-gray-500">
                  {product.stock > 0 ? `${product.stock} in stock` : 'Out of stock'}
                </p>
                <button
                  type="button"
                  onClick={() => removeProduct(product.id)}
                  className="mt-5 rounded-lg border border-gray-300 px-4 py-2 text-sm font-medium hover:bg-gray-100"
                >
                  Remove from wishlist
                </button>
              </article>
            ))}
          </div>
        )}
      </div>
    </main>
  );
}
