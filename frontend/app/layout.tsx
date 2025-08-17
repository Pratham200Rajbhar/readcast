import type { Metadata } from 'next'
import { Inter } from 'next/font/google'
import AudioPlayer from '@/components/AudioPlayer'
import '@/styles/globals.css'

const inter = Inter({ subsets: ['latin'] })

export const metadata: Metadata = {
  title: 'ReadCast - AI Audiobook Platform',
  description: 'Transform your books into audiobooks with AI',
}

export default function RootLayout({
  children,
}: {
  children: React.ReactNode
}) {
  return (
    <html lang="en">
      <body className={inter.className}>
        <div className="min-h-screen bg-background">
          {children}
          <AudioPlayer />
        </div>
      </body>
    </html>
  )
}
