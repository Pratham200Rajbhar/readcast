# ReadCast Frontend

A Next.js 14 application for the ReadCast AI Audiobook Platform. This frontend allows users to upload books, manage their audiobook library, and stream AI-generated audiobook content.

## Features

- 🔐 **Authentication**: Secure login/signup with JWT tokens
- 📚 **Book Management**: Upload and manage your book library
- 🎧 **Audio Streaming**: Stream AI-generated audiobooks with chapter navigation
- 📱 **Responsive Design**: Mobile-first design with dark mode support
- 💾 **Progress Tracking**: Automatic bookmark saving and syncing
- ⚡ **Real-time Updates**: Live upload progress and processing status

## Tech Stack

- **Next.js 14** with App Router
- **TypeScript** for type safety
- **TailwindCSS** for styling
- **shadcn/ui** for UI components
- **Zustand** for state management
- **Axios** for API communication

## Getting Started

### Prerequisites

- Node.js 18+ 
- npm or yarn
- Backend API running (see backend documentation)

### Installation

1. Clone the repository
2. Install dependencies:
   ```bash
   npm install
   ```

3. Set up environment variables:
   ```bash
   cp .env.example .env.local
   ```
   Update `NEXT_PUBLIC_API_BASE` with your backend URL.

4. Run the development server:
   ```bash
   npm run dev
   ```

5. Open [http://localhost:3000](http://localhost:3000) in your browser.

## Project Structure

```
app/
├── layout.tsx              # Root layout with AudioPlayer
├── page.tsx               # Landing page
├── login/page.tsx         # Login page
├── signup/page.tsx        # Signup page
├── dashboard/page.tsx     # User library
├── upload/page.tsx        # Book upload
└── books/[id]/page.tsx    # Book details & chapters

components/
├── ui/                    # shadcn/ui components
├── AuthForm.tsx          # Login/signup form
├── BookCard.tsx          # Book display card
├── ChapterList.tsx       # Chapter navigation
├── AudioPlayer.tsx       # Global audio player
├── UploadForm.tsx        # File upload with progress
└── Protected.tsx         # Auth route protection

lib/
├── api.ts               # API client & functions
├── auth.ts              # Token management
├── types.ts             # TypeScript definitions
├── utils.ts             # Utility functions
├── useAuthStore.ts      # Auth state management
└── usePlayerStore.ts    # Audio player state
```

## Key Components

### AudioPlayer
- Global audio player mounted in layout
- Handles chapter playback and progress tracking
- Auto-saves listening progress every 30 seconds

### Protected Routes
- Wraps authenticated pages
- Redirects to login if not authenticated
- Initializes auth state on load

### Book Upload Flow
1. User selects file and optional title
2. File uploads via multipart form
3. Polls backend for processing status
4. Redirects to book page when ready

## API Integration

The frontend communicates with a FastAPI backend using these endpoints:

- `POST /auth/login` - User authentication
- `POST /auth/signup` - User registration  
- `GET /books` - List user's books
- `POST /books/upload` - Upload book file
- `GET /status/{task_id}` - Check processing status
- `GET /books/{id}` - Get book details & chapters
- `GET /books/{id}/chapters/{chapter_id}/audio` - Get audio URL
- `POST /progress` - Save listening progress
- `GET /progress` - Get listening progress

## Environment Variables

```env
NEXT_PUBLIC_API_BASE=http://localhost:8000  # Backend API URL
```

## Development

### Available Scripts

- `npm run dev` - Start development server
- `npm run build` - Build production bundle
- `npm run start` - Start production server
- `npm run lint` - Run ESLint

### Code Style

- Uses TypeScript strict mode
- Follows Next.js 14 App Router conventions
- Components use React Server Components by default
- Client components marked with 'use client'

## Deployment

### Vercel (Recommended)
1. Connect GitHub repository to Vercel
2. Set environment variables in Vercel dashboard
3. Deploy automatically on push to main

### Other Platforms
1. Run `npm run build`
2. Deploy `out/` directory to static hosting
3. Ensure environment variables are set

## Browser Support

- Chrome 90+
- Firefox 88+
- Safari 14+
- Edge 90+

## Contributing

1. Fork the repository
2. Create feature branch: `git checkout -b feature/amazing-feature`
3. Commit changes: `git commit -m 'Add amazing feature'`
4. Push to branch: `git push origin feature/amazing-feature`
5. Open Pull Request

## License

This project is licensed under the MIT License.
