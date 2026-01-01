# Touch Mapper Frontend

Modern React frontend for Touch Mapper using Vite, Google Maps, and Three.js.

## Setup

Install dependencies:
```bash
npm install
```

## Environment Variables

Create a `.env` file (optional):
```
VITE_GOOGLE_API_KEY=your_google_maps_api_key
```

If not provided, a default key will be used (may have rate limits).

## Running

Start the development server:
```bash
npm run dev
```

The app will be available at `http://localhost:5173`

## Building

Build for production:
```bash
npm run build
```

Preview production build:
```bash
npm run preview
```

## Features

- **Map Selection**: Search for addresses using Google Places API and select areas on the map
- **Map Generation**: Submit requests to generate 3D tactile maps
- **STL Viewer**: View generated STL files with interactive Three.js viewer
- **Real-time Status**: Poll for map generation progress

## Usage

1. Search for an address or location
2. Select an area on the map (or use default area from search)
3. Click "Generate Map" to submit the request
4. Wait for processing to complete
5. View the generated 3D map in the STL viewer

