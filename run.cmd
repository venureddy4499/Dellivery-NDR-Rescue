@echo off
cd /d "%~dp0"
if defined VIRTUAL_ENV goto install
if not exist .venv\Scripts\python.exe python -m venv .venv
if not exist .venv\Scripts\python.exe goto failed
call .venv\Scripts\activate.bat
:install
python -m pip install -r requirements.txt || goto failed
echo Open http://127.0.0.1:8000 after startup completes.
python -m uvicorn main:app --reload --no-access-log
if errorlevel 1 goto failed
exit /b 0
:failed
echo Startup failed. Check the message above.
pause
