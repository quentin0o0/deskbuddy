"""Create the portable trial archive without private settings or diagnostics."""
from pathlib import Path
import hashlib
import shutil
import sys
import os
import zipfile

ROOT=Path(__file__).resolve().parent

def package():
    app=ROOT/'dist/DeskBuddy'
    assert (app/'DeskBuddy.exe').is_file()
    shutil.copy2(ROOT/'QUICKSTART.txt',app/'QUICKSTART.txt')
    shutil.copy2(ROOT/'release-materials/FEEDBACK.txt',app/'FEEDBACK.txt')
    notices=app/'third-party'
    notices.mkdir(exist_ok=True)
    for pattern in ('pystray-*.dist-info','pillow-*.dist-info','six-*.dist-info','pyinstaller-*.dist-info'):
        for folder in Path(os.environ.get('DESKBUDDY_VENDOR',str(ROOT/'vendor'))).glob(pattern):
            for path in folder.rglob('*'):
                if path.is_file() and path.name.startswith(('LICENSE','COPYING','NOTICE')):
                    dest=notices/folder.name/path.relative_to(folder)
                    dest.parent.mkdir(parents=True,exist_ok=True)
                    shutil.copy2(path,dest)
    # Supply the unmodified LGPL tray component's Python source alongside it.
    for path in (Path(os.environ.get('DESKBUDDY_VENDOR',str(ROOT/'vendor')))/'pystray').glob('*.py'):
        dest=notices/'pystray-source'/path.name
        dest.parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(path,dest)
    python_license=Path(sys.executable).parent/'LICENSE.txt'
    if python_license.exists(): shutil.copy2(python_license,notices/'Python-LICENSE.txt')
    for name in ('tcl8.6','tk8.6'):
        source=ROOT/'runtime/tcl'/name/'license.terms'
        if not source.exists() and os.environ.get('TCL_LIBRARY'):
            source=Path(os.environ['TCL_LIBRARY']).parent/name/'license.terms'
        if source.exists(): shutil.copy2(source,notices/(name+'-license.terms'))
    (notices/'README.txt').write_text('Runtime components: Python 3.12, Tcl/Tk 8.6, Pillow 13.0.0, pystray 0.19.5, six 1.17.0. Built using PyInstaller 6.22.3. Original licenses and pystray source accompany this distribution.\n',encoding='utf-8')
    archive=ROOT/'DeskBuddy-v0.2.1-Windows-x64.zip'
    excluded={'settings.json','self-test.json','desktop-test.json','settings.tmp'}
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
        for path in sorted(app.rglob('*')):
            if path.is_file() and path.name not in excluded:
                z.write(path,Path('DeskBuddy')/path.relative_to(app))
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        assert 'DeskBuddy/DeskBuddy.exe' in z.namelist()
        assert not any(Path(name).name in excluded for name in z.namelist())
    digest=hashlib.sha256(archive.read_bytes()).hexdigest()
    (ROOT/'SHA256SUMS.txt').write_text(f'{digest}  {archive.name}\n',encoding='ascii')
    print(f'PASS: portable ZIP verified; {archive.stat().st_size/1024/1024:.1f} MB; SHA256 {digest}')

if __name__=='__main__': package()
