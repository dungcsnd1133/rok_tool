"""Two loopback listeners, one job registry. Only 8766 belongs behind the tunnel."""
from http.cookies import SimpleCookie, CookieError
from collections import deque
import base64
import hashlib
from roklib.features import validate as auto_features
import os
import sqlite3
from contextlib import closing
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import re
import secrets
import subprocess
import threading
import time
from urllib.parse import urlsplit, parse_qs
import cv2
from dashboard import command, FLAGS, find_adb
from roklib.adb import Device, ADBError
from roklib import repair_event

ROOT = Path(__file__).resolve().parent
HOST = "auto.hoantienmuasam.net"
LOCAL = "127.0.0.1:8765"
PACKAGE = json.loads((ROOT/"config.json").read_text(encoding="utf-8-sig"))["package"]
COOKIE = "__Host-rokbot"
jobs = {}
lock = threading.RLock()
stream = threading.BoundedSemaphore(2)
reports = {}


def pairing_image(code):
    # The fragment is removed by the phone before login and stays out of HTTP logs.
    image = cv2.QRCodeEncoder_create().encode(f"https://{HOST}/#pair={code}")
    image = cv2.copyMakeBorder(image,4,4,4,4,cv2.BORDER_CONSTANT,value=255)
    image = cv2.resize(image,None,fx=7,fy=7,interpolation=cv2.INTER_NEAREST)
    return base64.b64encode(cv2.imencode(".png",image)[1]).decode("ascii")


def collect(proc, report):
    with proc.stdout as output:
        for line in output:
            with lock:
                report["lines"].append(line.rstrip()[:450])
    proc.wait()
    with lock:
        report["ended"] = time.monotonic()


class Access:
    def __init__(self, path=None):
        self.path = path or Path(os.environ.get("LOCALAPPDATA",Path.home()))/"RokBot"/"sessions.sqlite3"
        self.code = None
        self.remaining = 0

    def database(self):
        self.path.parent.mkdir(parents=True,exist_ok=True)
        db = sqlite3.connect(self.path, isolation_level=None)
        db.execute("CREATE TABLE IF NOT EXISTS sessions (digest BLOB PRIMARY KEY, expires INTEGER NOT NULL)")
        return db

    @staticmethod
    def digest(token):
        return hashlib.sha256(token.encode("utf-8")).digest()

    def logout(self,token):
        with closing(self.database()) as db:
            db.execute("DELETE FROM sessions WHERE digest=?", (self.digest(token),))

    def revoke(self):
        self.code = None
        self.remaining = 0
        with closing(self.database()) as db:
            db.execute("DELETE FROM sessions")

    def issue(self):
        self.code = f"{secrets.randbelow(10**12):012d}"
        self.expiry = time.monotonic()+300
        self.remaining = 5
        return self.code

    def redeem(self, code):
        now = time.monotonic()
        if not self.code or self.remaining <= 0 or self.expiry <= now:
            return None
        self.remaining -= 1
        if not isinstance(code,str) or not code.isascii() or not secrets.compare_digest(code,self.code):
            return None
        self.code = None
        token = secrets.token_urlsafe(32)
        with closing(self.database()) as db:
            timestamp = int(time.time())
            db.execute("DELETE FROM sessions WHERE expires<=?", (timestamp,))
            db.execute("INSERT INTO sessions VALUES (?,?)",(self.digest(token),timestamp+43200))
        return token

    def valid(self, token):
        if not token or len(token)!=43:
            return False
        with closing(self.database()) as db:
            return bool(db.execute("SELECT 1 FROM sessions WHERE digest=? AND expires>?",
                                   (self.digest(token),time.time())).fetchone())


access = Access()


def reconcile(aliases):
    # The Android boot UUID changes on restart, even if the worker survives.
    # Reattach the same live worker before accepting another run request.
    with lock:
        for old,(proc,task) in list(jobs.items()):
            if proc.poll() is not None or "--serial" not in proc.args:
                continue
            serial=proc.args[proc.args.index("--serial")+1]
            boot=aliases.get(serial)
            if not boot or boot==old:
                continue
            other=jobs.get(boot)
            if other and other[0].poll() is None:
                continue
            jobs[boot]=jobs.pop(old)
            reports[boot]=reports.pop(old)

