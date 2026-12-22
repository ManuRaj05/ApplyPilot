@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
 echo Run Start.cmd once before installing local AI.
 pause
 exit /b 1
)
".venv\Scripts\python.exe" install_ai.py
pause
