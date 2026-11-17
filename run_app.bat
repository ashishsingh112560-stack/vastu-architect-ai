@echo off
setlocal
echo ========================================================
echo         Vastu Architect AI - Application Launcher
echo ========================================================
echo.

REM 1. Check if Ollama is listening on port 11434; if not, start minimized and wait until ready
echo [1/3] Checking Ollama service status on port 11434...
curl.exe -s -o NUL http://localhost:11434/
if errorlevel 1 (
    echo       Ollama is not running. Starting 'ollama serve' minimized in background...
    if exist "%LOCALAPPDATA%\Programs\Ollama\ollama.exe" (
        start /min "" "%LOCALAPPDATA%\Programs\Ollama\ollama.exe" serve
    ) else (
        start /min "" ollama serve
    )
    :wait_ollama
    echo       Waiting for Ollama to respond on http://localhost:11434...
    timeout /t 2 /nobreak >nul
    curl.exe -s -o NUL http://localhost:11434/
    if errorlevel 1 goto wait_ollama
    echo       Ollama is now online and listening on port 11434!
) else (
    echo       Ollama is already active and listening on port 11434.
)

REM 2. Activate Python virtual environment
echo.
echo [2/3] Activating virtual environment (venv)...
if exist ".\venv\Scripts\activate.bat" (
    call .\venv\Scripts\activate.bat
) else (
    echo [ERROR] Virtual environment '.\venv' was not found!
    echo Please create the virtual environment before running this script.
    pause
    exit /b 1
)

REM 3. Launch Streamlit app (opens browser automatically when ready)
echo.
echo [3/3] Launching Vastu Architect AI Web App...
streamlit run app.py --server.port 8501 --server.headless false

pause
