# 🌐 DermAI Frontend

This is the Next.js frontend for the Intelligent Skin Disease Classifier.

## 🚀 Quick Start

1. **Install dependencies:**
   ```bash
   pnpm install
   ```

2. **Configure environment:**
   Create a `.env.local` file:
   ```env
   NEXTAUTH_URL=http://localhost:3000
   NEXTAUTH_SECRET=your-nextauth-secret
   GOOGLE_CLIENT_ID=your-google-client-id
   GOOGLE_CLIENT_SECRET=your-google-client-secret
   NEXT_PUBLIC_API_BASE_URL=http://localhost:8000
   ```

3. **Run development server:**
   ```bash
   pnpm dev
   ```

## 🛠️ Tech Stack
- **Framework:** Next.js 16 (App Router)
- **Styling:** Tailwind CSS 4 + shadcn/ui
- **State:** Redux Toolkit
- **Auth:** NextAuth.js (Google Provider)

For full project documentation, see the [Root README](../README.md).
