"""Reload only a tested code revision, at a safe retry boundary."""
from pathlib import Path
import hashlib,os,time
ROOT=Path(__file__).resolve().parent
MARK=Path(os.environ.get("LOCALAPPDATA",Path.home()))/"RokBot"/"repairs"/"tested-revision.txt"

def revision():
    h=hashlib.sha256()
    for p in sorted(ROOT.glob("*.py")):
        h.update(p.name.encode())
        h.update(p.read_bytes())
    return h.hexdigest()

def publish(expected):
    if revision()!=expected:
        return False
    MARK.parent.mkdir(parents=True,exist_ok=True)
    tmp=MARK.with_suffix("."+str(os.getpid())+".tmp")
    tmp.write_text(expected,encoding="ascii")
    tmp.replace(MARK)
    return True

def ready(loaded):
    if not isinstance(loaded,str):
        return False
    try:
        checked=MARK.read_text("ascii").strip()
        return checked!=loaded and checked==revision()
    except (OSError,UnicodeError):
        return False
