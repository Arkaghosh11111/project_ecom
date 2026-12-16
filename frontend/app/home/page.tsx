'use client';
import Link from 'next/link';
import Head from 'next/head';
import Image from 'next/image';
import { useEffect, useState } from 'react';

const categories = [
  { name: 'Tees', slug: 'tees' },
  { name: 'Jackets', slug: 'jackets' },
  { name: 'Caps', slug: 'caps' },
  { name: 'Accessories', slug: 'accessories' },
  { name: 'Limited', slug: 'limited' },
];

export default function HomePage() {
  const [isLoggedIn, setIsLoggedIn] = useState(false);

  useEffect(() => {
    setIsLoggedIn(Boolean(localStorage.getItem('accessToken')));
  }, []);

  const handleLogout = () => {
    localStorage.removeItem('accessToken');
    localStorage.removeItem('refreshToken');
    localStorage.removeItem('firstName');
    localStorage.removeItem('lastName');
    localStorage.removeItem('checkoutProducts');
    setIsLoggedIn(false);
  };

  return (
    <>
      <Head>
        <title>Streetwear | Home</title>
      </Head>

      {/* Top Header */}
      <header className="flex justify-end bg-gray-500 p-10">
        <div className="flex gap-6">
          {isLoggedIn && (
            <>
              <Link href="/profile" className="px-4 py-2 border border-white rounded-lg text-white hover:bg-white hover:text-gray-700 transition">
                Profile
              </Link>
              <Link href="/wishlist" className="px-4 py-2 border border-white rounded-lg text-white hover:bg-white hover:text-gray-700 transition">
                Wishlist
              </Link>
              <button
                type="button"
                onClick={handleLogout}
                className="px-4 py-2 border border-white rounded-lg text-white hover:bg-white hover:text-gray-700 transition"
              >
                Logout
              </button>
            </>
          )}
          {!isLoggedIn && (
            <Link href="/login" className="px-4 py-2 text-white border border-white rounded-lg hover:bg-white hover:text-gray-700 transition">
              Login
            </Link>
          )}
        </div>
      </header>

      {/* Main Content */}
      <main
        className="p-4 min-h-screen"
        style={{
          backgroundImage:
        "url('https://images.unsplash.com/photo-1512436991641-6745cdb1723f?auto=format&fit=crop&w=1500&q=80')",
          backgroundSize: 'cover',
          backgroundPosition: 'center',
          opacity: 1.3,
        }}
      >
        {/* Hero Section */}
        <section className="text-center py-20 bg-amber-400 rounded-xl w-full mb-10 bg-opacity-90 shadow-2xl">
          <h1 className="text-4xl font-bold mb-4">Welcome to Streetwear</h1>
        
          <Link href="/products">
        <button className="px-6 py-3 bg-black text-white rounded-full hover:bg-gray-800 transition shadow-lg">
          View All Products
        </button>
          </Link>

          {/* Feature Boxes */}
          <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-6 mt-12 px-4 max-w-5xl mx-auto">
        {[
          { title: '🚚 Fast Delivery', desc: 'Get your order delivered within 2–4 days across major cities.' },
          { title: '🌟 Premium Quality', desc: 'Made with top-tier fabrics and attention to every stitch.' },
          { title: '🔥 Unique Designs', desc: 'Exclusive drops inspired by F1 speed and streetwear culture.' },
        ].map(({ title, desc }) => (
          <div key={title} className="bg-white rounded-xl p-6 shadow-xl hover:shadow-2xl transition">
            <h3 className="text-xl font-semibold mb-2 text-black">{title}</h3>
            <h3 className="text-black">{desc}</h3>
           
          </div>
        ))}
          </div>
        </section>


        {/* Outlet Locations */}
        <section className="bg-blacktransform transition-transform bg-opacity-80 rounded-xl p-8 my-10 shadow-2xl max-w-7xl mx-auto">
          

          {/* Available Cities */}
          <h3 className="text-xl font-bold text-green-700 mb-4">Available</h3>
          <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-6">
        {[
          { city: 'Delhi', image: '/images/1.jpg' },
          { city: 'Mumbai', image: '/images/3.webp' },
          { city: 'Kolkata', image: '/images/2.jpg' },
        ].map(({ city, image }) => (
          <div key={city} className="bg-gray-100 rounded-lg shadow-lg hover:shadow-2xl overflow-hidden transition">
            <Image
          src={image}
          alt={city}
          width={400}
          height={192}
          className="w-full h-48 object-cover"
            />
            <div className="p-4 text-center text-lg font-semibold text-gray-800">{city}</div>
          </div>
        ))}
          </div>
        </section>

       
        
        

        {/* Categories */}
        <section>
          <div className="inline-block bg-black rounded-xl px-6 py-2 mb-6">
            <h2 className="text-2xl font-semibold">Shop by Category</h2>
          </div>
          <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-5 gap-4">
            {categories.map((category) => (
              <Link
                key={category.slug}
                href="/products"
                className="block border-2 border-gray-300 rounded-xl p-6 text-center shadow-md transition-all duration-200 transform hover:-translate-y-1 hover:scale-105 hover:bg-amber-100 hover:border-amber-400 focus:outline-none focus:ring-2 focus:ring-amber-400 bg-white"
              >
                <div className="text-lg font-bold tracking-wide text-gray-800">
                  {category.name}
                </div>
              </Link>
            ))}
          </div>
        </section>

        
        {/* Testimonials */}
        <section className="relative bg-[url('/images/3.webp')] bg-cover bg-center bg-no-repeat rounded-xl p-8 my-10 shadow-md w-full max-w-6xl mx-auto">
          <div className="absolute inset-0 bg-opacity-40 rounded-xl" />
          <div className="relative z-10 text-white text-center">
            <h2 className="text-3xl font-bold">What Our Customers Say</h2>
            <div className="w-16 h-1 bg-amber-400 mx-auto mt-2 rounded-full" />
            <div className="grid md:grid-cols-3 gap-6 mt-8">
              {[
                { quote: "The quality is top-notch and the designs are always fresh. My go-to for streetwear!", author: 'Alex R.' },
                { quote: "Fast shipping and great customer service. Highly recommend!", author: 'Priya S.' },
                { quote: "Amazing variety and the limited editions are a must-have!", author: 'Jamal T.' },
              ].map(({ quote, author }) => (
                <div key={author} className="p-6 bg-white/20 backdrop-blur-sm rounded-lg shadow-md">
                  <blockquote className="border-l-4 border-amber-400 pl-4">
                    <p className="text-lg italic text-gray-800">"{quote}"</p>
                    <footer className="mt-2 text-right text-gray-200">— {author}</footer>
                  </blockquote>
                </div>
              ))}
            </div>
          </div>
        </section>


      </main>
      {/* Footer Section */}
      <footer className="bg-gray-900 text-gray-200 py-15">
        <div className="max-w-7xl mx-auto px-4 flex flex-col md:flex-row items-center justify-between gap-4">
          <div className="text-lg font-bold tracking-wide">Streetwear &copy; {new Date().getFullYear()}</div>
          
          <div className="flex gap-4">
            <a href="#" aria-label="Instagram" className="hover:text-amber-400 transition">
              <svg width="24" height="24" fill="currentColor" viewBox="0 0 24 24"><path d="M7.75 2h8.5A5.75 5.75 0 0 1 22 7.75v8.5A5.75 5.75 0 0 1 16.25 22h-8.5A5.75 5.75 0 0 1 2 16.25v-8.5A5.75 5.75 0 0 1 7.75 2zm0 1.5A4.25 4.25 0 0 0 3.5 7.75v8.5A4.25 4.25 0 0 0 7.75 20.5h8.5A4.25 4.25 0 0 0 20.5 16.25v-8.5A4.25 4.25 0 0 0 16.25 3.5h-8.5zm4.25 3.25a5.25 5.25 0 1 1 0 10.5 5.25 5.25 0 0 1 0-10.5zm0 1.5a3.75 3.75 0 1 0 0 7.5 3.75 3.75 0 0 0 0-7.5zm5.25.75a1 1 0 1 1-2 0 1 1 0 0 1 2 0z"/></svg>
            </a>
            <a href="#" aria-label="Facebook" className="hover:text-amber-400 transition">
              <svg width="24" height="24" fill="currentColor" viewBox="0 0 24 24"><path d="M22 12c0-5.522-4.478-10-10-10S2 6.478 2 12c0 5.019 3.676 9.163 8.438 9.877v-6.987h-2.54v-2.89h2.54V9.797c0-2.507 1.492-3.89 3.777-3.89 1.094 0 2.238.195 2.238.195v2.46h-1.26c-1.243 0-1.63.771-1.63 1.562v1.875h2.773l-.443 2.89h-2.33v6.987C18.324 21.163 22 17.019 22 12z"/></svg>
            </a>
            <a href="#" aria-label="Twitter" className="hover:text-amber-400 transition">
              <svg width="24" height="24" fill="currentColor" viewBox="0 0 24 24"><path d="M22.46 6c-.77.35-1.6.59-2.47.69a4.3 4.3 0 0 0 1.88-2.37c-.83.49-1.75.85-2.72 1.05A4.28 4.28 0 0 0 16.11 4c-2.37 0-4.29 1.92-4.29 4.29 0 .34.04.67.11.99C7.69 9.13 4.07 7.19 1.64 4.16c-.37.64-.58 1.38-.58 2.17 0 1.5.76 2.83 1.92 3.61-.71-.02-1.38-.22-1.97-.54v.05c0 2.09 1.49 3.83 3.47 4.23-.36.1-.74.16-1.13.16-.28 0-.54-.03-.8-.08.54 1.68 2.12 2.9 3.99 2.93A8.6 8.6 0 0 1 2 19.54a12.13 12.13 0 0 0 6.56 1.92c7.88 0 12.2-6.53 12.2-12.2 0-.19-.01-.38-.02-.57A8.72 8.72 0 0 0 24 4.59a8.48 8.48 0 0 1-2.54.7z"/></svg>
            </a>
          </div>
        </div>
      </footer>
    </>
  );
}
