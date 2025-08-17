'use client';

import { getChapterAudioUrl } from '@/lib/api';
import { usePlayerStore } from '@/lib/usePlayerStore';
import { Button } from '@/components/ui/button';
import { Card, CardContent } from '@/components/ui/card';
import { Play, Pause } from 'lucide-react';

import { Chapter } from '@/lib/types';

interface ChapterListProps {
  chapters: Chapter[];
  bookId: string;
}

export default function ChapterList({ chapters, bookId }: ChapterListProps) {
  const { 
    chapterId: currentChapterId, 
    isPlaying, 
    setSrc, 
    play, 
    pause 
  } = usePlayerStore();

  const handlePlayChapter = async (chapter: Chapter) => {
    try {
      // If it's the same chapter and already playing, pause it
      if (currentChapterId === chapter.id && isPlaying) {
        pause();
        return;
      }

      // If it's the same chapter but paused, resume it
      if (currentChapterId === chapter.id && !isPlaying) {
        play();
        return;
      }

      // Load a new chapter
      const response = await getChapterAudioUrl(bookId, chapter.id);
      setSrc(response.presigned_url, chapter.id, bookId, chapter.title);
      play();
    } catch (error) {
      console.error('Failed to load chapter audio:', error);
    }
  };

  const isCurrentChapter = (chapterId: string) => currentChapterId === chapterId;
  const isCurrentChapterPlaying = (chapterId: string) => 
    isCurrentChapter(chapterId) && isPlaying;

  return (
    <div className="space-y-2">
      <h3 className="text-lg font-semibold mb-4">Chapters</h3>
      {chapters.map((chapter) => (
        <Card key={chapter.id} className={`transition-colors ${
          isCurrentChapter(chapter.id) ? 'bg-accent' : ''
        }`}>
          <CardContent className="p-4">
            <div className="flex items-center justify-between">
              <div className="flex-1">
                <div className="flex items-center gap-3">
                  <span className="text-sm font-medium text-muted-foreground">
                    Chapter {chapter.number}
                  </span>
                  <h4 className="font-medium">{chapter.title}</h4>
                </div>
              </div>
              
              <Button
                variant={isCurrentChapter(chapter.id) ? "default" : "outline"}
                size="sm"
                onClick={() => handlePlayChapter(chapter)}
                className="ml-4"
              >
                {isCurrentChapterPlaying(chapter.id) ? (
                  <Pause className="h-4 w-4" />
                ) : (
                  <Play className="h-4 w-4" />
                )}
                {isCurrentChapterPlaying(chapter.id) ? 'Pause' : 'Play'}
              </Button>
            </div>
          </CardContent>
        </Card>
      ))}
    </div>
  );
}
