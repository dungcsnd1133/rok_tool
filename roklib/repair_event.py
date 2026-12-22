"""Hộp thư lỗi trực tiếp cho trợ lý (thuần Python, không mở tiến trình con).

Mỗi lỗi AUTO gặp được ghi thành một thư mục trong ``%LOCALAPPDATA%/RokBot/inbox``:
``report.json`` (máy, lý do, thời điểm, revision), ``screen.png`` (ảnh chẩn đoán) và
``state.txt`` (``moi`` / ``dang_xem`` / ``da_sua``). Web đọc hộp thư qua ``/api/status``
và hiển thị ngay trên trang điều khiển; trợ lý đọc cùng thư mục này khi kiểm tra.
Không có mã nào ở đây tự sửa mã nguồn hay chạy chương trình bên ngoài.
"""
from pathlib import Path
import json
import os
import re
import shutil
import time

ROOT = Path(__file__).resolve().parents[1]
BASE = Path(os.getenv("LOCALAPPDATA", Path.home())) / "RokBot"
OUT = BASE / "inbox"
OPEN = ("moi", "dang_xem")
MAX_ENTRIES = 200
NAME_RE = re.compile(r"^\d{8}-\d{6}-[A-Za-z0-9_-]{1,96}$")


def device_key(serial):
    return re.sub(r"[^a-zA-Z0-9_-]", "_", str(serial))


def _revision():
    try:
        from .revision import revision as current
        return current()
    except Exception:
        return ""


def _write_json(path, data):
    tmp = path.with_name(path.name + "." + str(os.getpid()) + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf8")
    tmp.replace(path)


def mark(folder, value):
    """Atomically record the state of one inbox entry."""
    folder = Path(folder)
    tmp = folder / ("state-" + str(os.getpid()) + ".tmp")
    tmp.write_text(str(value), encoding="utf8")
    tmp.replace(folder / "state.txt")


def _status(folder):
    try:
        state = (folder / "state.txt").read_text("utf8").strip()
    except OSError:
        state = ""
    if not state:
        try:
            state = json.loads((folder / "report.json").read_text("utf8")).get("status", "moi")
        except (OSError, ValueError):
            state = "moi"
    return state


def _valid_name(name):
    return bool(isinstance(name, str) and NAME_RE.fullmatch(name))


def folder_path(name):
    """Return the inbox folder for a validated entry name, else None."""
    if not _valid_name(name):
        return None
    root = OUT.resolve()
    folder = (root / name).resolve()
    if folder.parent != root or not folder.is_dir():
        return None
    return folder


def _view_tag(image):
    """Coarse screen fingerprint so different stuck screens are kept apart."""
    if image is None:
        return ""
    try:
        import cv2
        small = cv2.resize(image[80:600, 100:1180], (6, 5), interpolation=cv2.INTER_AREA)
        return " view-" + format(sum(int(v > small.mean()) << i for i, v in enumerate(small.flat)), "x")
    except Exception:
        return ""


def submit(bot, result, *, image=None):
    """Record one error for the assistant. Returns the entry name or None (deduplicated)."""
    try:
        if bot.stop_requested():
            return None
        OUT.mkdir(parents=True, exist_ok=True)
        serial = str(bot.device.serial)
        reason = re.sub("[^a-zA-Z0-9 _-]", "", str(result))[:70]
        if image is None:
            shot = BASE / "diagnostics" / (device_key(serial) + "-latest.png")
            if shot.exists() and time.time() - shot.stat().st_mtime < 60:
                try:
                    import cv2
                    cached = cv2.imread(str(shot))
                    if cached is not None:
                        reason += _view_tag(cached)
                except Exception:
                    pass
        else:
            reason += _view_tag(image)
        now = time.monotonic()
        recent = getattr(bot, "_pending_repairs", None)
        if not isinstance(recent, dict):
            recent = {}
        if now < recent.get((serial, reason), 0):
            return None
        name = time.strftime("%Y%m%d-%H%M%S") + "-" + device_key(serial) + "-" + str(time.time_ns())
        folder = OUT / name
        folder.mkdir()
        saved_image = False
        if image is not None:
            try:
                import cv2
                proof = image.copy()
                proof[630:, :660] = 0  # hide chat / account details
                saved_image = bool(cv2.imwrite(str(folder / "screen.png"), proof))
            except Exception:
                saved_image = False
            if not saved_image:
                try:
                    bot.log("Hộp thư lỗi · không lưu được ảnh lỗi.")
                except Exception:
                    pass
        created = time.time()
        report = dict(serial=serial, reason=reason, created=created,
                      created_text=time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(created)),
                      revision=_revision(), status="moi", note="", has_image=saved_image)
        _write_json(folder / "report.json", report)
        mark(folder, "moi")
        recent = {k: v for k, v in recent.items() if v > now}
        recent[(serial, reason)] = now + 120
        bot._pending_repairs = recent
        try:
            bot.log("Hộp thư lỗi · %s · %s · đã ghi #%s", serial, reason, name)
        except Exception:
            pass
        _prune()
        return name
    except Exception:
        # Never let bookkeeping break AUTO. The caller logs the failure.
        return None


