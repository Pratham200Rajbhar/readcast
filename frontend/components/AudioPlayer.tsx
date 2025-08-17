'use client';

import { useEffect, useRef, useState } from 'react';
import { usePlayerStore } from '@/lib/usePlayerStore';
import { Button } from '@/components/ui/button';
import { Progress } from '@/components/ui/progress';
import { Card, CardContent } from '@/components/ui/card';
import { Play, Pause, Volume2, VolumeX } from 'lucide-react';

export default function AudioPlayer() {
  const audioRef = useRef<HTMLAudioElement>(null);
  const [isMuted, setIsMuted] = useState(false);
  const progressIntervalRef = useRef<NodeJS.Timeout | null>(null);

  const {
    src,
    isPlaying,
    position,
    duration,
    volume,
    chapterTitle,
    play,
    pause,
    seek,
    setPosition,
    setDuration,
    setVolume,
    saveProgress,
  } = usePlayerStore();

  // Update audio element when src changes
  useEffect(() => {
    if (audioRef.current && src) {
      audioRef.current.src = src;
      audioRef.current.load();
    }
  }, [src]);

  // Handle play/pause state changes
  useEffect(() => {
    if (!audioRef.current) return;

    if (isPlaying) {
      audioRef.current.play().catch(console.error);
      // Start progress tracking
      progressIntervalRef.current = setInterval(() => {
        if (audioRef.current) {
          setPosition(audioRef.current.currentTime);
        }
      }, 1000);
    } else {
      audioRef.current.pause();
      // Stop progress tracking
      if (progressIntervalRef.current) {
        clearInterval(progressIntervalRef.current);
        progressIntervalRef.current = null;
      }
    }

    return () => {
      if (progressIntervalRef.current) {
        clearInterval(progressIntervalRef.current);
      }
    };
  }, [isPlaying, setPosition]);

  // Handle volume changes
  useEffect(() => {
    if (audioRef.current) {
      audioRef.current.volume = volume;
    }
  }, [volume]);

  // Handle seek changes
  useEffect(() => {
    if (audioRef.current && Math.abs(audioRef.current.currentTime - position) > 1) {
      audioRef.current.currentTime = position;
    }
  }, [position]);

  // Audio event handlers
  const handleLoadedMetadata = () => {
    if (audioRef.current) {
      setDuration(audioRef.current.duration);
    }
  };

  const handleTimeUpdate = () => {
    if (audioRef.current) {
      setPosition(audioRef.current.currentTime);
    }
  };

  const handleEnded = () => {
    pause();
    saveProgress();
  };

  const handleSeek = (value: number[]) => {
    const newTime = (value[0] / 100) * duration;
    seek(newTime);
  };

  const toggleMute = () => {
    setIsMuted(!isMuted);
    setVolume(isMuted ? 1 : 0);
  };

  const formatTime = (time: number) => {
    const minutes = Math.floor(time / 60);
    const seconds = Math.floor(time % 60);
    return `${minutes}:${seconds.toString().padStart(2, '0')}`;
  };

  // Auto-save progress every 30 seconds
  useEffect(() => {
    const interval = setInterval(() => {
      if (isPlaying) {
        saveProgress();
      }
    }, 30000);

    return () => clearInterval(interval);
  }, [isPlaying, saveProgress]);

  // Save progress on component unmount
  useEffect(() => {
    return () => {
      saveProgress();
    };
  }, [saveProgress]);

  if (!src) return null;

  return (
    <Card className="fixed bottom-0 left-0 right-0 border-t shadow-lg bg-background/95 backdrop-blur-sm z-50">
      <CardContent className="p-4">
        <audio
          ref={audioRef}
          onLoadedMetadata={handleLoadedMetadata}
          onTimeUpdate={handleTimeUpdate}
          onEnded={handleEnded}
          preload="metadata"
        />
        
        <div className="flex items-center space-x-4">
          {/* Play/Pause Button */}
          <Button
            variant="outline"
            size="icon"
            onClick={isPlaying ? pause : play}
          >
            {isPlaying ? (
              <Pause className="h-4 w-4" />
            ) : (
              <Play className="h-4 w-4" />
            )}
          </Button>

          {/* Chapter Info */}
          <div className="flex-1 min-w-0">
            <p className="text-sm font-medium truncate">
              {chapterTitle || 'Loading...'}
            </p>
            <div className="flex items-center space-x-2 mt-1">
              <span className="text-xs text-muted-foreground">
                {formatTime(position)}
              </span>
              <Progress 
                value={(position / duration) * 100} 
                className="flex-1 cursor-pointer"
                onClick={(e) => {
                  const rect = e.currentTarget.getBoundingClientRect();
                  const clickX = e.clientX - rect.left;
                  const percentage = clickX / rect.width;
                  const newTime = percentage * duration;
                  seek(newTime);
                }}
              />
              <span className="text-xs text-muted-foreground">
                {formatTime(duration)}
              </span>
            </div>
          </div>

          {/* Volume Control */}
          <div className="flex items-center space-x-2">
            <Button
              variant="ghost"
              size="icon"
              onClick={toggleMute}
            >
              {isMuted || volume === 0 ? (
                <VolumeX className="h-4 w-4" />
              ) : (
                <Volume2 className="h-4 w-4" />
              )}
            </Button>
          </div>
        </div>
      </CardContent>
    </Card>
  );
}
