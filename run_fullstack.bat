@echo off
setlocal
cd /d "%~dp0"

echo ============================================================
echo   Vastu Architect AI - Full-Stack Studio Launcher
echo ============================================================

echo [1/3] Starting FastAPI Engineering Engine on http://127.0.0.1:8000 ...
start "VastuFastAPI" /MIN cmd /c "venv\Scripts\uvicorn.exe api.server:app --host 127.0.0.1 --port 8000"

:wait_api
timeout /t 1 /nobreak >nul
powershell -Command "try { $r = Invoke-WebRequest -UseBasicParsing http://127.0.0.1:8000/api/health -TimeoutSec 2; if ($r.StatusCode -eq 200) { exit 0 } else { exit 1 } } catch { exit 1 }"
if errorlevel 1 goto wait_api
echo FastAPI is ready!

echo [2/3] Starting Next.js Studio on http://localhost:3000 ...
if not exist "web_app\.next" (
    echo Building Next.js production bundle first...
    pushd web_app
    call npm run build
    popd
)
start "VastuNextJS" /MIN cmd /c "cd /d %~dp0web_app && npm run start"

:wait_next
timeout /t 1 /nobreak >nul
powershell -Command "try { $r = Invoke-WebRequest -UseBasicParsing http://localhost:3000 -TimeoutSec 2; if ($r.StatusCode -eq 200) { exit 0 } else { exit 1 } } catch { exit 1 }"
if errorlevel 1 goto wait_next
echo Next.js Studio is ready!

echo [3/3] Opening http://localhost:3000 in your default browser...
start "" "http://localhost:3000"

echo.
echo Both servers are running. Press any key in this window to stop both servers...
pause >nul

taskkill /FI "WINDOWTITLE eq VastuFastAPI*" /T /F >nul 2>&1
taskkill /FI "WINDOWTITLE eq VastuNextJS*" /T /F >nul 2>&1
echo Servers stopped. Goodbye!
