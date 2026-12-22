"""State-machine auto player for Rise of Kingdoms (MuMu, ADB).

The bot only taps buttons that were positively identified by template
matching (never blind coordinates) so it should not trigger purchases or
destroy in-game items.
"""
from __future__ import annotations

import logging
import time
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np

from .adb import ADBError, Device
from .screen import Screen, classify, describe
from .vision import Match, TemplateMatcher, annotate, save_png


@dataclass
class Step:
    state: str
    detail: str
    action: str
    tapped: tuple[int, int] | None = None


class BotStopped(Exception):
    pass


class Bot:
    def __init__(self, device: Device, matcher: TemplateMatcher, *,
                 root: str | Path, dry_run: bool = False,
                 poll: float = 0.9, unknown_patience: float = 25.0,
                 logger: logging.Logger | None = None):
        self.device = device
        self.matcher = matcher
        self.root = Path(root)
        self.dry_run = dry_run
        self.poll = poll
        self.unknown_patience = unknown_patience
        self.logger = logger or logging.getLogger("rokbot")
        self.stop_file = self.root / "STOP"
        self.shots_dir = self.root / "shots"
        self.templates_dir = self.root / "templates"
        self.unknown_shot_dir = self.root / "logs" / "unknown"
        self.unknown_shot_dir.mkdir(parents=True, exist_ok=True)
        self.unknown_since: float | None = None
        self.unknown_count = 0
        self.mail_active = False
        self.last_result = None
        self.result_tapped = False
        self.last_mail_close = 0.0
        self.mail_cooldown = 90.0
        self.max_consecutive_defeats = 3
        self.consecutive_defeats = 0
        self.wins = 0
        self.defeats = 0

    # ------------------------------------------------------------------ basics
    def log(self, msg: str, *args) -> None:
        self.logger.info(msg, *args)

    def stop_requested(self) -> bool:
        return self.stop_file.exists()

    def sleep(self, seconds: float) -> None:
        end = time.time() + seconds
        while time.time() < end:
            if self.stop_requested():
                raise BotStopped("STOP file xuat hien")
            time.sleep(min(0.3, max(0.0, end - time.time())))

    def capture(self) -> tuple[np.ndarray, Screen]:
        img = self.device.screenshot()
        scr = classify(img, self.matcher)
        return img, scr

    def tap(self, x: int, y: int, wait: float = 0.9, why: str = "") -> None:
        self.log("tap (%d,%d) %s", int(x), int(y), f"- {why}" if why else "")
        if self.dry_run:
            return
        self.device.tap(int(x), int(y))
        if wait:
            self.sleep(wait)

    def tap_match(self, m: Match, wait: float = 0.9, why: str = "") -> None:
        self.tap(m.x, m.y, wait, why or m.name)

    def back(self, wait: float = 1.2) -> None:
        self.log("keyevent BACK")
        if not self.dry_run:
            self.device.back()
            self.sleep(wait)

    def save_debug(self, img: np.ndarray, tag: str, annotated: Screen | None = None) -> Path:
        p = self.root / "logs" / f"debug_{tag}_{time.strftime('%H%M%S')}.png"
        save_png(img, p)
        if annotated is not None and annotated.matches:
            save_png(annotate(img, list(annotated.matches.values())),
                     p.with_name(p.stem + "_annot.png"))
        return p

    # ------------------------------------------------------------------ actions
    def _find(self, img: np.ndarray, name: str, th: float = 0.85) -> Match | None:
        return self.matcher.find(img, name, th)

    def step(self, img: np.ndarray, scr: Screen) -> Step:
        """Perform one action appropriate for the classified screen."""
        st = scr.state
        new_result = self.last_result != st
        if st in ("formation", "campaign"):
            self.last_result = None
        elif st in ("victory", "defeat"):
            if not new_result and self.result_tapped:
                return Step(st, scr.detail, "no_action")
            self.last_result = st
            self.result_tapped = False
        if self.mail_active and st in ("city", "city_menu"):
            self.last_mail_close = time.time()
            self.mail_active = False

        if st == "victory":
            if new_result:
                self.wins += 1
            self.consecutive_defeats = 0
            m = self._find(img, "btn_tieptuc")
            if m is None:
                m = self._find(img, "btn_trangchinh")
            if m is not None:
                self.tap_match(m, 1.4, "CHIEN THANG -> TIEP TUC")
                self.result_tapped = True
                return Step(st, scr.detail, "victory_continue", (m.x, m.y))
            return Step(st, scr.detail, "victory_no_button")

        if st == "formation":
            # The BAT DAU button pulses slightly, so its correlation can drop
            # to ~0.75.  The formation screen anchor already proves we are
            # here, so accept a much lower threshold.
            m = self._find(img, "btn_formation_start", 0.55)
            if m is not None:
                self.tap_match(m, 1.8, "formation -> BAT DAU")
                return Step(st, scr.detail, "formation_start", (m.x, m.y))
            return Step(st, scr.detail, "no_action")

        if st == "defeat":
            if new_result:
                self.defeats += 1
                self.consecutive_defeats += 1
            if self.consecutive_defeats >= self.max_consecutive_defeats:
                raise BotStopped(
                    f"thua {self.consecutive_defeats} tran lien tiep - dung bot "
                    "de tranh tieu hao tai nguyen")
            m = self._find(img, "btn_defeat_home", 0.90)
            if m is not None:
                self.tap_match(m, 1.6, "THAT BAI -> TRANG CHINH")
                self.result_tapped = True
                return Step(st, scr.detail, "defeat_home", (m.x, m.y))

        if st == "advisor":
            m = self._find(img, "btn_dialog_next", 0.88)
            if m is not None:
                self.tap_match(m, 1.2, "Co Van -> trang tiep theo")
                return Step(st, scr.detail, "advisor_next", (m.x, m.y))

        if st == "campaign":
            if scr.detail == "claimable" or self._find(img, "btn_campaign_claim") is not None:
                m = self._find(img, "btn_campaign_claim") or self._find(img, "btn_campaign_start")
                if m is not None:
                    self.tap_match(m, 1.6, "campaign -> NHAN thuong")
                    return Step(st, scr.detail, "campaign_claim", (m.x, m.y))
            m = self._find(img, "btn_campaign_start")
            if m is not None:
                self.tap_match(m, 1.8, "campaign -> BAT DAU")
                return Step(st, scr.detail, "campaign_start", (m.x, m.y))

        if st == "afk_reward":
            m = self._find(img, "btn_afk_claim")
            if m is not None:
                self.tap_match(m, 1.6, "AFK popup -> NHAN")
                return Step(st, scr.detail, "afk_claim", (m.x, m.y))

        if st == "popup_confirm":
            m = scr.matches.get("btn_xacnhan") or self._find(img, "btn_xacnhan", 0.90)
            if m is not None:
                self.tap_match(m, 1.6, "XAC NHAN")
                return Step(st, scr.detail, "confirm", (m.x, m.y))

        if st == "offer":
            m = self._find(img, "close_offer", 0.88)
            if m is not None:
                self.tap_match(m, 1.4, "dong offer popup")
                return Step(st, scr.detail, "offer_close", (m.x, m.y))
            self.back()
            return Step(st, scr.detail, "offer_back")

        if st == "mail":
            self.mail_active = True
            m = scr.matches.get("state_mail") or self._find(img, "state_mail", 0.85)
            if m is not None:
                self.tap_match(m, 1.8, "mail -> DOC VA NHAN TAT")
                return Step(st, scr.detail, "mail_claim_all", (m.x, m.y))
            m = self._find(img, "close_mail", 0.90)
            if m is not None:
                self.tap_match(m, 1.4, "dong mail")
                self.last_mail_close = time.time()
                self.mail_active = False
                return Step(st, scr.detail, "mail_close", (m.x, m.y))

        if st == "warning":
            m = self._find(img, "btn_co", 0.93)
            if m is not None:
                self.tap_match(m, 1.4, "CANH BAO -> CO")
                return Step(st, scr.detail, "warning_confirm", (m.x, m.y))

        if st == "exit_confirm":
            m = self._find(img, "btn_huy", 0.93)
            if m is not None:
                self.tap_match(m, 1.2, "Thoat tro choi? -> HUY")
                return Step(st, scr.detail, "exit_cancel", (m.x, m.y))

        if st == "notice":
            m = self._find(img, "close_notice", 0.88)
            if m is not None:
                self.tap_match(m, 1.3, "dong thong bao")
                return Step(st, scr.detail, "notice_close", (m.x, m.y))

        if st == "profile":
            m = self._find(img, "close_profile", 0.88)
            if m is not None:
                self.tap_match(m, 1.3, "dong ho so thong doc")
                return Step(st, scr.detail, "profile_close", (m.x, m.y))

        if st == "placement":
            m = self._find(img, "place_cancel", 0.85)
            if m is not None:
                self.tap_match(m, 1.4, "huy dat cong trinh")
                return Step(st, scr.detail, "placement_cancel", (m.x, m.y))

        if st == "popup":
            m = scr.matches.get(scr.detail)
            if m is None:
                for k in ("close_popup_light", "close_notice", "close_offer",
                          "close_profile", "close_mail"):
                    m = scr.matches.get(k)
                    if m:
                        break
            if m is not None:
                self.tap_match(m, 1.3, f"dong popup ({scr.detail})")
                return Step(st, scr.detail, "popup_close", (m.x, m.y))

        if st == "city":
            m = self._find(img, "menu_open_btn", 0.80)
            if m is not None:
                self.tap_match(m, 1.2, "mo menu thanh pho")
                return Step(st, scr.detail, "open_menu", (m.x, m.y))

        if st == "city_menu":
            if time.time() - self.last_mail_close < self.mail_cooldown:
                # Vua dong mail xong: khong mo lai ngay (tranh vong lap).
                return Step(st, scr.detail, "mail_cooldown")
            m = self._find(img, "menu_thu", 0.88)
            if m is not None:
                self.tap_match(m, 1.6, "menu -> THU (mail)")
                return Step(st, scr.detail, "menu_mail", (m.x, m.y))

        return Step(st, scr.detail, "no_action")

    # ------------------------------------------------------------------ main loop
    def run(self, max_seconds: float = 600.0, max_steps: int = 300,
            start_state: str | None = None) -> list[Step]:
        """Run the state machine until stopped, timed out or steps exhausted."""
        t0 = time.time()
        steps: list[Step] = []
        last_state = None
        repeat = 0
        while time.time() - t0 < max_seconds and len(steps) < max_steps:
            if self.stop_requested():
                raise BotStopped("STOP file xuat hien")
            try:
                img, scr = self.capture()
            except ADBError as exc:
                self.log("loi chup man hinh: %s", exc)
                time.sleep(1.5)
                continue

            if scr.state == "unknown":
                now = time.time()
                if self.unknown_since is None:
                    self.unknown_since = now
                    self.unknown_count = 0
                    p = self.unknown_shot_dir / f"unknown_{time.strftime('%H%M%S')}.png"
                    save_png(img, p)
                    self.log("man hinh chua biet -> cho (da luu %s)", p.name)
                waited = now - self.unknown_since
                # Trong luc danh tran (hoac animation) man hinh co the chua
                # khop template nao.  Kien nhan cho, KHONG bam BACK lung tung
                # (bam BACK giua tran se mo hop thoai thoat nhiem vu).
                if waited >= self.unknown_patience:
                    self.log("van chua nhan dien duoc sau %.0fs -> tiep tuc cho", waited)
                time.sleep(1.0)
                continue

            self.unknown_since = None
            if scr.state == last_state:
                repeat += 1
            else:
                repeat = 1
                last_state = scr.state

            self.log("state=%s detail=%s (lap %d)", scr.state, scr.detail, repeat)
            step = self.step(img, scr)
            steps.append(step)
            if step.action in ("no_action", "mail_cooldown", "victory_no_button"):
                # Man hinh da nhan dien nhung chua co hanh dong phu hop
                # (vd. dang cho animation/xu ly).  Chi cho, khong bam BACK.
                time.sleep(self.poll)
            # avoid too fast action on same screen
            if step.action in ("campaign_claim", "campaign_start", "formation_start",
                               "victory_continue"):
                time.sleep(0.3)
        return steps

    # ------------------------------------------------------------------ one-shot helpers
    def wait_state(self, names: set[str] | tuple[str, ...], timeout: float = 15.0,
                   poll: float = 0.7) -> tuple[np.ndarray, Screen] | tuple[None, None]:
        end = time.time() + timeout
        while time.time() < end:
            img, scr = self.capture()
            if scr.state in names:
                return img, scr
            self.sleep(poll)
        return None, None

    def go_back_until(self, wanted: set[str] | tuple[str, ...], tries: int = 8,
                      wait: float = 1.2) -> Screen | None:
        """Press BACK until a wanted state appears (cancels exit dialogs)."""
        for _ in range(tries):
            img, scr = self.capture()
            if scr.state in wanted:
                return scr
            if scr.state == "exit_confirm":
                m = self._find(img, "btn_huy", 0.93)
                if m:
                    self.tap_match(m, 0.9, "huy thoat game")
                continue
            if scr.state == "warning":
                m = self._find(img, "btn_khong", 0.93)
                if m:
                    self.tap_match(m, 0.9, "khong thoat nhiem vu")
                    continue
            self.back(wait)
        img, scr = self.capture()
        return scr if scr.state in wanted else None
