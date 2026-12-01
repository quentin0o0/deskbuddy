$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
if (-not (Test-Path -LiteralPath '.\runtime\tcl\tcl8.6\init.tcl')) {
    python -c "import pathlib,sys,shutil; shutil.copytree(pathlib.Path(sys.executable).parent/'tcl', 'runtime/tcl', dirs_exist_ok=True)"
    if ($LASTEXITCODE -ne 0) { throw 'Could not prepare Tcl/Tk runtime' }
}
$env:PYTHONPATH = Join-Path $PSScriptRoot 'vendor'
$env:PYINSTALLER_CONFIG_DIR = Join-Path $PSScriptRoot '.pyinstaller'
$env:TCL_LIBRARY = Join-Path $PSScriptRoot 'runtime\tcl\tcl8.6'
$env:TK_LIBRARY = Join-Path $PSScriptRoot 'runtime\tcl\tk8.6'
python -m PyInstaller --noconfirm --windowed --onedir --noupx --name DeskBuddy --icon assets\deskbuddy.ico --paths vendor --collect-submodules pystray --exclude-module numpy pet.pyw
if ($LASTEXITCODE -ne 0) { throw 'Build failed' }
Copy-Item -LiteralPath '.\QUICKSTART.txt' -Destination '.\dist\DeskBuddy\QUICKSTART.txt' -Force
python package_release.py
if ($LASTEXITCODE -ne 0) { throw 'Packaging failed' }
