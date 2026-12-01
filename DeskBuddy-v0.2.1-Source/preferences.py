"""Portable preferences: no account, network, or input data."""
import json
import sys
from pathlib import Path

def app_dir():
    return Path(sys.executable).parent if getattr(sys,'frozen',False) else Path(__file__).resolve().parent

def load(path):
    try:
        data=json.loads(path.read_text(encoding='utf-8'))
        if not isinstance(data,dict): return {}
        return data
    except (OSError,ValueError): return {}

def save(path,data):
    temp=path.with_suffix('.tmp')
    try:
        temp.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
        temp.replace(path)
    except OSError:
        return False
    return True
