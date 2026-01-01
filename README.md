# Simplified Touch Mapper

A simplified, modern implementation of Touch Mapper with a React frontend and Python backend.

## Structure

```
MAP-convo/
├── backend/          # Python HTTP server + converter pipeline
└── frontend/         # React + Vite frontend
```

## Quick Start

### Backend

1. Navigate to `backend/`:
   ```bash
   cd backend
   ```

2. Ensure OSM2World and Blender are available (see backend README)

3. Start the server:
   ```bash
   python3 server.py
   ```
   Or use the startup script:
   ```bash
   bash start.sh
   ```

### Frontend

1. Navigate to `frontend/`:
   ```bash
   cd frontend
   ```

2. Install dependencies:
   ```bash
   npm install
   ```

3. Start the dev server:
   ```bash
   npm run dev
   ```

4. Open `http://localhost:5173` in your browser

## Features

- **Simple React Frontend**: Modern UI with Google Maps integration
- **Map Selection**: Search addresses and select areas on the map
- **3D STL Viewer**: View generated maps with Three.js
- **Local Backend**: No AWS dependencies - runs entirely locally

## Requirements

- Python 3.6+
- Node.js 16+
- Java (for OSM2World)
- Blender 2.93+ (from original touch-mapper)
- OSM2World (from original touch-mapper)

## Documentation

See individual README files:
- [Backend README](backend/README.md)
- [Frontend README](frontend/README.md)