def devices():
    result = subprocess.run([find_adb(),"devices"],capture_output=True,text=True,
                            timeout=6,creationflags=FLAGS,check=True)
    serials = [s[0] for row in result.stdout.splitlines() if len(s:=row.split())==2
               and s[1]=="device" and re.fullmatch(r"(?:emulator-|127\.0\.0\.1:)\d+",s[0])]
    unique = {}
    aliases = {}
    for serial in sorted(serials,key=lambda s:(s!="emulator-5554",not s.startswith("127.0.0.1:"))):
        try:
            boot = Device(serial).shell("cat","/proc/sys/kernel/random/boot_id",timeout=3)
        except ADBError:
            continue
        if re.fullmatch(r"[a-f0-9-]{36}",boot):
            aliases[serial]=boot
            unique.setdefault(boot,serial)
    reconcile(aliases)
    return {v:k for k,v in unique.items()}


def game(device):
    focus = device.foreground()
    return any(re.search(r"(?:^|\s)" + re.escape(package) + "/", focus)
               for package in (PACKAGE, "com.rok.gp.vn"))


class Handler(BaseHTTPRequestHandler):
    def reply(self,code,value,kind="application/json; charset=utf-8",cookie=None):
        data = value if isinstance(value,bytes) else json.dumps(value).encode()
        self.send_response(code)
        self.send_header("Content-Type",kind)
        self.send_header("Content-Length",str(len(data)))
        self.send_header("Cache-Control","private, no-store")
        self.send_header("X-Frame-Options","DENY")
        self.send_header("Referrer-Policy","same-origin")
        self.send_header("Content-Security-Policy","default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' blob: data:; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
        self.send_header("X-Content-Type-Options","nosniff")
        if cookie is not None:
            self.send_header("Set-Cookie",f"{COOKIE}={cookie}; Path=/; Secure; HttpOnly; SameSite=Strict; Max-Age={43200 if cookie else 0}")
        self.end_headers()
        if self.command!="HEAD":
            self.wfile.write(data)

    def authorized(self):
        with lock:
            return not self.server.public or access.valid(self.token)

    def handle_api(self):
        public = self.server.public
        host = HOST if public else LOCAL
        if self.headers.get("Host")!=host or (public and self.headers.get("X-Forwarded-Proto")!="https"):
            return self.reply(403,{"reason":"host"})
        url = urlsplit(self.path)
        path = url.path
        post = self.command=="POST"
        if not post and path in ("/","/index.html"):
            return self.reply(200,(ROOT/"web/index.html").read_bytes(),"text/html; charset=utf-8")
        jar = SimpleCookie(self.headers.get("Cookie",""))
        self.token = jar[COOKIE].value if COOKIE in jar else ""
        if post:
            origin = ("https://" if public else "http://")+host
            if self.headers.get("Origin")!=origin:
                return self.reply(403,{"reason":"origin"})
            if self.headers.get("X-RokBot")!="local":
                return self.reply(403,{"reason":"header"})
            size = int(self.headers.get("Content-Length",0))
            if not 0<size<1024:
                raise ValueError()
            req = json.loads(self.rfile.read(size))
            if not isinstance(req,dict):
                raise ValueError()
            with lock:
                if public and path=="/api/login":
                    token = access.redeem(req.get("code"))
                    if not token:
                        return self.reply(401,{"error":"Mã sai hoặc đã hết hạn."})
                    return self.reply(200,{"ok":True},cookie=token)
                if public and path=="/api/logout":
                    access.logout(self.token)
                    return self.reply(200,{"ok":True},cookie="")
                if not public and path=="/api/pair":
                    code = access.issue()
                    return self.reply(200,{"code":code,"qr":pairing_image(code)})
                if not public and path=="/api/revoke":
                    access.revoke()
                    return self.reply(200,{"ok":True})
        if not self.authorized():
            return self.reply(401,{"error":"Cần đăng nhập."})
        if path not in (("/api/run","/api/stop","/api/errors") if post else ("/api/status","/api/frame","/api/errors","/api/error_image")):
            return self.reply(404,{})
        if path=="/api/errors" and not post:
            return self.reply(200,{"errors":repair_event.errors(limit=50,include_resolved=True)})
        if path=="/api/errors" and post:
            row=repair_event.resolve(req.get("folder",""),req.get("note",""),req.get("status","da_sua"))
            if row is None:
                return self.reply(404,{"error":"Không tìm thấy lỗi trong hộp thư."})
            return self.reply(200,{"ok":True,"error":row})
        if path=="/api/error_image":
            shot=repair_event.image_path(parse_qs(url.query).get("folder",[""])[0])
            if shot is None:
                return self.reply(404,{})
            return self.reply(200,shot.read_bytes(),"image/png")
        mapping = devices()
        if path=="/api/status":
            rows = []
            with lock:
                for serial,boot in mapping.items():
                    proc,task = jobs.get(boot,(None,""))
                    status = "idle" if not proc else ("running" if proc.poll() is None else
                             ("done" if proc.returncode==0 else "stopped"))
                    report = reports.get(boot)
                    row = dict(serial=serial,task=task,status=status,speedups=bool(report and report.get("speedups")))
                    if report:
                        if status=="stopped" and not report["cancelled"]:
                            row["status"]="attention"
                        row.update(features=report.get("features"),lines=list(report["lines"]),mode=report["mode"],
                                   elapsed=int((report.get("ended") or time.monotonic())-report["start"]))
                    rows.append(row)
            return self.reply(200,dict(featureSelection=True,local=not public,devices=rows,errors=repair_event.errors(limit=8)))
        serial = req["serial"] if post else parse_qs(url.query)["serial"][0]
        boot = mapping[serial]
        device = Device(serial)
        if not post:
            if not stream.acquire(False):
                return self.reply(429,{})
            try:
                if not game(device):
                    return self.reply(409,{})
                img = device.screenshot(retries=1)
                if not game(device) or not self.authorized():
                    return self.reply(409,{})
                if img.shape[1]>960:
                    img = cv2.resize(img,(960,round(960*img.shape[0]/img.shape[1])))
                ok,data = cv2.imencode(".jpg",img,[cv2.IMWRITE_JPEG_QUALITY,74])
                if not ok:
                    return self.reply(503,{})
                return self.reply(200,data.tobytes(),"image/jpeg")
            finally:
                stream.release()
        if path=="/api/run" and not game(device):
            return self.reply(409,{"error":"Hãy mở game trước."})
        with lock:
            if not self.authorized():
                return self.reply(401,{})
            proc,_ = jobs.get(boot,(None,None))
            live = proc and proc.poll() is None
            if path=="/api/stop":
                if live:
                    reports[boot]["cancelled"]=True
                    proc.terminate()
            else:
                if live:
                    return self.reply(409,{"error":"Đang chạy."})
                args = command(serial,req["task"],req.get("mode","preview"))
                speedups=req.get("speedups",req["task"]=="hall10" and req.get("mode")=="execute")
                if type(speedups) is not bool:
                    raise ValueError()
                if speedups:
                    if req["task"]!="hall10" or req.get("mode")!="execute":
                        raise ValueError()
                    args.append("--speedups")
                if req["task"]=="work":
                    duration = req.get("seconds",86400)
                    interval = req.get("interval",180)
                    if duration not in (600,3600,21600,86400) or interval not in (60,180,600):
                        raise ValueError()
                    args[args.index("--seconds")+1]=str(int(duration))
                    args.extend(["--interval",str(int(interval))])
                env=os.environ.copy()
                env.pop("ROKBOT_FEATURES",None)
                features=None
                if req["task"]=="hall10" and req.get("mode")=="execute":
                    features=auto_features(req.get("features"))
                    if speedups and "build" not in features and not (
                            serial=="emulator-5554" and req.get("speedups") is True
                            and ("quests" in features or "training" in features)):
                        args.remove("--speedups")
                        speedups=False
                    env["ROKBOT_FEATURES"]=",".join(features)
                elif "features" in req:
                    raise ValueError()
                proc = subprocess.Popen(args,cwd=ROOT,creationflags=FLAGS,env=env,
                                        stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                                        text=True,encoding="utf-8",errors="replace")
                jobs[boot] = proc,req["task"]
                report = dict(lines=deque(maxlen=15),start=time.monotonic(),
                              cancelled=False,features=features,mode=req.get("mode","preview"),speedups=speedups)
                reports[boot] = report
                threading.Thread(target=collect,args=(proc,report),daemon=True).start()
        self.reply(200,{"ok":True})

    def do_GET(self):
        self.connection.settimeout(12)
        try:
            self.handle_api()
        except (TypeError,ValueError,KeyError,IndexError,CookieError):
            self.reply(400,{})
        except (BrokenPipeError,ConnectionResetError):
            pass
        except sqlite3.Error:
            self.reply(503,{"error":"Session storage unavailable"})
        except (OSError,RuntimeError,subprocess.SubprocessError):
            self.reply(503,{"error":"ADB unavailable"})

    do_HEAD = do_GET
    do_POST = do_GET


if __name__=="__main__":
    local = ThreadingHTTPServer(("127.0.0.1",8765),Handler)
    remote = ThreadingHTTPServer(("127.0.0.1",8766),Handler)
    local.public,remote.public = False,True
    threading.Thread(target=remote.serve_forever,daemon=True).start()
    local.serve_forever()