def _entry(folder):
    try:
        data = json.loads((folder / "report.json").read_text("utf8"))
    except (OSError, ValueError):
        return None
    state = _status(folder)
    data = dict(data)
    data["folder"] = folder.name
    data["status"] = state
    data["has_image"] = (folder / "screen.png").is_file()
    return data


def pending():
    """Open entries grouped by (serial, reason), oldest first."""
    groups = {}
    for f in sorted(OUT.glob("*/report.json")):
        folder = f.parent
        try:
            state = _status(folder)
            if state not in OPEN:
                continue
            data = json.loads(f.read_text("utf8"))
            groups.setdefault((data["serial"], data["reason"]), []).append(folder)
        except (OSError, ValueError, KeyError):
            continue
    return groups


def errors(limit=12, include_resolved=False):
    """Newest first list for the web dashboard."""
    rows = []
    for f in OUT.glob("*/report.json"):
        row = _entry(f.parent)
        if not row:
            continue
        if not include_resolved and row["status"] not in OPEN:
            continue
        rows.append(row)
    rows.sort(key=lambda r: r.get("created", 0), reverse=True)
    if limit:
        rows = rows[:limit]
    for row in rows:
        for key in ("revision",):
            row[key] = str(row.get(key, ""))[:12]
    return rows


def resolve(name, note="", status="da_sua"):
    """Mark an entry handled (or being looked at). Returns the updated row or None."""
    folder = folder_path(name)
    if folder is None or not (folder / "report.json").is_file():
        return None
    if status not in ("moi", "dang_xem", "da_sua"):
        return None
    try:
        data = json.loads((folder / "report.json").read_text("utf8"))
    except (OSError, ValueError):
        return None
    data["status"] = status
    data["note"] = str(note or "")[:300]
    if status == "da_sua":
        data["resolved_text"] = time.strftime("%Y-%m-%d %H:%M:%S")
    _write_json(folder / "report.json", data)
    mark(folder, status)
    return _entry(folder)


def image_path(name):
    folder = folder_path(name)
    if folder is None:
        return None
    shot = folder / "screen.png"
    return shot if shot.is_file() else None


def _prune():
    try:
        folders = sorted((f.parent for f in OUT.glob("*/report.json")), key=lambda p: p.name)
    except OSError:
        return
    if len(folders) <= MAX_ENTRIES:
        return
    closed = [p for p in folders if _status(p) not in OPEN]
    for folder in closed[: max(0, len(folders) - MAX_ENTRIES)]:
        root = OUT.resolve()
        if folder.resolve().parent == root:
            shutil.rmtree(folder, ignore_errors=True)
