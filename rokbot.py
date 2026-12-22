#!/usr/bin/env python3
"""rokbot.py - cong cu tu dong choi Rise of Kingdoms tren MuMu Player (ADB).

Vi du nhanh:
    python rokbot.py status                 # xem bot dang nhin thay man hinh gi
    python rokbot.py shot                  # luu anh man hinh
    python rokbot.py run --seconds 600     # tu dong xu ly man hinh (campaign/mail/popup)
    python rokbot.py run --dry-run         # chi nhan dien, khong bam gi

Meo: tao file STOP trong thu muc nay (hoac Ctrl+C) de dung bot ngay.
"""
from __future__ import annotations

import argparse
import json
import logging
import os
import sys
import time
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import cv2  # noqa: E402

from roklib.adb import ADBError, Device, find_adb  # noqa: E402
from roklib.bot import Bot, BotStopped  # noqa: E402
from roklib.agent import SmartAgent  # noqa: E402
from roklib.ocr import read_text  # noqa: E402
from roklib.screen import describe  # noqa: E402
from roklib.vlm import DecisionCache, PlannerError, VLMPlanner  # noqa: E402
from roklib.vision import TemplateMatcher, annotate, save_png  # noqa: E402

DEFAULT_CONFIG = {
    "serial": "emulator-5554",
    "connect_addr": "127.0.0.1:16384",
    "package": "com.lilithgame.roc.gp",
    "threshold": 0.85,
    "poll_seconds": 0.9,
    "unknown_patience_seconds": 25.0,
    "run_seconds": 900,
    "max_steps": 400,
}


def load_config() -> dict:
    cfg = dict(DEFAULT_CONFIG)
    path = ROOT / "config.json"
    if path.exists():
        try:
            cfg.update(json.loads(path.read_text(encoding="utf-8-sig")))
        except Exception as exc:  # pragma: no cover
            print(f"config.json khong hop le: {exc}")
    return cfg


def setup_logger(verbose: bool = False, log_dir: Path | None = None) -> logging.Logger:
    log = logging.getLogger("rokbot")
    log.setLevel(logging.DEBUG if verbose else logging.INFO)
    log.handlers.clear()
    fmt = logging.Formatter("%(asctime)s %(levelname)-7s %(message)s", "%H:%M:%S")
    sh = logging.StreamHandler(sys.stdout)
    sh.setFormatter(fmt)
    log.addHandler(sh)
    if log_dir is not None:
        log_dir.mkdir(parents=True, exist_ok=True)
        fh = logging.FileHandler(log_dir / f"bot_{time.strftime('%Y%m%d-%H%M%S')}.log",
                                 encoding="utf-8")
        fh.setFormatter(fmt)
        log.addHandler(fh)
    return log


def make_bot(args) -> tuple[Bot, Device, TemplateMatcher]:
    cfg = load_config()
    serial = args.serial or cfg["serial"]
    adb_path = args.adb or None
    device = Device(serial, adb_path=adb_path)
    device.ensure_connected(cfg.get("connect_addr"))
    matcher = TemplateMatcher(ROOT / "templates", default_threshold=float(cfg["threshold"]))
    log = setup_logger(getattr(args, "verbose", False), ROOT / "logs")
    bot = Bot(
        device, matcher, root=ROOT,
        dry_run=getattr(args, "dry_run", False),
        poll=float(cfg["poll_seconds"]),
        unknown_patience=float(cfg["unknown_patience_seconds"]),
        logger=log,
    )
    bot.mail_cooldown = float(cfg.get("mail_cooldown_seconds", 90))
    bot.max_consecutive_defeats = int(cfg.get("max_consecutive_defeats", 3))
    return bot, device, matcher


