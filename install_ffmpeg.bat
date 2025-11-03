@echo off
echo Installing FFmpeg for OpenAI Whisper STT support...
echo.

REM Check if chocolatey is installed
where choco >nul 2>&1
if %errorlevel% == 0 (
    echo Chocolatey found. Installing FFmpeg...
    choco install ffmpeg -y
    if %errorlevel% == 0 (
        echo.
        echo ✓ FFmpeg installed successfully via Chocolatey!
        goto :verify
    )
)

REM Try winget if chocolatey failed or not found
echo Trying Windows Package Manager (winget)...
where winget >nul 2>&1
if %errorlevel% == 0 (
    winget install ffmpeg
    if %errorlevel__ == 0 (
        echo.
        echo ✓ FFmpeg installed successfully via winget!
        goto :verify
    )
)

REM Manual installation instructions
echo.
echo ❌ Automatic installation failed.
echo.
echo Please install FFmpeg manually:
echo 1. Download from: https://ffmpeg.org/download.html
echo 2. Extract to C:\ffmpeg
echo 3. Add C:\ffmpeg\bin to your PATH environment variable
echo 4. Restart your terminal/IDE
echo.
pause
exit /b 1

:verify
echo.
echo Verifying FFmpeg installation...
ffmpeg -version >nul 2>&1
if %errorlevel__ == 0 (
    echo ✓ FFmpeg is working correctly!
    echo.
    echo You can now use the STT service with OpenAI Whisper.
    echo Test it with: python test_stt_simple.py
) else (
    echo ❌ FFmpeg installation verification failed.
    echo Please restart your terminal and try again.
    echo If the problem persists, add FFmpeg to your PATH manually.
)

echo.
pause