@echo off
setlocal EnableDelayedExpansion
title OpsPilot AI - Starting Up
color 0B

echo ============================================================
echo   OpsPilot AI - Intelligent Startup Operations
echo   Was made by Oleh Datsyk
echo ============================================================
echo.

REM ------------------------------------------------------------
REM 1. Move to the folder this script lives in
REM ------------------------------------------------------------
cd /d "%~dp0"

REM ------------------------------------------------------------
REM 2. Confirm app.py exists
REM ------------------------------------------------------------
if not exist "app.py" (
    echo [ERROR] app.py was not found in this folder:
    echo     %cd%
    echo Please make sure this script is in the same folder as app.py.
    echo.
    pause
    exit /b 1
)

REM ------------------------------------------------------------
REM 3. Detect Python
REM ------------------------------------------------------------
echo [1/7] Checking for Python...
set "PYTHON_CMD="
where python >nul 2>nul
if %errorlevel%==0 (
    set "PYTHON_CMD=python"
) else (
    where py >nul 2>nul
    if %errorlevel%==0 (
        set "PYTHON_CMD=py"
    )
)

if "%PYTHON_CMD%"=="" (
    echo [ERROR] Python was not found on this system.
    echo Please install Python 3.11 or newer from https://www.python.org/downloads/
    echo During installation, make sure to check "Add Python to PATH".
    echo.
    pause
    exit /b 1
)

for /f "tokens=2" %%v in ('%PYTHON_CMD% --version 2^>^&1') do set PY_VERSION=%%v
echo       Found Python %PY_VERSION% (%PYTHON_CMD%)
echo.

REM ------------------------------------------------------------
REM 4. Create / repair the virtual environment
REM ------------------------------------------------------------
echo [2/7] Checking virtual environment...
set "NEED_VENV=0"
if not exist "venv\Scripts\python.exe" set "NEED_VENV=1"

if "%NEED_VENV%"=="1" (
    echo       Creating a new virtual environment...
    if exist "venv" (
        echo       Removing broken/incomplete venv folder...
        rmdir /s /q "venv"
    )
    %PYTHON_CMD% -m venv venv
    if not exist "venv\Scripts\python.exe" (
        echo [ERROR] Failed to create the virtual environment.
        echo Please make sure Python's "venv" module is available and try again.
        echo.
        pause
        exit /b 1
    )
    echo       Virtual environment created.
) else (
    echo       Existing virtual environment found.
)
echo.

REM ------------------------------------------------------------
REM 5. Activate venv and install dependencies
REM ------------------------------------------------------------
echo [3/7] Activating virtual environment...
call "venv\Scripts\activate.bat"
if errorlevel 1 (
    echo [ERROR] Could not activate the virtual environment.
    echo.
    pause
    exit /b 1
)
echo.

echo [4/7] Installing/updating dependencies from requirements.txt...
echo       This may take a minute the first time...
python -m pip install --upgrade pip >nul 2>nul
python -m pip install -r requirements.txt
if errorlevel 1 (
    echo [ERROR] Failed to install one or more dependencies.
    echo Check your internet connection and try running this script again.
    echo.
    pause
    exit /b 1
)
echo       Dependencies installed.
echo.

REM ------------------------------------------------------------
REM 6. Create .env if missing
REM ------------------------------------------------------------
echo [5/7] Checking environment configuration...
if not exist ".env" (
    if exist ".env.example" (
        copy ".env.example" ".env" >nul
        echo       Created .env from .env.example.
        echo.
        echo       *** IMPORTANT ***
        echo       No AI API keys are configured yet. OpsPilot AI will still run,
        echo       but AI-powered features will show "not configured" until you
        echo       add at least one of OPENAI_API_KEY, ANTHROPIC_API_KEY, or
        echo       GEMINI_API_KEY to the .env file in this folder.
        echo.
    ) else (
        echo [WARNING] .env.example not found - skipping .env creation.
    )
) else (
    echo       .env file found.
)
echo.

REM ------------------------------------------------------------
REM 7. Start the server in its own window
REM ------------------------------------------------------------
echo [6/7] Starting OpsPilot AI server on http://localhost:8000 ...
start "OpsPilot AI Server" cmd /k "cd /d "%~dp0" && call venv\Scripts\activate.bat && uvicorn app:app --host 127.0.0.1 --port 8000 --reload"

REM ------------------------------------------------------------
REM 8. Wait for the health endpoint, then open the browser
REM ------------------------------------------------------------
echo [7/7] Waiting for the server to become ready...
set "READY=0"
for /l %%i in (1,1,30) do (
    if "!READY!"=="0" (
        powershell -NoProfile -Command "try { $r = Invoke-WebRequest -Uri 'http://127.0.0.1:8000/api/health' -UseBasicParsing -TimeoutSec 2; if ($r.StatusCode -eq 200) { exit 0 } else { exit 1 } } catch { exit 1 }" >nul 2>nul
        if !errorlevel! == 0 (
            set "READY=1"
        ) else (
            timeout /t 1 /nobreak >nul
        )
    )
)

if "%READY%"=="0" (
    echo.
    echo [WARNING] The server did not respond within 30 seconds.
    echo Check the "OpsPilot AI Server" window for error details.
    echo You can also try opening http://localhost:8000 manually.
    echo.
    pause
    exit /b 1
)

echo       Server is ready!
echo.
echo Opening OpsPilot AI in your browser...

set "CHROME_PATH="
if exist "%ProgramFiles%\Google\Chrome\Application\chrome.exe" set "CHROME_PATH=%ProgramFiles%\Google\Chrome\Application\chrome.exe"
if exist "%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe" set "CHROME_PATH=%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe"
if exist "%LocalAppData%\Google\Chrome\Application\chrome.exe" set "CHROME_PATH=%LocalAppData%\Google\Chrome\Application\chrome.exe"

if not "%CHROME_PATH%"=="" (
    start "" "%CHROME_PATH%" "http://localhost:8000"
) else (
    start "" "http://localhost:8000"
)

echo.
echo ============================================================
echo   OpsPilot AI is running at http://localhost:8000
echo   Keep the "OpsPilot AI Server" window open while you work.
echo   Close that window (or press Ctrl+C in it) to stop the app.
echo.
echo   OpsPilot AI - Was made by Oleh Datsyk
echo ============================================================
echo.
pause
