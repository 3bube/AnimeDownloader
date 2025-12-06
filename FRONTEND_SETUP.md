# Frontend Setup Guide

This guide will help you set up and run the AnimeDownloader frontend.

## Quick Start

### 1. Install Dependencies

Navigate to the `frontend` directory and install npm packages:

```bash
cd frontend
npm install
```

### 2. Start the Backend API Server

In the root directory, start the FastAPI server:

```bash
# Make sure you're in the root directory (not frontend/)
python server.py
```

The API server will run on `http://localhost:8000`

### 3. Start the Frontend Development Server

In a new terminal, navigate to the frontend directory and start the dev server:

```bash
cd frontend
npm run dev
```

The frontend will be available at `http://localhost:3000`

## How to Download Anime

Follow these steps to download your favorite anime episodes:

### Step 1: Access the Application

1. Open your browser and go to `http://localhost:3000`
2. You'll see the AnimeDownloader interface with a search bar

### Step 2: Search for Anime

1. Enter the name of the anime you want to download in the search bar
2. Click the search button or press Enter
3. Wait for the search results to load (this may take a few seconds)

### Step 3: Select Your Anime

1. Browse through the search results
2. Click on the anime card you want to download
3. The app will automatically fetch episode information

### Step 4: Choose Episode Range

1. You'll see the total number of episodes available
2. Use the episode range selector to choose which episodes to download
3. You can select a single episode or a range (e.g., episodes 1-12)
4. Click "Continue" when you've selected your range

### Step 5: Select Language and Quality

1. Choose your preferred language (e.g., Japanese, English)
2. Select the video quality (e.g., 720p, 1080p)
3. Click "Continue to Download"

### Step 6: Download Episodes

1. Review your selections on the download page
2. Click "Process All Episodes" to prepare download links for all episodes
3. Wait for episodes to show "Ready" status with checkmarks (green checkmarks)
4. If some episodes fail (red X marks), click "Retry Failed" to retry only the failed ones
5. Choose how to download:
   - **Individual Downloads**: Click the "Download" button next to each episode
   - **Bulk Download**: Click "Download All" to automatically download all ready episodes
6. Bulk downloads open in new tabs with 2-second delays to avoid browser limits
7. Episodes will be saved to the `Downloads` folder in the project directory
8. Each anime gets its own subfolder with the anime name

### Step 7: Monitor Progress

- The app shows download progress for each episode
- You can download multiple episodes simultaneously
- Downloads are resumable if interrupted

### Step 8: Start New Download

- Click "Start New Download" to search for another anime
- Your previous downloads remain in the Downloads folder

## Download Location

All downloaded episodes are saved to:

```
AnimeDownloader/Downloads/[Anime Name]/
```

Each episode file is named as: `[Episode Number]_[Language]_[Quality].mp4`

Example: `Naruto_jpn_720.mp4`

## Troubleshooting

### Frontend won't connect to backend

- Make sure the backend API server is running on port 8000
- Check that CORS is enabled in the backend (it should be by default)
- Verify the API URL in the browser console

### Build errors

- Make sure you have Node.js 18+ installed
- Delete `node_modules` and `package-lock.json`, then run `npm install` again
- Check that all dependencies in `package.json` are compatible

### Type errors

- Run `npm run build` to check for TypeScript errors
- Make sure all imports are correct
- Verify that the API types match the backend response format

## Production Build

To build for production:

```bash
npm run build
```

The built files will be in the `dist` directory. You can serve these files with any static file server.

## Environment Variables

You can configure the API URL by creating a `.env` file in the frontend directory:

```
VITE_API_URL=http://localhost:8000
```
