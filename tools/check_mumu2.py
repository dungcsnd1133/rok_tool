"""Read-only local check of MuMu 2. Do not restart cancelled jobs or interfere with layout editing."""
import json
import os
from pathlib import Path
from datetime import datetime
from urllib.request import urlopen
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from roklib.adb import Device
import cv2

SERIAL = "127.0.0.1:16416"
root=Path(os.environ["LOCALAPPDATA"])/"RokBot"/"diagnostics"
root.mkdir(exist_ok=True,parents=True)
report={"time":datetime.now().isoformat(timespec="seconds"),"serial":SERIAL}
try:
    with urlopen("http://127.0.0.1:8765/api/status",timeout=25) as r:
        row=next((d for d in json.load(r)["devices"] if d["serial"]==SERIAL),None)
    if not row:
        raise RuntimeError("MuMu 2 disconnected")
    report.update(state=row["status"],last=row.get("lines",[])[-3:])
    device=Device(SERIAL)
    if "com.rok.gp.vn/" not in device.foreground():
        report["issue"]="Game not in foreground"
    else:
        im=device.screenshot()
        report["resolution"]=list(im.shape[:2])
        if im.shape[:2]!=(720,1280) or im.std()<3:
            report["issue"]="Unexpected frame"
        if row["status"]=="attention":
            report["issue"]="AUTO needs attention"
        if report.get("issue") and "com.rok.gp.vn/" in device.foreground():
            im[630:,:660]=0
            cv2.imwrite(str(root/"mumu2-check.png"),im)
except Exception as exc:
    report["issue"]=str(exc)
with (root/"mumu2-check.jsonl").open("a",encoding="utf-8") as log:
    print(json.dumps(report,ensure_ascii=False),file=log)
