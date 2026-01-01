# Touch Mapper Backend

Simple Python HTTP server for processing map generation requests locally.

## Requirements

- Python 3.6+
- Java (for OSM2World)
- Blender 2.93+ (installed in original touch-mapper location)
- OSM2World (built in original touch-mapper location)

## Setup

The converter pipeline requires OSM2World and Blender from the original touch-mapper project. These should be located at:
- `../../testproj/touch-mapper/OSM2World/build/OSM2World.jar`
- `../../testproj/touch-mapper/blender/` or `../../testproj/touch-mapper/converter/blender/`

### Option 1: Environment Variable (Recommended for Windows)
Set the `TOUCH_MAPPER_BLENDER_DIR` environment variable to point to your Blender directory:
```bash
export TOUCH_MAPPER_BLENDER_DIR=/path/to/blender
```

On Windows (PowerShell):
```powershell
$env:TOUCH_MAPPER_BLENDER_DIR = "C:\path\to\blender"
```

### Option 2: Create Symlinks
Create symlinks in `converter/`:
- `converter/OSM2World` → `../../testproj/touch-mapper/OSM2World`
- `converter/blender` → `../../testproj/touch-mapper/blender`

On Windows, use `mklink /D` (requires admin) or `junction` tool for directory symlinks.

## Running

### Windows

**Option 1: Use the batch file (easiest)**
```cmd
start.bat
```

**Option 2: Run directly**
```cmd
cd backend
python server.py --kill 8080
```

### Linux/WSL

**Option 1: Use the shell script**
```bash
bash start.sh
```

**Option 2: Run directly**
```bash
cd backend
python3 server.py --kill 8080
```

The server runs on `http://localhost:8080` by default.

**Note:** Make sure you're in the `backend/` directory when running the server, or use the full path to `server.py`.

## API Endpoints

- `POST /api/submit` - Submit a map creation request
- `GET /api/status/{requestId}` - Check processing status
- `HEAD /map/data/{requestId}/{filename}.stl` - Poll for completion
- `GET /map/data/{requestId}/{filename}.stl` - Download STL files

## Request Format

POST to `/api/submit` with JSON:
```json
{
  "requestId": "unique-id/address",
  "effectiveArea": {
    "lonMin": 8.508,
    "latMin": 47.554,
    "lonMax": 8.513,
    "latMax": 47.558
  },
  "scale": 2400,
  "diameter": 408,
  "size": 17.0,
  "marker1": { "lon": 8.510, "lat": 47.556 }
}
```

## Output

Generated maps are stored in `local-maps/{requestId}/`:
- `map.stl` - Complete map
- `map-ways.stl` - Roads and rails only
- `map-rest.stl` - Everything except roads/rails
- `map.svg` - SVG preview
- `status.json` - Processing status