def cmd_status(args) -> int:
    bot, device, matcher = make_bot(args)
    img, scr = bot.capture()
    full = describe(img, matcher)
    print(f"adb        : {device.adb}")
    print(f"serial     : {device.serial} ({device.state()})")
    print(f"foreground : {device.foreground()[:160]}")
    print(f"anh        : {img.shape[1]}x{img.shape[0]}")
    print(f"trang thai : {full.state}  (chi tiet: {full.detail or '-'})")
    top = sorted(full.scores.items(), key=lambda kv: -kv[1])[:10]
    print("diem template:")
    for k, v in top:
        print(f"   {k:22s} {v:.3f}")
    out = ROOT / "shots" / "status_annot.png"
    save_png(annotate(img, list(full.matches.values())), out)
    print("anh chu thich:", out)
    return 0


def cmd_shot(args) -> int:
    bot, device, matcher = make_bot(args)
    img = device.screenshot()
    out = Path(args.out) if args.out else ROOT / "shots" / time.strftime("shot_%Y%m%d_%H%M%S.png")
    save_png(img, out)
    print("da luu:", out)
    return 0


def cmd_run(args) -> int:
    bot, device, matcher = make_bot(args)
    print("BOT BAT DAU. Ctrl+C hoac tao file STOP de dung.")
    print(f"serial={device.serial} dry_run={bot.dry_run}")
    steps = []
    try:
        steps = bot.run(max_seconds=args.seconds, max_steps=args.max_steps)
    except KeyboardInterrupt:
        print("Nguoi dung dung (Ctrl+C).")
    except BotStopped as exc:
        print("Da dung:", exc)
    except ADBError as exc:
        print("Loi adb:", exc)
        return 2
    counts = Counter(s.action for s in steps)
    print("Tom tat hanh dong:")
    for k, v in counts.most_common():
        print(f"   {k:22s} x{v}")
    return 0


def cmd_template_scores(args) -> int:
    """Phan tich mot anh co san (debug template)."""
    matcher = TemplateMatcher(ROOT / "templates", default_threshold=0.85)
    img = cv2.imread(args.image)
    if img is None:
        print("khong doc duoc anh:", args.image)
        return 1
    scr = describe(img, matcher)
    print(scr.state, scr.detail)
    for k, v in sorted(scr.scores.items(), key=lambda kv: -kv[1])[:15]:
        print(f"   {k:22s} {v:.3f}")
    return 0


def cmd_ocr(args) -> int:
    """OCR mot anh (hoac man hinh dang chay) va in chu + toa do."""
    if getattr(args, "image", None):
        img = cv2.imread(args.image)
        if img is None:
            print("khong doc duoc anh:", args.image)
            return 1
    else:
        bot, device, matcher = make_bot(args)
        img = device.screenshot()
    items = read_text(img)
    for it in items:
        print(f"{it.score:.2f}  ({it.cx:4d},{it.cy:3d})  {it.text}")
    print(f"[{len(items)} dong chu]")
    return 0


def cmd_agent(args) -> int:
    """v2: template -> VLM (neu co) -> OCR semantic -> cache."""
    bot, device, matcher = make_bot(args)
    planner = None
    if not getattr(args, "no_vlm", False):
        try:
            planner = VLMPlanner(model=getattr(args, "vlm_model", None),
                                 base_url=getattr(args, "vlm_base_url", None))
            print("VLM bat:", planner.model, "@", planner.base_url)
        except PlannerError as exc:
            print("VLM chua bat:", exc)
            print("  -> van chay voi OCR fallback (dat ROK_VLM_API_KEY / ROK_VLM_MODEL de bat VLM).")
    else:
        print("VLM tat (--no-vlm) -> dung OCR fallback.")
    cache = DecisionCache(ROOT / "memory" / "vlm_actions.json")
    agent = SmartAgent(bot, planner, cache, goal=args.goal)
    print("SMART AGENT BAT DAU. Ctrl+C hoac file STOP de dung.")
    steps = []
    try:
        steps = agent.run(max_seconds=args.seconds, max_steps=args.max_steps)
    except KeyboardInterrupt:
        print("Nguoi dung dung (Ctrl+C).")
    except BotStopped as exc:
        print("Da dung:", exc)
    except ADBError as exc:
        print("Loi adb:", exc)
        return 2
    print(f"Smart steps: {len(agent.actions)}  (VLM calls: {getattr(planner, 'calls', 0)})")
    from collections import Counter
    for k, v in Counter(a.get("action", "?") for a in agent.actions).most_common():
        print(f"   smart {k:12s} x{v}")
    for k, v in Counter(s.action for s in steps).most_common():
        print(f"   {k:22s} x{v}")
    return 0


