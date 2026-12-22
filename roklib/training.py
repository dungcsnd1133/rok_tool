"""Only propose a single action on a preselected unit or technology."""
from .ocr import normalize_text

_BARRACKS = {"DOANH TRAI", "TRAI LINH", "TRUONG BAN CUNG", "CHUONG NGUA",
             "TRAI KY BINH", "XUONG CONG THANH"}
_UNITS = {"BO BINH", "KY BINH", "CUNG THU", "XE CONG THANH"}
_FIELDS = {"CONG NGHE QUAN SU", "CONG NGHE KINH TE", "QUAN SU", "KINH TE"}
_BLOCK = ("DA QUY", "KIM CUONG", "GEM", "NGAY", "TANG TOC", "MUA", "VIP",
          "XAC NHAN", "CANH BAO", "KHONG DU", "THIEU", "DA DAY", "DANG",
          "HUY", "KHOA", "TOI DA", "HOAN THANH", "YEU CAU CHUA DAT")
_BUTTONS = {"HUAN LUYEN": "train_troops", "NANG CAP LINH": "upgrade_troops",
            "NANG CAP QUAN DOI": "upgrade_troops", "NGHIEN CUU": "research"}


def _plan(texts: list[str], research: bool) -> tuple[str, str] | None:
    lines = [normalize_text(t) for t in texts]
    if any(token in line for token in _BLOCK for line in lines):
        return None
    labels = set(lines)
    if research:
        if labels & _BARRACKS or "HOC VIEN" not in labels or not labels & _FIELDS:
            return None
        duration = "THOI GIAN NGHIEN CUU"
    else:
        if "HOC VIEN" in labels or len(labels & _BARRACKS) != 1 or len(labels & _UNITS) != 1:
            return None
        duration = "THOI GIAN HUAN LUYEN"
    candidates = [(key, raw) for key, raw in zip(lines, texts) if key in _BUTTONS]
    if len(candidates) != 1 or "NANG CAP" in labels:
        return None
    key, raw = candidates[0]
    if research != (key == "NGHIEN CUU"):
        return None
    if _BUTTONS[key] == "upgrade_troops":
        duration = "THOI GIAN NANG CAP"
    if not any(line == duration or line.startswith(duration + " ") for line in lines):
        return None
    if not raw.strip().replace(" ", "").isalpha():
        return None
    return _BUTTONS[key], raw


def plan_training(texts: list[str]) -> tuple[str, str] | None:
    return _plan(texts, False)


def plan_research(texts: list[str]) -> tuple[str, str] | None:
    return _plan(texts, True)

def camp_order(bot):
    """Rotate the first idle queue across cycles, independently per bot."""
    camps=("stable","range","infantry","siege")
    n=getattr(bot,"_first_camp",0)%len(camps)
    bot._first_camp=(n+1)%len(camps)
    return ("selected",)+camps[n:]+camps[:n]
