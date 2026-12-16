'use client';

import Link from 'next/link';
import { useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';

export default function ProfilePage() {
  const [isCheckingLogin, setIsCheckingLogin] = useState(true);
  const [firstName, setFirstName] = useState('');
  const [lastName, setLastName] = useState('');
  const router = useRouter();

  useEffect(() => {
    if (!localStorage.getItem('accessToken')) {
      router.replace('/login');
      return;
    }

    setFirstName(localStorage.getItem('firstName') ?? '');
    setLastName(localStorage.getItem('lastName') ?? '');
    setIsCheckingLogin(false);
  }, [router]);

  if (isCheckingLogin) {
    return <p role="status" className="p-8 text-center text-gray-600">Loading profile...</p>;
  }

  return (
    <main className="min-h-screen bg-gray-50 px-4 py-10 text-gray-900">
      <div className="mx-auto max-w-xl rounded-xl bg-white p-8 shadow-sm">
        <Link href="/home" className="text-sm font-medium text-gray-600 hover:text-black">
          &larr; Back to home
        </Link>
        <h1 className="mt-5 text-3xl font-bold">Profile</h1>
        <p className="mt-3 text-gray-600">You are logged in.</p>
        <dl className="mt-6 space-y-3">
          <div>
            <dt className="font-medium">First name</dt>
            <dd className="text-gray-600">{firstName || 'Not provided'}</dd>
          </div>
          <div>
            <dt className="font-medium">Last name</dt>
            <dd className="text-gray-600">{lastName || 'Not provided'}</dd>
          </div>
        </dl>
      </div>
    </main>
  );
}
