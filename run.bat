@echo off
rem PCB Inspector launcher: checks Python, sets up .venv once, starts the app.
setlocal
cd /d "%~dp0"

rem 1. Python 3.14 via the Windows py launcher
py -3.14 --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python 3.14 not found. Install it from python.org, then run this again.
    pause
    exit /b 1
)

rem 2. Create the virtual environment if missing
if not exist ".venv\Scripts\python.exe" (
    echo Creating virtual environment...
    py -3.14 -m venv .venv
    if errorlevel 1 goto :fail
)

rem 3. Install only when requirements.txt or constraints.txt changed (normal start needs no network)
set "REQ_HASH="
set "CON_HASH="
for /f "delims=" %%H in ('certutil -hashfile requirements.txt SHA256 ^| findstr /v ":"') do (
    set "REQ_HASH=%%H"
    goto :gotreq
)
:gotreq
for /f "delims=" %%H in ('certutil -hashfile constraints.txt SHA256 ^| findstr /v ":"') do (
    set "CON_HASH=%%H"
    goto :gotcon
)
:gotcon
if not defined REQ_HASH set "REQ_HASH=unknown-always-install"
if not defined CON_HASH set "CON_HASH=unknown-always-install"
set "NEW_HASH=%REQ_HASH%-%CON_HASH%"
set "OLD_HASH="
if exist ".venv\.req-hash" set /p OLD_HASH=<".venv\.req-hash"
if not "%NEW_HASH%"=="%OLD_HASH%" (
    echo Installing dependencies...
    ".venv\Scripts\python.exe" -m pip install --disable-pip-version-check -q -r requirements.txt -c constraints.txt
    if errorlevel 1 goto :fail
    >".venv\.req-hash" echo %NEW_HASH%
)

rem 4. Start the server (127.0.0.1 only) and open the browser
".venv\Scripts\python.exe" -m app
exit /b 0

:fail
echo [ERROR] Setup failed. See the messages above.
pause
exit /b 1
