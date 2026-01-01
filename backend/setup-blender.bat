@echo off
REM Setup Blender for Touch Mapper

echo ========================================
echo Touch Mapper - Blender Setup
echo ========================================
echo.

REM Check if Blender already exists in expected location
set "BLENDER_PATH=C:\Users\samhi\Downloads\testproj\touch-mapper\blender"
set "BLENDER_CONVERTER_PATH=C:\Users\samhi\Downloads\testproj\touch-mapper\converter\blender"

if exist "%BLENDER_PATH%" (
    echo Found Blender at: %BLENDER_PATH%
    echo Setting environment variable...
    setx TOUCH_MAPPER_BLENDER_DIR "%BLENDER_PATH%"
    echo.
    echo Environment variable set! You may need to restart your terminal.
    echo.
    goto :done
)

if exist "%BLENDER_CONVERTER_PATH%" (
    echo Found Blender at: %BLENDER_CONVERTER_PATH%
    echo Setting environment variable...
    setx TOUCH_MAPPER_BLENDER_DIR "%BLENDER_CONVERTER_PATH%"
    echo.
    echo Environment variable set! You may need to restart your terminal.
    echo.
    goto :done
)

echo Blender not found in expected locations.
echo.
echo Options:
echo.
echo 1. If Blender is installed elsewhere, set the environment variable:
echo    setx TOUCH_MAPPER_BLENDER_DIR "C:\path\to\blender"
echo.
echo 2. If you have Blender in WSL, you can:
echo    - Install Blender for Windows, OR
echo    - Create a junction to the WSL location (advanced)
echo.
echo 3. Download Blender 2.93 LTS from:
echo    https://www.blender.org/download/releases/2-93/
echo    Extract to: %BLENDER_PATH%
echo.
echo After setting up Blender, run start.bat again.
echo.

:done
pause

