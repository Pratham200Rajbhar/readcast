'use client';

import { useState } from 'react';
import { useRouter } from 'next/navigation';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/card';
import { uploadBook, pollStatus } from '@/lib/api';
import { Progress } from '@/components/ui/progress';

export default function UploadForm() {
  const [title, setTitle] = useState('');
  const [file, setFile] = useState<File | null>(null);
  const [isUploading, setIsUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [status, setStatus] = useState('');
  const [error, setError] = useState('');
  
  const router = useRouter();

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const selectedFile = e.target.files?.[0];
    if (selectedFile) {
      setFile(selectedFile);
      // Auto-generate title from filename if not provided
      if (!title) {
        const fileName = selectedFile.name.replace(/\.[^/.]+$/, '');
        setTitle(fileName);
      }
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file) return;

    setIsUploading(true);
    setError('');
    setStatus('Uploading file...');

    try {
      const formData = new FormData();
      formData.append('file', file);
      if (title) {
        formData.append('title', title);
      }

      const uploadResponse = await uploadBook(formData);
      const taskId = uploadResponse.task_id;
      
      setStatus('Processing book...');
      
      // Poll for status updates
      const pollInterval = setInterval(async () => {
        try {
          const statusResponse = await pollStatus(taskId);
          
          if (statusResponse.progress !== undefined) {
            setUploadProgress(statusResponse.progress);
          }
          
          if (statusResponse.status === 'completed' && statusResponse.book_id) {
            clearInterval(pollInterval);
            setStatus('Complete! Redirecting...');
            setTimeout(() => {
              router.push(`/books/${statusResponse.book_id}`);
            }, 1000);
          } else if (statusResponse.status === 'failed') {
            clearInterval(pollInterval);
            setError(statusResponse.error || 'Processing failed');
            setIsUploading(false);
          } else {
            setStatus(`Status: ${statusResponse.status}`);
          }
        } catch (error) {
          clearInterval(pollInterval);
          setError('Failed to check processing status');
          setIsUploading(false);
        }
      }, 5000); // Poll every 5 seconds

    } catch (err: any) {
      setError(err.response?.data?.message || 'Upload failed');
      setIsUploading(false);
    }
  };

  const acceptedFileTypes = '.pdf,.docx,.epub,.txt';

  return (
    <div className="max-w-md mx-auto">
      <Card>
        <CardHeader>
          <CardTitle>Upload Book</CardTitle>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit} className="space-y-4">
            <div className="space-y-2">
              <Label htmlFor="title">Title (Optional)</Label>
              <Input
                id="title"
                type="text"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="Book title will be auto-detected"
                disabled={isUploading}
              />
            </div>
            
            <div className="space-y-2">
              <Label htmlFor="file">File *</Label>
              <Input
                id="file"
                type="file"
                accept={acceptedFileTypes}
                onChange={handleFileChange}
                required
                disabled={isUploading}
              />
              <p className="text-xs text-muted-foreground">
                Supported formats: PDF, DOCX, EPUB, TXT
              </p>
            </div>

            {isUploading && (
              <div className="space-y-2">
                <div className="flex justify-between text-sm">
                  <span>{status}</span>
                  <span>{uploadProgress}%</span>
                </div>
                <Progress value={uploadProgress} />
              </div>
            )}

            {error && (
              <div className="text-sm text-destructive bg-destructive/10 p-3 rounded-md">
                {error}
                <Button
                  type="button"
                  variant="link"
                  className="p-0 h-auto ml-2 text-destructive"
                  onClick={() => {
                    setError('');
                    setIsUploading(false);
                    setUploadProgress(0);
                  }}
                >
                  Try again
                </Button>
              </div>
            )}

            <Button type="submit" className="w-full" disabled={!file || isUploading}>
              {isUploading ? 'Processing...' : 'Upload Book'}
            </Button>
          </form>
        </CardContent>
      </Card>
    </div>
  );
}
