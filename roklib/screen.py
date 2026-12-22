"""Screen classification: turns a raw frame into a named game state."""
from __future__ import annotations

from dataclasses import dataclass, field

import cv2
import numpy as np

from .vision import Match, TemplateMatcher

# State anchor templates checked in this order (first hit wins).
STATE_CHECKS: list[tuple[str, str, float]] = [
    ("victory", "state_victory", 0.80),       # CHIEN THANG banner
    ("defeat", "state_defeat", 0.80),         # THAT BAI banner
    ("afk_reward", "state_afk", 0.80),        # PHAN THUONG AFK popup
    ("offer", "state_offer", 0.80),           # Thuong Nap Lan Dau
    ("warning", "state_warning", 0.80),       # CANH BAO dialog
    ("exit_confirm", "state_exit_confirm", 0.80),  # Thoat tro choi?
    ("advisor", "state_advisor", 0.88),       # Co Van dialog over campaign
    ("notice", "state_notice", 0.80),         # BANG THONG BAO
    ("profile", "state_profile", 0.80),       # HO SO THONG DOC
    ("mail", "state_mail", 0.80),             # Doc va nhan tat
    ("formation", "state_formation", 0.80),   # TRIEN KHAI NHANH button
    ("campaign", "state_campaign", 0.80),     # CON DUONG BAO THU title
]

# Action buttons that can appear on top of other screens.
BUTTON_CHECKS: list[tuple[str, str, float]] = [
    ("btn_xacnhan", "btn_xacnhan", 0.85),     # blue XAC NHAN in reward popup
    ("btn_huy", "btn_huy", 0.85),             # blue HUY in exit dialog
    ("btn_co", "btn_co", 0.85),               # red CO in warning dialog
    ("btn_khong", "btn_khong", 0.85),         # blue KHONG in warning dialog
    ("btn_afk_claim", "btn_afk_claim", 0.85), # green NHAN in AFK popup
    ("btn_tieptuc", "btn_tieptuc", 0.85),     # blue TIEP TUC on victory
    ("btn_campaign_claim", "btn_campaign_claim", 0.85),  # green NHAN campaign
    ("btn_campaign_start", "btn_campaign_start", 0.85),  # BAT DAU campaign
    ("btn_formation_start", "btn_formation_start", 0.85),# BAT DAU formation
    ("btn_quick_deploy", "btn_quick_deploy", 0.85),      # TRIEN KHAI NHANH
]

# Close button for generic light popups (used only when no state anchor matches).
# NOTE: do not put close_profile / close_mail / close_offer here - their X
# glyphs also appear in the battle HUD, which made the bot tap the battle
# screen instead of waiting for the result.  Those screens are recognised by
# their own state anchors + explicit handlers in bot.py.
CLOSE_CHECKS: list[tuple[str, str, float]] = [
    ("close_popup_light", "close_popup_light", 0.90),
]


@dataclass
class Screen:
    """Result of classifying one frame."""

    state: str = "unknown"            # e.g. victory, city, city_menu, popup, unknown
    detail: str = ""                  # extra info (e.g. popup template name)
    matches: dict[str, Match] = field(default_factory=dict)
    scores: dict[str, float] = field(default_factory=dict)

    def has(self, name: str) -> bool:
        return name in self.matches

    def center(self, name: str) -> tuple[int, int] | None:
        m = self.matches.get(name)
        return (m.x, m.y) if m else None

    def __str__(self) -> str:
        keys = ", ".join(f"{k}:{v:.2f}" for k, v in sorted(self.scores.items(),
                                                             key=lambda kv: -kv[1])[:6])
        return f"Screen(state={self.state}, detail={self.detail}, top=[{keys}])"


def classify(screen: np.ndarray, matcher: TemplateMatcher, state_th: float = 0.80) -> Screen:
    """Classify a BGR frame into a game state."""
    result = Screen()
    gray = cv2.cvtColor(screen, cv2.COLOR_BGR2GRAY)

    def find(name: str, threshold: float) -> Match | None:
        # Record even weak peaks for diagnostics without a second correlation.
        peak = matcher.find(gray, name, threshold=-float("inf"))
        result.scores[name] = peak.score if peak else 0.0
        return peak if peak and peak.score >= threshold else None

    # ---- 1. full-page state anchors ----
    detected_state = None
    for state, tpl, th in STATE_CHECKS:
        m = find(tpl, th)
        if m is not None and detected_state is None:
            detected_state = state
            result.matches[tpl] = m

    # ---- 2. buttons on top of pages ----
    for key, tpl, th in BUTTON_CHECKS:
        m = find(tpl, th)
        if m is not None:
            result.matches.setdefault(key, m)

    if detected_state is None:
        from .campaign import quick_deploy
        if quick_deploy(screen):
            start=find("btn_formation_start",.55)
            if start and 660<start.x<845 and 605<start.y<670:
                detected_state="formation"
                result.matches["btn_formation_start"]=start

    if detected_state is not None:
        result.state = detected_state
        # Within "campaign", remember whether a claim button exists.
        if detected_state == "campaign":
            result.detail = "claimable" if result.has("btn_campaign_claim") else "startable"
        return result

    # ---- 3. city variants ----
    m = find("place_cancel", 0.80)
    if m is not None:
        result.state = "placement"
        result.matches["place_cancel"] = m
        return result

    m_menu = find("menu_baothu", 0.88)
    m_ham = find("city_hammer", 0.80)
    if m_menu is not None or m_ham is not None:
        if m_ham is not None:
            result.matches["city_hammer"] = m_ham
        if m_menu is not None:
            result.matches["menu_baothu"] = m_menu
            result.state = "city_menu"
        else:
            result.state = "city"
        return result

    # ---- 4. floating rewards / generic popup with XAC NHAN ----
    if result.has("btn_xacnhan"):
        result.state = "popup_confirm"
        return result

    # ---- 5. any other popup whose close (X) button is recognisable ----
    for key, tpl, th in CLOSE_CHECKS:
        m = find(tpl, th)
        if m is not None:
            result.matches[key] = m
            result.state = "popup"
            result.detail = key
            return result

    result.state = "unknown"
    return result


def describe(screen: np.ndarray, matcher: TemplateMatcher) -> Screen:
    """Verbose helper for debugging: classify + scores of every state anchor."""
    s = classify(screen, matcher)
    optional = ["place_cancel", "city_hammer", "menu_baothu"]
    optional.extend(tpl for _, tpl, _ in CLOSE_CHECKS)
    for tpl in optional:
        if tpl not in s.scores:
            s.scores[tpl] = matcher.score(screen, tpl)
    return s
