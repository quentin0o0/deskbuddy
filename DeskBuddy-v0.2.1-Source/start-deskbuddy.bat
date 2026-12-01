@echo off
cd /d "%~dp0"
if exist "%~dp0dist\DeskBuddy\DeskBuddy.exe" (
  start "" "%~dp0dist\DeskBuddy\DeskBuddy.exe"
  exit /b 0
)
python -c "import sys; sys.path.insert(0, r'%~dp0vendor'); import PIL, pystray" >nul 2>&1
if errorlevel 1 (
  echo First, run: python -m pip install --target vendor -r requirements-build.txt
  pause
  exit /b 1
)
start "" pythonw.exe "%~dp0pet.pyw"
