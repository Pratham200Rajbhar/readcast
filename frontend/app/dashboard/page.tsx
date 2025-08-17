'use client';

import { useEffect, useState } from 'react';
import Link from 'next/link';
import Protected from '@/components/Protected';
import BookCard from '@/components/BookCard';
import { Button } from '@/components/ui/button';
import { getBooks } from '@/lib/api';
import { BookListItem } from '@/lib/types';
import { useAuthStore } from '@/lib/useAuthStore';

export default function DashboardPage() {
  const [books, setBooks] = useState<BookListItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const { clearToken } = useAuthStore();

  useEffect(() => {
    const fetchBooks = async () => {
      try {
        const booksResponse = await getBooks();
        setBooks(booksResponse.books);
      } catch (err: any) {
        setError('Failed to load books');
      } finally {
        setLoading(false);
      }
    };

    fetchBooks();
  }, []);

  const handleLogout = () => {
    clearToken();
    window.location.href = '/';
  };

  return (
    <Protected>
      <div className="container mx-auto px-4 py-8">
        {/* Header */}
        <div className="flex justify-between items-center mb-8">
          <div>
            <h1 className="text-3xl font-bold">My Library</h1>
            <p className="text-muted-foreground">Your audiobook collection</p>
          </div>
          <div className="flex gap-4">
            <Link href="/upload">
              <Button>Upload Book</Button>
            </Link>
            <Button variant="outline" onClick={handleLogout}>
              Logout
            </Button>
          </div>
        </div>

        {/* Loading State */}
        {loading && (
          <div className="grid grid-cols-1 md:grid-cols-3 lg:grid-cols-4 gap-6">
            {[...Array(8)].map((_, i) => (
              <div key={i} className="h-48 bg-muted animate-pulse rounded-lg"></div>
            ))}
          </div>
        )}

        {/* Error State */}
        {error && (
          <div className="text-center py-12">
            <p className="text-destructive mb-4">{error}</p>
            <Button onClick={() => window.location.reload()}>
              Try Again
            </Button>
          </div>
        )}

        {/* Empty State */}
        {!loading && !error && books.length === 0 && (
          <div className="text-center py-12">
            <div className="max-w-md mx-auto">
              <h3 className="text-xl font-semibold mb-2">No books yet</h3>
              <p className="text-muted-foreground mb-6">
                Upload your first book to get started with ReadCast.
              </p>
              <Link href="/upload">
                <Button>Upload Your First Book</Button>
              </Link>
            </div>
          </div>
        )}

        {/* Books Grid */}
        {!loading && !error && books.length > 0 && (
          <div className="grid grid-cols-1 md:grid-cols-3 lg:grid-cols-4 gap-6">
            {books.map((book) => (
              <BookCard key={book.book_id} book={book} />
            ))}
          </div>
        )}
      </div>
    </Protected>
  );
}
