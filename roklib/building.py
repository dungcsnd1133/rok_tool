"""OCR planner for an already open building panel."""
from __future__ import annotations

import re
from .ocr import normalize_text

_BUILDINGS = {
    "TOA THI CHINH", "TOA THI CHANH", "TUONG THANH", "HOC VIEN",
    "NONG TRAI", "XUONG GO", "MO DA", "MO VANG", "KHO", "BENH VIEN",
    "DOANH TRAI", "CHUONG NGUA", "TRAI BAN CUNG", "TRUNG TAM LIEN MINH",
}
_BLOCK = re.compile(
    r"\b(?:DA QUY|GEMS?|MUA|NGAY|LAP TUC|TANG TOC|XAC NHAN|CANH BAO|"
    r"KHONG DU|THIEU|YEU CAU|CHUA DU|DANG XAY|DANG NANG|BAN|THUE|"
    r"SU DUNG|HUY|PHA HUY|HUAN LUYEN|NGHIEN CUU|CHI HUY|TRANG BI)\b"
)
_LEVEL = r"(?:CAP|LV|LEVEL) [1-9][0-9]?"


def plan_building(texts: list[str]) -> tuple[str, str] | None:
    """Suggest a unique ordinary upgrade button with explicit context."""
    lines = [normalize_text(text) for text in texts]
    if _BLOCK.search(" ".join(lines)) or any("💎" in t for t in texts):
        return None
    buttons = [text for text, line in zip(texts, lines) if line == "NANG CAP"]
    if len(buttons) != 1:
        return None
    names = []
    levels = []
    for line in lines:
        title = re.sub(" " + _LEVEL + "$", "", line)
        if title in _BUILDINGS:
            names.append(title)
            line = line[len(title):].strip()
        if re.fullmatch(_LEVEL, line):
            levels.append(line)
    if len(names) != 1 or not levels:
        return None
    if not any(line in {"THOI GIAN XAY DUNG", "THOI GIAN NANG CAP"}
               or re.fullmatch(r"[0-9]{1,2}:[0-5][0-9]:[0-5][0-9]", raw.strip())
               for raw, line in zip(texts, lines)):
        return None
    return "building_upgrade", buttons[0]
