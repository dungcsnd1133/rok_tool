"""Build UI templates for the Rise of Kingdoms bot from reference screenshots.

Usage:
    python tools/build_templates.py

Each crop is expressed in the 1280x720 landscape coordinate space of the
MuMu emulator.  Re-run this after UI fonts/scale change by updating the
crop rectangles below using the calibration helper (tools/calibrate.py).
"""
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
SHOTS = ROOT / "shots"
TPL = ROOT / "templates"
TPL.mkdir(parents=True, exist_ok=True)

# name -> (source screenshot, (left, top, right, bottom), description)
CROPS = {
    # ---------- state anchors ----------
    "state_victory": ("now.png", (150, 10, 742, 142), "CHIEN THANG banner"),
    "state_campaign": ("s07_after_afk_claim.png", (432, 15, 848, 60), "CON DUONG BAO THU title"),
    "state_formation": ("s02_after_close.png", (424, 598, 620, 682), "TRIEN KHAI NHANH button"),
    "state_warning": ("s04_backkey.png", (520, 108, 760, 152), "CANH BAO title"),
    "state_afk": ("s06_after_claim.png", (500, 60, 780, 105), "PHAN THUONG AFK title"),
    "state_mail": ("s11_mail.png", (28, 640, 255, 695), "Doc va nhan tat"),
    "state_notice": ("s17_quests.png", (505, 20, 775, 68), "BANG THONG BAO title"),
    "state_profile": ("s15_back_city.png", (520, 54, 760, 92), "HO SO THONG DOC title"),
    "state_offer": ("s01_after_continue.png", (170, 58, 450, 104), "Thuong Nap Lan Dau title"),
    "state_mail_tabs": ("s11_mail.png", (25, 18, 330, 60), "mail folder tabs"),
    "state_exit_confirm": ("s24_back_from_commander.png", (520, 300, 760, 360), "Thoat tro choi? dialog text"),
    "state_advisor": ("s26_advisor.png", (245, 455, 445, 515), "Co Van dialog label"),
    "btn_dialog_next": ("s26_advisor.png", (1095, 630, 1180, 705), "Co Van next arrow button (use only in advisor state)"),
    "state_defeat": ("s28_after_bot_run1.png", (148, 12, 742, 138), "THAT BAI banner"),
    "btn_retry": ("s28_after_bot_run1.png", (462, 596, 670, 677), "THU LAI button on defeat screen"),
    "btn_defeat_home": ("s28_after_bot_run1.png", (205, 596, 416, 677), "TRANG CHINH button on defeat screen"),

    # ---------- battle / victory ----------
    "btn_tieptuc": ("now.png", (468, 570, 668, 640), "TIEP TUC"),
    "btn_trangchinh": ("now.png", (208, 570, 412, 640), "TRANG CHINH"),
    "btn_campaign_claim": ("s05_after_confirm_exit.png", (1116, 395, 1265, 470), "green NHAN on campaign screen"),
    "btn_campaign_start": ("s07_after_afk_claim.png", (544, 595, 736, 665), "BAT DAU on campaign screen"),
    "btn_formation_start": ("s02_after_close.png", (658, 600, 826, 672), "BAT DAU on formation screen"),
    "btn_quick_deploy": ("s02_after_close.png", (424, 598, 620, 682), "TRIEN KHAI NHANH"),

    # ---------- popups ----------
    "btn_afk_claim": ("s06_after_claim.png", (516, 548, 766, 622), "green NHAN in AFK popup"),
    "btn_xacnhan": ("s12_mail_after_claim.png", (520, 498, 768, 566), "blue XAC NHAN"),
    "btn_co": ("s04_backkey.png", (350, 478, 606, 548), "red CO in warning dialog"),
    "btn_khong": ("s04_backkey.png", (688, 480, 946, 548), "blue KHONG in warning dialog"),
    "btn_huy": ("s24_back_from_commander.png", (670, 436, 873, 513), "blue HUY in exit-game dialog"),
    "close_popup_light": ("s06_after_claim.png", (1068, 60, 1114, 104), "X on light popup header"),
    "close_notice": ("s17_quests.png", (1098, 14, 1152, 62), "X on notice board"),
    "close_offer": ("s01_after_continue.png", (1128, 24, 1184, 76), "X on offer popup"),
    "close_profile": ("s15_back_city.png", (1128, 42, 1190, 100), "X on governor profile"),

    # ---------- city / bottom menu (menu opened) ----------
    "menu_open_btn": ("s20_city_now.png", (1198, 630, 1278, 714), "blue circular menu button"),
    "menu_baothu": ("s20_city_now.png", (772, 634, 874, 712), "Bao Thu menu item"),
    "menu_daocu": ("s20_city_now.png", (882, 634, 978, 712), "Dao Cu menu item"),
    "menu_chihuy": ("s20_city_now.png", (978, 634, 1072, 712), "Chi Huy menu item"),
    "menu_thu": ("s20_city_now.png", (1082, 634, 1174, 712), "Thu menu item"),
    "city_hammer": ("s20_city_now.png", (36, 503, 98, 565), "builder hammer bottom-left (tight)"),
    "close_mail": ("s11_mail.png", (1202, 14, 1262, 72), "X on mail screen"),

    # ---------- resource bubbles ----------
    "bubble_a": ("s20_city_now.png", (622, 332, 674, 390), "resource bubble (corn)"),
    "bubble_b": ("s20_city_now.png", (859, 360, 911, 417), "resource bubble (wood/chest?)"),
    "bubble_c": ("s20_city_now.png", (757, 397, 820, 455), "resource bubble (chest)"),
    "bubble_d": ("s20_city_now.png", (523, 403, 575, 460), "resource bubble (stone)"),
    "bubble_build": ("s20_city_now.png", (810, 136, 946, 190), "Xay dung bubble"),
    "place_cancel": ("s21_after_bubble_click.png", (600, 145, 690, 240), "large red X in placement mode"),

    # ---------- quest rewards ----------
    "quest_gift": ("s22_after_cancel_place.png", (160, 195, 210, 247), "gift box on quest panel"),
}


def main() -> None:
    tiles = []
    for name, (shot, box, desc) in CROPS.items():
        src = SHOTS / shot
        if not src.exists():
            print("missing source:", src)
            continue
        im = Image.open(src).convert("RGB")
        crop = im.crop(box)
        crop.save(TPL / f"{name}.png")
        # contact sheet tile
        scale = max(1, min(3, 280 // max(crop.width, 1)))
        tile = crop.resize((crop.width * scale, crop.height * scale), Image.NEAREST)
        canvas = Image.new("RGB", (300, tile.height + 28), (20, 20, 20))
        canvas.paste(tile, (4, 24))
        ImageDraw.Draw(canvas).text((4, 4), f"{name} {crop.width}x{crop.height}", fill=(255, 255, 0))
        tiles.append(canvas)

    # assemble a simple contact sheet (4 per row)
    cols = 4
    rows = (len(tiles) + cols - 1) // cols
    cw = 300
    ch = max(t.height for t in tiles) if tiles else 100
    sheet = Image.new("RGB", (cols * cw, rows * ch), (0, 0, 0))
    for i, t in enumerate(tiles):
        sheet.paste(t, ((i % cols) * cw, (i // cols) * ch))
    out = ROOT / "shots" / "_template_sheet.png"
    sheet.save(out)
    print("wrote", len(tiles), "templates; contact sheet:", out)


if __name__ == "__main__":
    main()
