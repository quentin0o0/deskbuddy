"""Export an English GitHub source bundle, press kit, and release checksums."""
from pathlib import Path
import re
import zipfile
import hashlib

ROOT=Path(__file__).resolve().parent
HAN=re.compile('[\u3400-\u4dbf\u4e00-\u9fff]')

def archive(target,files,prefix=''):
    with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED) as z:
        for p in sorted(files):
            name=str(Path(prefix)/p.relative_to(ROOT)).replace('\\','/')
            assert name.isascii(),name
            if p.suffix in ('.py','.pyw','.md','.txt','.ps1','.bat'):
                assert not HAN.search(p.read_text(encoding='utf-8')),name
            z.write(p,name)
    with zipfile.ZipFile(target) as z: assert z.testzip() is None

def export():
    sources=[p for p in ROOT.iterdir() if p.is_file() and
             (p.suffix in ('.py','.pyw','.md','.ps1','.bat') or p.name in
              ('.gitignore','requirements.txt','requirements-build.txt','QUICKSTART.txt'))]
    for folder in ('assets','media'):
        sources.extend(p for p in (ROOT/folder).rglob('*') if p.is_file())
    sources.extend(p for p in (ROOT/'release-materials').glob('*') if p.suffix in ('.md','.txt'))
    source=ROOT/'DeskBuddy-v0.2.1-Source.zip'
    archive(source,sources)
    press=ROOT/'DeskBuddy-v0.2.1-Press-Kit.zip'
    archive(press,[p for p in (ROOT/'release-materials').rglob('*') if p.is_file()])
    downloads=[ROOT/'DeskBuddy-v0.2.1-Windows-x64.zip',source,press]
    (ROOT/'SHA256SUMS.txt').write_text(''.join(
        f'{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}\n' for p in downloads),encoding='ascii')
    for p in downloads: print(f'PASS: {p.name} ({p.stat().st_size/1024/1024:.2f} MB)')

if __name__=='__main__': export()
