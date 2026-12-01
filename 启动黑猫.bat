@echo off
cd /d "%~dp0"
if exist "%~dp0dist\DeskBuddy\DeskBuddy.exe" (
  start "" "%~dp0dist\DeskBuddy\DeskBuddy.exe"
  exit /b 0
)
python -c "import PIL" >nul 2>&1
if errorlevel 1 (
  python -m pip install -r requirements.txt
  if errorlevel 1 (
    pause
    exit /b 1
  )
)
start "" pythonw.exe "%~dp0pet.pyw"
