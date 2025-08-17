import Link from 'next/link';
import { Card, CardHeader, CardTitle, CardContent, CardFooter } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { BookListItem } from '@/lib/types';

interface BookCardProps {
  book: BookListItem;
}

export default function BookCard({ book }: BookCardProps) {
  const getStatusColor = (status: string) => {
    switch (status) {
      case 'ready':
        return 'bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-300';
      case 'processing':
        return 'bg-yellow-100 text-yellow-800 dark:bg-yellow-900 dark:text-yellow-300';
      case 'failed':
        return 'bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-300';
      default:
        return 'bg-gray-100 text-gray-800 dark:bg-gray-900 dark:text-gray-300';
    }
  };

  return (
    <Card className="h-full">
      <CardHeader>
        <div className="flex items-start justify-between">
          <CardTitle className="text-lg line-clamp-2">{book.title}</CardTitle>
          <Badge className={getStatusColor(book.status)}>
            {book.status}
          </Badge>
        </div>
      </CardHeader>
      
      <CardContent>
        <p className="text-sm text-muted-foreground">
          Status: {book.status === 'ready' ? 'Ready to play' : 
                   book.status === 'processing' ? 'Processing...' : 
                   'Processing failed'}
        </p>
      </CardContent>

      <CardFooter>
        {book.status === 'ready' ? (
          <Link href={`/books/${book.id}`} className="w-full">
            <Button className="w-full">View Book</Button>
          </Link>
        ) : book.status === 'processing' ? (
          <Button disabled className="w-full">
            Processing...
          </Button>
        ) : (
          <Button variant="outline" className="w-full" disabled>
            Failed
          </Button>
        )}
      </CardFooter>
    </Card>
  );
}
