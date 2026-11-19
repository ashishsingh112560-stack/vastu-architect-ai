@echo off
setlocal
title Vastu Architect AI Server

echo ======================================================================
echo                Vastu Architect AI - Application Launcher
echo ======================================================================
echo.

REM 1. Start Ollama server in background if port 11434 is not already active
echo [1/4] Checking Ollama AI service status on port 11434...
curl.exe -s -o NUL http://localhost:11434/
if errorlevel 1 (
    echo       Ollama is not running. Starting 'ollama serve' in background...
    if exist "%LOCALAPPDATA%\Programs\Ollama\ollama.exe" (
        start /min "" "%LOCALAPPDATA%\Programs\Ollama\ollama.exe" serve
    ) else (
        start /min "" ollama serve
    )
    echo       Waiting for Ollama to respond on http://localhost:11434...
    powershell -NoProfile -Command "& { while ($true) { try { $res = Invoke-WebRequest -Uri 'http://localhost:11434' -UseBasicParsing -TimeoutSec 1; if ($res.StatusCode -eq 200) { break } } catch {} Start-Sleep -Milliseconds 500 } }"
    echo       Ollama service is now active and listening on port 11434!
) else (
    echo       Ollama service is already active and listening on port 11434.
)

REM 2. Activate Python virtual environment and launch Streamlit server in background
echo.
echo [2/4] Activating virtual environment (venv) and launching Streamlit...
if exist ".\venv\Scripts\activate.bat" (
    call .\venv\Scripts\activate.bat
) else (
    echo [ERROR] Virtual environment '.\venv' was not found!
    echo Please create the virtual environment before running this script.
    pause
    exit /b 1
)

start /b "" streamlit run app.py --server.port 8501 --server.headless true

REM 3. PowerShell health-check loop waiting until http://localhost:8501 is live
echo.
echo [3/4] Waiting for Streamlit server to become live on http://localhost:8501...
powershell -NoProfile -Command "& { while ($true) { try { $res = Invoke-WebRequest -Uri 'http://localhost:8501' -UseBasicParsing -TimeoutSec 1; if ($res.StatusCode -eq 200) { break } } catch {} Start-Sleep -Milliseconds 500 } }"
echo       Streamlit server is live and accepting connections!

REM 4. Automatically open http://localhost:8501 in default Windows browser
echo.
echo [4/4] Opening http://localhost:8501 in default browser...
start "" "http://localhost:8501"

REM 5. Keep console window open with clear status message
echo.
echo ======================================================================
echo    Vastu Architect AI - Server Active
echo    Web App:   http://localhost:8501
echo    Ollama AI: http://localhost:11434
echo.
echo    The server is running. Press any key or close this console
echo    window at any time to cleanly stop the server.
echo ======================================================================
echo.

pause >nul

echo Stopping Streamlit server...
for /f "tokens=5" %%p in ('netstat -aon ^| findstr :8501 ^| findstr LISTENING') do taskkill /F /PID %%p >nul 2>&1
echo Vastu Architect AI server stopped cleanly.
timeout /t 2 /nobreak >nul
