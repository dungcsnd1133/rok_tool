"""SmartAgent (v2): template (nhanh) -> VLM (hiểu giao diện lạ) -> OCR -> cache.

Vòng lặp:
 1. Chụp màn hình, phân loại bằng template như bản v1.
 2. Nếu state đã biết: dùng Bot.step (nhanh, miễn phí).
 3. Nếu state = unknown:
      a) tra cache theo dHash ảnh (đã có quyết định từ trước) -> bấm luôn;
      b) gọi VLM planner (nếu cấu hình) -> lưu vào cache -> thực thi;
      c) nếu không có VLM: đọc OCR, chọn nút theo ý nghĩa chữ;
      d) vẫn không biết -> chờ (không bấm bừa).
"""
from __future__ import annotations

import time
from dataclasses import asdict
from pathlib import Path

import cv2
import numpy as np

from .bot import Bot, BotStopped, Step
from .ocr import read_text
from .semantic import ocr_lines, pick_intent
from .vlm import Action, DecisionCache

ACTION_WORDS = ("tap", "swipe", "wait", "done")


class SmartAgent:
    def __init__(self, bot: Bot, planner=None, cache: DecisionCache | None = None,
                 goal: str = "tự động chơi Rise of Kingdoms: nhận thưởng và đánh campaign",
                 use_ocr: bool = True, verbose: bool = True):
        self.bot = bot
        self.planner = planner
        self.cache = cache
        self.goal = goal
        self.use_ocr = use_ocr
        self.verbose = verbose
        self.history: list[str] = []
        self.actions: list[dict] = []

    # ------------------------------------------------------------------ helpers
    def _log(self, msg: str, *args) -> None:
        self.bot.logger.info(msg, *args)

    def _note(self, text: str) -> None:
        self.history.append(text)
        if len(self.history) > 30:
            self.history = self.history[-30:]

    def _execute(self, act: Action) -> None:
        b = self.bot
        if act.action == "tap":
            b.tap(act.x, act.y, wait=1.0, why="smart: " + (act.reason or "tap"))
        elif act.action == "swipe":
            self._log("swipe (%d,%d)->(%d,%d) %s", act.x, act.y, act.x2, act.y2,
                      act.reason)
            if not b.dry_run:
                b.device.swipe(act.x, act.y, act.x2, act.y2, 350)
                b.sleep(1.0)
        elif act.action == "wait":
            secs = max(0.8, min(5.0, (act.ms or 1500) / 1000.0))
            self._log("smart: cho %.1fs (%s)", secs, act.reason or "wait")
            time.sleep(secs)
        elif act.action == "done":
            self._log("smart: VLM bao da xong muc tieu: %s", act.reason)
        self.actions.append(act.to_dict())

    # ------------------------------------------------------------------ main loop
    def run(self, max_seconds: float = 600.0, max_steps: int = 300) -> list[Step]:
        t0 = time.time()
        steps: list[Step] = []
        while time.time() - t0 < max_seconds and len(steps) < max_steps:
            if self.bot.stop_requested():
                raise BotStopped("STOP file xuat hien")
            img, scr = self.bot.capture()

            # --- fast path: template state machine (v1) ---
            if scr.state != "unknown":
                step = self.bot.step(img, scr)
                self._log("state=%s detail=%s -> %s", scr.state, scr.detail, step.action)
                steps.append(step)
                if step.action != "no_action":
                    self._note(f"{scr.state}: {step.action}")
                    continue
                time.sleep(self.bot.poll)
                continue

            # --- smart path: unknown screen ---
            self._log("man hinh la -> smart fallback")

            # (a) cache theo dHash
            if self.cache is not None:
                act = self.cache.lookup(img, self.goal)
                if act is not None:
                    self._log("cache hit: %s", act.action)
                    self._execute(act)
                    self._note(f"cache: {act.action}")
                    continue

            items = []
            if self.use_ocr:
                try:
                    items = read_text(img)
                except Exception as exc:  # OCR optional
                    self._log("OCR loi: %s", exc)

            # (b) VLM planner
            act = None
            if self.planner is not None:
                try:
                    act = self.planner.decide(
                        img, self.goal, self.history[-8:],
                        ocr_lines(items) if items else None,
                    )
                    self._log("VLM: %s (%s)", act.action, act.reason)
                    if act.action != "wait" and self.cache is not None:
                        self.cache.store(img, self.goal, act)
                except Exception as exc:
                    self._log("VLM loi: %s", exc)
                    act = None

            # (c) OCR semantic fallback
            if act is None and items:
                picked = pick_intent(items)
                if picked is not None:
                    intent, it = picked
                    act = Action("tap", it.cx, it.cy,
                                 reason=f"OCR intent {intent} ({it.text})")
                    self._log("OCR intent: %s @(%d,%d)", intent, it.cx, it.cy)

            if act is None:
                # (d) khong biet -> cho
                time.sleep(1.0)
                continue

            self._execute(act)
            self._note(f"smart: {act.action}")
            if act.action == "done":
                break

        return steps
