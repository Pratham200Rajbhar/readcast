import Protected from '@/components/Protected';
import UploadForm from '@/components/UploadForm';

export default function UploadPage() {
  return (
    <Protected>
      <div className="container mx-auto px-4 py-8">
        <div className="max-w-2xl mx-auto">
          <div className="text-center mb-8">
            <h1 className="text-3xl font-bold mb-2">Upload Book</h1>
            <p className="text-muted-foreground">
              Upload a book file to convert it into an audiobook
            </p>
          </div>
          
          <UploadForm />
        </div>
      </div>
    </Protected>
  );
}
