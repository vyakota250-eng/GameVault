@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
if exist ".venv\Scripts\python.exe" goto run
if exist "%LocalAppData%\Programs\Python\Python314\python.exe" (
  "%LocalAppData%\Programs\Python\Python314\python.exe" -m venv .venv
) else (
  py -3.14 -m venv .venv
  if errorlevel 1 py -3 -m venv .venv
)
if not exist ".venv\Scripts\python.exe" (
  echo Please install Python 3.14 x64 for Windows and try again.
  goto error
)
:run
set "PY=.venv\Scripts\python.exe"
"%PY%" -c "import django, requests, unfold, dotenv" >nul 2>&1
if not errorlevel 1 goto ready
if exist "wheels" "%PY%" -m pip install --no-index --find-links=wheels -r requirements.txt
"%PY%" -c "import django, requests, unfold, dotenv" >nul 2>&1
if errorlevel 1 "%PY%" -m pip install -r requirements.txt
if errorlevel 1 goto error
:ready
"%PY%" main.py %*
if errorlevel 1 goto error
exit /b 0
:error
echo GameVault could not start. See the message above.
pause
exit /b 1
