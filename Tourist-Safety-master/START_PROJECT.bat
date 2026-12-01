@echo off
setlocal
cd /d "%~dp0"
if not exist "backend\main.py" (
  echo ERROR: backend\main.py was not found. Extract the entire project ZIP first.
  pause
  exit /b 1
)
if exist "venv\Scripts\python.exe" (
  set "PYTHON_EXE=%~dp0venv\Scripts\python.exe"
) else if exist "backend\venv\Scripts\python.exe" (
  set "PYTHON_EXE=%~dp0backend\venv\Scripts\python.exe"
) else (
  echo No project virtual environment found. Creating one in the project root...
  py -3 -m venv venv
  if errorlevel 1 goto :error
  set "PYTHON_EXE=%~dp0venv\Scripts\python.exe"
  echo Installing dependencies. This may take a few minutes...
  "%PYTHON_EXE%" -m pip install --upgrade pip
  "%PYTHON_EXE%" -m pip install -r "backend\requirements.txt"
  if errorlevel 1 goto :error
  echo Training the local anomaly model...
  "%PYTHON_EXE%" "backend\ml\train_model.py"
)
"%PYTHON_EXE%" -c "import fastapi, uvicorn" >nul 2>&1
if errorlevel 1 (
  echo Installing project dependencies...
  "%PYTHON_EXE%" -m pip install -r "backend\requirements.txt"
  if errorlevel 1 goto :error
)
cd /d "%~dp0backend"
echo Starting Tourist Safety backend at http://127.0.0.1:8000
"%PYTHON_EXE%" -m uvicorn main:app --host 127.0.0.1 --port 8000
if errorlevel 1 (
 echo.
 echo Server could not start. If port 8000 is busy, close the old Uvicorn terminal with Ctrl+C.
 echo Then run START_PROJECT.bat again.
 pause
)
exit /b 0
:error
echo Setup failed. Check your Python installation and internet connection, then try again.
pause
exit /b 1
