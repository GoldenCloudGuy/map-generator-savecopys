@echo off
REM Start backend server on Windows

cd /d "%~dp0"

REM Auto-detect Blender if not set
if "%TOUCH_MAPPER_BLENDER_DIR%"=="" (
    REM Check if blender is in PATH
    where blender >nul 2>&1
    if %ERRORLEVEL% == 0 (
        for /f "delims=" %%i in ('where blender') do (
            for %%j in ("%%~dpi.") do set "TOUCH_MAPPER_BLENDER_DIR=%%~fj"
            echo Auto-detected system Blender at: %TOUCH_MAPPER_BLENDER_DIR%
        )
    ) else (
        REM Try common locations if not found in PATH
        if exist "..\..\testproj\touch-mapper\blender" (
            set "TOUCH_MAPPER_BLENDER_DIR=%~dp0..\..\testproj\touch-mapper\blender"
            echo Auto-detected Blender at: %TOUCH_MAPPER_BLENDER_DIR%
        ) else if exist "..\..\testproj\touch-mapper\converter\blender" (
            set "TOUCH_MAPPER_BLENDER_DIR=%~dp0..\..\testproj\touch-mapper\converter\blender"
            echo Auto-detected Blender at: %TOUCH_MAPPER_BLENDER_DIR%
        ) else (
            echo WARNING: Blender not found. The code will try to find it in system PATH.
            echo If that fails, set TOUCH_MAPPER_BLENDER_DIR environment variable.
            echo.
        )
    )
)

REM Kill existing Python processes on port 8080
for /f "tokens=5" %%a in ('netstat -aon ^| findstr :8080 ^| findstr LISTENING') do (
    taskkill /F /PID %%a >nul 2>&1
)

timeout /t 1 /nobreak >nul

REM Start server
echo Starting backend server on http://localhost:8080
if not "%TOUCH_MAPPER_BLENDER_DIR%"=="" (
    echo Blender directory: %TOUCH_MAPPER_BLENDER_DIR%
)
echo Logs will appear below. Press Ctrl+C to stop.
echo ----------------------------------------
python -u server.py --kill 8080

