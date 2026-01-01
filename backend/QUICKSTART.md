# Quick Start Guide - Backend

## Prerequisites

1. **Python 3.6+** - Should already be installed
2. **Java** - For OSM2World (check with `java -version`)
3. **OSM2World** - Should be at `../../testproj/touch-mapper/OSM2World/build/OSM2World.jar`
4. **Blender** - Should be at `../../testproj/touch-mapper/blender/`

## Step 1: Set Blender Path (Windows)

**IMPORTANT:** Blender must be installed on Windows (not just in WSL).

### Option A: Blender is already installed

If Blender exists at `C:\Users\samhi\Downloads\testproj\touch-mapper\blender`, run:
```cmd
setup-blender.bat
```

This will automatically set the environment variable.

### Option B: Set environment variable manually

**PowerShell (temporary - for current session):**
```powershell
$env:TOUCH_MAPPER_BLENDER_DIR = "C:\path\to\blender"
```

**Command Prompt (temporary - for current session):**
```cmd
set TOUCH_MAPPER_BLENDER_DIR=C:\path\to\blender
```

**Permanent (for all sessions):**
```cmd
setx TOUCH_MAPPER_BLENDER_DIR "C:\path\to\blender"
```
(Note: You'll need to restart your terminal after using `setx`)

### Option C: Install Blender

1. Download Blender 2.93 LTS from https://www.blender.org/download/releases/2-93/
2. Extract to `C:\Users\samhi\Downloads\testproj\touch-mapper\blender`
3. Run `setup-blender.bat` or set the environment variable as above

## Step 2: Start the Server

**Windows:**
```cmd
cd C:\Users\samhi\Downloads\MAP-convo\backend
start.bat
```

Or directly:
```cmd
cd C:\Users\samhi\Downloads\MAP-convo\backend
python server.py --kill 8080
```

**Linux/WSL:**
```bash
cd ~/Downloads/MAP-convo/backend
bash start.sh
```

Or directly:
```bash
cd ~/Downloads/MAP-convo/backend
python3 -u server.py --kill 8080
```

## Step 3: Verify It's Running

You should see:
```
Local map server running on http://localhost:8080
Press Ctrl+C to stop
==================================================
```

## Troubleshooting

**"Blender directory not found"**
- Set `TOUCH_MAPPER_BLENDER_DIR` environment variable (see Step 1)
- Or create a symlink: `mklink /D converter\blender ..\..\testproj\touch-mapper\blender`

**"Port 8080 already in use"**
- The `--kill 8080` flag should handle this automatically
- Or manually kill the process: `netstat -ano | findstr :8080` then `taskkill /F /PID <pid>`

**"OSM2World.jar not found"**
- Make sure OSM2World is built: `cd ../../testproj/touch-mapper && make osm2world`

