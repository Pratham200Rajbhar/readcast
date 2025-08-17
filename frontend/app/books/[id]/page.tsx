'use client';

import { useEffect, useState } from 'react';
import { useParams } from 'next/navigation';
import Protected from '@/components/Protected';
import ChapterList from '@/components/ChapterList';
import { Button } from '@/components/ui/button';
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/card';
import { getBook, getProgress } from '@/lib/api';
import { BookDetail } from '@/lib/types';
import { usePlayerStore } from '@/lib/usePlayerStore';

export default function BookDetailsPage() {
  const params = useParams();
  const bookId = params.id as string;
  
  const [book, setBook] = useState<BookDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  
  const { setPosition } = usePlayerStore();

  useEffect(() => {
    const fetchBook = async () => {
      try {
        const bookData = await getBook(bookId);
        setBook(bookData);
        
        // Try to load progress if available
        try {
          const progress = await getProgress(bookId);
          if (progress.position_seconds > 0) {
            setPosition(progress.position_seconds);
          }
        } catch (progressError) {
          // Progress loading is optional, don't show error
        }
        
      } catch (err: any) {
        setError('Failed to load book details');
      } finally {
        setLoading(false);
      }
    };

    if (bookId) {
      fetchBook();
    }
  }, [bookId, setPosition]);

  if (loading) {
    return (
      <Protected>
        <div className="container mx-auto px-4 py-8">
          <div className="animate-pulse">
            <div className="h-8 bg-muted rounded w-1/3 mb-4"></div>
            <div className="h-4 bg-muted rounded w-1/2 mb-8"></div>
            <div className="space-y-4">
              {[...Array(5)].map((_, i) => (
                <div key={i} className="h-16 bg-muted rounded"></div>
              ))}
            </div>
          </div>
        </div>
      </Protected>
    );
  }

  if (error || !book) {
    return (
      <Protected>
        <div className="container mx-auto px-4 py-8">
          <div className="text-center py-12">
            <h2 className="text-2xl font-bold mb-4">
              {error || 'Book not found'}
            </h2>
            <Button onClick={() => window.history.back()}>
              Go Back
            </Button>
          </div>
        </div>
      </Protected>
    );
  }

  return (
    <Protected>
      <div className="container mx-auto px-4 py-8 pb-32">
        {/* Header */}
        <div className="mb-8">
          <Button 
            variant="outline" 
            onClick={() => window.history.back()}
            className="mb-4"
          >
            ← Back to Library
          </Button>
          
          <Card>
            <CardHeader>
              <CardTitle className="text-2xl">{book.title}</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="flex items-center gap-4">
                <div className="flex-1">
                  <p className="text-muted-foreground">
                    {book.chapters.length} chapters available
                  </p>
                  <p className="text-sm text-muted-foreground">
                    Status: {book.status}
                  </p>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Chapters */}
        {book.chapters.length > 0 ? (
          <ChapterList chapters={book.chapters} bookId={bookId} />
        ) : (
          <Card>
            <CardContent className="text-center py-12">
              <p className="text-muted-foreground">
                No chapters available for this book.
              </p>
            </CardContent>
          </Card>
        )}
      </div>
    </Protected>
  );
}
