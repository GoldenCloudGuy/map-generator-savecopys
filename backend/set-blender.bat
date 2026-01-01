@echo off
REM Quick script to set Blender path

set "BLENDER_DIR=C:\Program Files\Blender Foundation\Blender 4.5"

if exist "%BLENDER_DIR%\blender.exe" (
    echo Setting TOUCH_MAPPER_BLENDER_DIR to: %BLENDER_DIR%
    setx TOUCH_MAPPER_BLENDER_DIR "%BLENDER_DIR%"
    echo.
    echo Environment variable set! Please restart your terminal/command prompt.
    echo Then run: start.bat
) else (
    echo Blender not found at: %BLENDER_DIR%
    echo Please update this script with the correct path.
    pause
)