def cmd_city(args):
    from roklib.city import run_city
    from roklib.work import act
    bot, _, _ = make_bot(args)
    try:
        fn = act if args.task in ("hero","build-mill") or args.task.startswith("harvest") else run_city
        result = fn(bot, args.task, load_config()["package"], args.mode)
    except BotStopped:
        result = "stopped"
    print(result)
    return 0 if result in ("idle","preview", "ready", "follow", "upgrade observed", "training observed") or result.startswith(("open_", "select_")) else 1


def cmd_work(args):
    from roklib.work import worker, capture, inspect_panel
    bot, _, _ = make_bot(args)
    package = load_config()["package"]
    if args.cmd=="hall10":
        if package == "com.lilithgame.roc.gp" and " com.rok.gp.vn/" in bot.device.foreground():
            package = "com.rok.gp.vn"
        from roklib.recovery import supervise
        if args.mode=="execute" and os.environ.get("ROK_MUMU_SDK","1")!="0":
            from roklib.mumu_sdk import Reader
            bot.device.sdk_reader=Reader(bot.device.serial,bot.log)
        from roklib.revision import revision
        bot.loaded_revision=revision()
        bot.log("AUTO · mã đang chạy %s",bot.loaded_revision[:12])
        bot.repair_enabled=args.mode=="execute"
        bot.use_speedups=bool(args.speedups and args.mode=="execute")
        bot.log("Vật phẩm tăng tốc xây dựng · %s", "Bật" if bot.use_speedups else "Tắt")
        try:
            result=supervise(bot,package,args.mode=="execute")
            if result=="reload_verified":
                if bot.stop_requested():
                    return 1
                reader=getattr(bot.device,"sdk_reader",None)
                if reader is not None:
                    import atexit
                    reader.close()
                    atexit.unregister(reader.close)
                return 75
        except (KeyboardInterrupt,BotStopped) as exc:
            print(exc)
            return 1
        print(result)
        return 0 if result in ("preview","completed") else 1
    if args.cmd=="auto":
        from roklib.auto import run_auto
        try:
            result=run_auto(bot,package,args.mode=="execute")
        except (KeyboardInterrupt,BotStopped) as exc:
            print(exc)
            return 1
        print(result)
        return 0 if result in ("preview","completed") else 1
    if args.cmd=="campaign":
        from roklib.campaign import campaign
        try:
            result = campaign(bot,package,args.battles,args.mode=="execute")
        except (KeyboardInterrupt,BotStopped):
            result = "stopped"
        print(result)
        return 0 if result in ("preview","completed") else 1
    if args.cmd == "inspect":
        frame = capture(bot,package)
        if not frame:
            return 1
        inspect_panel(frame[0])
        return 0
    if not (0 < args.seconds < float("inf") and 10 <= args.interval <= 86400):
        return 2
    try:
        result = worker(bot,package,args.mode,args.seconds,args.interval)
        print(result)
        return 0 if result == "finished" else 1
    except (KeyboardInterrupt, BotStopped):
        return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Tu dong hoa Rise of Kingdoms (MuMu + ADB)")
    p.add_argument("--serial", default=None, help="serial adb (mac dinh emulator-5554)")
    p.add_argument("--adb", default=None, help="duong dan adb.exe (tuy chon)")
    p.add_argument("--verbose", action="store_true")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("city", help="Quản lý thành phố qua ảnh và OCR")
    s.add_argument("task", choices=("hero","build-mill","harvest","harvest-wood","harvest-food","harvest-stone","grow", "grow-wall", "wall", "social", "mill", "hall", "barracks", "infantry", "building", "training", "research"))
    s.add_argument("--mode", choices=("preview", "open", "execute"), default="preview")
    s.set_defaults(func=cmd_city)
    s = sub.add_parser("hall10",help="Tự nâng Tòa thị chính đến cấp 11")
    s.add_argument("--speedups",action="store_true")
    s.add_argument("--mode",choices=("preview","execute"),default="preview")
    s.set_defaults(func=cmd_work)
    sub.add_parser("inspect").set_defaults(func=cmd_work)
    s = sub.add_parser("auto",help="Chạy một lượt thành phố và chiến dịch")
    s.add_argument("--mode",choices=("preview","execute"),default="preview")
    s.set_defaults(func=cmd_work)
    s = sub.add_parser("campaign")
    s.add_argument("--battles",type=int,choices=(1,3,5),default=1)
    s.add_argument("--mode",choices=("preview","execute"),default="preview")
    s.set_defaults(func=cmd_work)
    s = sub.add_parser("work")
    s.add_argument("--mode", choices=("preview","execute"), default="preview")
    s.add_argument("--seconds", type=float, default=86400)
    s.add_argument("--interval", type=float, default=180)
    s.set_defaults(func=cmd_work)

    s = sub.add_parser("status", help="xem man hinh hien tai")
    s.set_defaults(func=cmd_status)

    s = sub.add_parser("shot", help="luu anh man hinh")
    s.add_argument("--out", default=None)
    s.set_defaults(func=cmd_shot)

    s = sub.add_parser("run", help="chay bot tu dong")
    s.add_argument("--seconds", type=float, default=None, help="thoi gian chay toi da")
    s.add_argument("--max-steps", type=int, default=None)
    s.add_argument("--dry-run", action="store_true", help="chi nhan dien khong bam")
    s.set_defaults(func=cmd_run)

    s = sub.add_parser("analyze", help="phan tich mot anh PNG co san")
    s.add_argument("image")
    s.set_defaults(func=cmd_template_scores)

    s = sub.add_parser("ocr", help="doc chu tren man hinh / anh bang OCR")
    s.add_argument("--image", default=None, help="anh PNG co san (mac dinh: chup man hinh)")
    s.set_defaults(func=cmd_ocr)

    s = sub.add_parser("agent", help="v2: template + VLM + OCR fallback + cache")
    s.add_argument("--seconds", type=float, default=None)
    s.add_argument("--max-steps", type=int, default=None)
    s.add_argument("--goal", default="tu dong choi Rise of Kingdoms: nhan thuong va danh campaign")
    s.add_argument("--dry-run", action="store_true")
    s.add_argument("--no-vlm", action="store_true")
    s.add_argument("--vlm-model", default=None)
    s.add_argument("--vlm-base-url", default=None)
    s.set_defaults(func=cmd_agent)
    return p


def main(argv: list[str] | None = None) -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    args = build_parser().parse_args(argv)
    cfg = load_config()
    if getattr(args, "seconds", "x") is None:
        args.seconds = float(cfg["run_seconds"])
    if getattr(args, "max_steps", "x") is None:
        args.max_steps = int(cfg["max_steps"])
    try:
        return args.func(args)
    except ADBError as exc:
        print("LOI ADB:", exc)
        return 2


if __name__ == "__main__":
    # Keep the dashboard process handle, serial, args and stop control intact.
    code=main()
    while code==75:
        import importlib,runpy
        for key in list(sys.modules):
            if key=="roklib" or key.startswith("roklib."):
                sys.modules.pop(key,None)
        importlib.invalidate_caches()
        code=runpy.run_path(str(ROOT/"rokbot.py"),run_name="rokbot_reload")["main"]()
    raise SystemExit(code)
