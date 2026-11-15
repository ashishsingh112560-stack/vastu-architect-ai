@echo off
setlocal
echo ========================================================
echo         Vastu Architect AI - Application Launcher
echo ========================================================
echo.

REM 1. Start Ollama in the background if not already running
echo [1/3] Checking Ollama service status...
tasklist /FI "IMAGENAME eq ollama.exe" 2>NUL | find /I /N "ollama.exe" >NUL
if "%ERRORLEVEL%"=="1" (
    echo       Ollama is not running. Starting Ollama daemon in background...
    if exist "%LOCALAPPDATA%\Programs\Ollama\ollama.exe" (
        start "" "%LOCALAPPDATA%\Programs\Ollama\ollama.exe" serve
    ) else (
        start "" ollama serve
    )
    timeout /t 3 /nobreak >nul
) else (
    echo       Ollama service is already running.
)

REM 2. Activate Python virtual environment
echo.
echo [2/3] Activating Python virtual environment (venv)...
if exist ".\venv\Scripts\activate.bat" (
    call .\venv\Scripts\activate.bat
) else (
    echo [ERROR] Virtual environment '.\venv' was not found!
    echo Please create the virtual environment before running this script.
    pause
    exit /b 1
)

REM 3. Open browser and launch Streamlit dashboard
echo.
echo [3/3] Launching Vastu Architect AI Web App on http://localhost:8501...
start http://localhost:8501
streamlit run app.py

pause
