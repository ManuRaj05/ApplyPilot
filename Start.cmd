@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" goto install
python -c "import sys;sys.exit(sys.version_info[:2] not in [(3,11),(3,12),(3,13),(3,14)])"
if errorlevel 1 (
 echo Install 64-bit Python 3.13 from python.org and select Add Python to PATH.
 pause
 exit /b 1
)
python -m venv .venv
if errorlevel 1 goto failed
:install
if exist ".venv\ready" goto launch
".venv\Scripts\python.exe" -m pip install --only-binary=:all: -r requirements.txt
if errorlevel 1 goto failed
echo installed>".venv\ready"
:launch
echo Keep this window open while using ApplyPilot. Press Ctrl+C to stop.
".venv\Scripts\python.exe" -X utf8 website.py --open
if not errorlevel 1 exit /b 0
:failed
echo Setup or startup failed. Check the message above.
pause
