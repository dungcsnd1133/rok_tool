"""Single-step support decisions for already-open Vietnamese panels."""
from __future__ import annotations

import re

from .ocr import OCRItem, normalize_text

PREVIEW_ONLY = frozenset({"inventory", "donation"})
# Category, action, alternative panel titles, secondary labels, button labels.
_RULES = (
    ("hospital", "heal", {"BENH VIEN", "BENH XA"},
     {"THUONG BINH", "QUAN BI THUONG", "THOI GIAN CHUA TRI", "THOI GIAN DIEU TRI"},
     {"CHUA TRI", "DIEU TRI", "CHUA LANH"}),
    ("alliance", "help_all", {"TRO GIUP LIEN MINH", "GIUP DO LIEN MINH", "LIEN MINH"},
     {"YEU CAU TRO GIUP", "GIUP DO", "TRO GIUP"},
     {"TRO GIUP TAT CA", "GIUP DO TAT CA", "GIUP TAT CA"}),
    ("donation", "preview_donation", {"CONG NGHE LIEN MINH", "KY THUAT LIEN MINH"},
     {"DONG GOP", "LUOT QUYEN GOP", "DIEM CA NHAN", "PHAN THUONG QUYEN GOP"},
     {"QUYEN GOP", "DONATE"}),
    ("daily", "claim_daily", {"NHIEM VU HANG NGAY", "NHIEM VU NGAY"},
     {"DIEM HOAT DONG", "PHAN THUONG", "HOAT DONG HANG NGAY"},
     {"NHAN", "NHAN TAT CA", "NHAN THUONG"}),
    ("tavern", "open_free_chest", {"QUAN RUOU"},
     {"RUONG BAC", "RUONG VANG"}, {"MO MIEN PHI", "MO 1 LAN MIEN PHI"}),
    ("inventory", "preview_inventory", {"TUI DO", "DAO CU", "KHO DO"},
     {"TAI NGUYEN", "TANG TOC", "VAT PHAM"}, {"TUI DO", "DAO CU", "KHO DO"}),
)
CATEGORIES = tuple(rule[0] for rule in _RULES)
_BLOCK = re.compile(
    r"\b(?:DA QUY|GEMS?|MUA|NAP|NGAY LAP TUC|LAP TUC|XAC NHAN|CANH BAO|"
    r"KHONG DU|THIEU|HUY|SU DUNG|TRA PHI|CHI PHI DA|VIP|CHIA KHOA|"
    r"TANG TOC NGAY|CHUA TRI NGAY|DIEU TRI NGAY|KHONG THE|HET LUOT)\b"
)


def decide(items: list[OCRItem]) -> tuple[str, str, int, int] | None:
    """Preview actions point to labels only. Never execute PREVIEW_ONLY."""
    # OCR occasionally merges adjacent Vietnamese words.
    labels={label.replace(" ",""):label for rule in _RULES for group in rule[2:] for label in group}
    lines = [normalize_text(item.text) for item in items]
    lines = [labels.get(line.replace(" ",""),line) for line in lines]
    if any(re.search(r"DAQUY|XACNHAN|KHONGDU|SU DUNG|TANGTOCNGAY|NGAYLAPTUC|CANHBAO|TRAPHI|CHI PHIDA|CHIAKHOA|MUANGAY|SUDUNG|CHIPHIDA",s.replace(" ","")) for s in lines):
        return None
    if _BLOCK.search(" ".join(lines)) or any(
        any(mark in item.text for mark in ("💎", "$", "₫")) for item in items
    ):
        return None
    panels = [rule for rule in _RULES if rule[2].intersection(lines)]
    if len(panels) != 1:
        return None
    category, action, titles, details, buttons = panels[0]
    if category not in PREVIEW_ONLY and any("TANG TOC" in s for s in lines):
        return None
    trusted = {s for s, item in zip(lines, items) if item.score >= .8}
    if not trusted.intersection(titles) or not trusted.intersection(details):
        return None
    matches = [it for s, it in zip(lines, items) if s in buttons]
    if len(matches) != 1 or not matches[0].score >= .90:
        return None
    label = matches[0]
    if label.cx <= 0 or label.cy <= 0:
        return None
    return category, action, label.cx, label.cy
