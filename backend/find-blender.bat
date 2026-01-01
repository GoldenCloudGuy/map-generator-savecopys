@echo off
REM Find Blender installation

echo Searching for Blender...
echo.

REM Check common locations
set "SEARCH_PATHS[0]=C:\Users\samhi\Downloads\testproj\touch-mapper\blender"
set "SEARCH_PATHS[1]=C:\Users\samhi\Downloads\testproj\touch-mapper\converter\blender"
set "SEARCH_PATHS[2]=C:\Program Files\Blender Foundation\Blender*"
set "SEARCH_PATHS[3]=C:\Program Files (x86)\Blender Foundation\Blender*"

for /L %%i in (0,1,3) do (
    call set "path=%%SEARCH_PATHS[%%i]%%"
    if exist "!path!" (
        echo Found: !path!
        echo.
        echo To use this Blender, run:
        echo   set TOUCH_MAPPER_BLENDER_DIR=!path!
        echo   start.bat
        goto :found
    )
)

REM Try to find any blender.exe
where blender.exe >nul 2>&1
if %ERRORLEVEL% == 0 (
    for /f "delims=" %%i in ('where blender.exe') do (
        echo Found system Blender: %%i
        echo.
        echo Note: You may need to point to the Blender directory, not the .exe
        echo Try: set TOUCH_MAPPER_BLENDER_DIR=%%~dpi
    )
    goto :found
)

echo Blender not found in common locations.
echo.
echo Please either:
echo   1. Install Blender in C:\Users\samhi\Downloads\testproj\touch-mapper\blender
echo   2. Set TOUCH_MAPPER_BLENDER_DIR environment variable to your Blender directory
echo   3. Create a junction: mklink /D converter\blender ..\..\testproj\touch-mapper\blender
goto :end

:found
echo.
:end

