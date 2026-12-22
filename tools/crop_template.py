"""Crop a region of a screenshot into templates/<name>.png and print its size.

Usage:
    python tools/crop_template.py SHOT NAME LEFT TOP RIGHT BOTTOM

Example:
    python tools/crop_template.py shots/s20_city_now.png menu_thu 1082 634 1174 712
"""
from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent


def main(argv: list[str]) -> int:
    if len(argv) != 7:
        print(__doc__)
        return 1
    shot, name = argv[1], argv[2]
    try:
        left, top, right, bottom = map(int, argv[3:7])
    except ValueError:
        print("toa do phai la so nguyen: LEFT TOP RIGHT BOTTOM")
        return 1
    src = Path(shot)
    if not src.is_absolute():
        src = ROOT / shot
    img = Image.open(src).convert("RGB")
    if not (0 <= left < right <= img.width and 0 <= top < bottom <= img.height):
        print(f"vung cat khong hop le cho anh {img.size}: {(left, top, right, bottom)}")
        return 1
    out = ROOT / "templates" / f"{name}.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    img.crop((left, top, right, bottom)).save(out)
    print(f"da luu {out}  ({right-left}x{bottom-top})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
