"""gamejam-opening の全 34 カット（1920x1080）とサムネイルを生成する。

- 1スライド1メッセージ・低認知負荷・立ち絵/字幕セーフゾーン厳守（x:350..1570, y<=820）
- ニコニ・コモンズ / 公式仕事猫 / YouTube実写素材のみ使用（AI生成画像ゼロ）

使い方:
    python make_assets.py
"""
import glob
import math
import os
import subprocess
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
MOVIES_ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(MOVIES_ROOT, "tools"))

from movie_common import find_font  # noqa: E402
from slide_kit import COLORS, W, H  # noqa: E402

ASSETS_DIR = os.path.join(HERE, "assets")
CUSTOM_MEMES_DIR = os.path.join(HERE, "custom_memes")
OUT_DIR = os.path.join(MOVIES_ROOT, "output", "gamejam-opening")

FONT_PATH = find_font()
_FONT_CACHE = {}

# セーフゾーン定数（左下ずんだもん・右下ひまり・下部字幕を避ける）
SX0, SX1 = 360, 1560
SCX = (SX0 + SX1) // 2  # 960


def fnt(size):
    if size not in _FONT_CACHE:
        _FONT_CACHE[size] = ImageFont.truetype(FONT_PATH, int(size))
    return _FONT_CACHE[size]


def ffmpeg_path():
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


def new_canvas(bg=COLORS["BG"]):
    im = Image.new("RGB", (W, H), bg)
    return im, ImageDraw.Draw(im)


def save_cut(im, name):
    os.makedirs(ASSETS_DIR, exist_ok=True)
    path = os.path.join(ASSETS_DIR, name)
    im.save(path)
    return path


def extract_video_frame(mp4_path, sec, out_png):
    os.makedirs(os.path.dirname(out_png), exist_ok=True)
    subprocess.run(
        [ffmpeg_path(), "-y", "-ss", str(sec), "-i", mp4_path, "-frames:v", "1", "-loglevel", "error", out_png],
        check=True,
    )
    return out_png


def apply_chroma_rgba(im_rgba):
    arr = np.array(im_rgba, dtype=np.int16)
    alpha = arr[:, :, 3]
    if np.any(alpha < 250):
        return im_rgba

    h, w, _ = arr.shape
    corners = np.array([arr[2, 2, :3], arr[2, w - 3, :3], arr[h - 3, 2, :3], arr[h - 3, w - 3, :3]])
    mc = corners.mean(axis=0)
    r, g, b = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2]

    if mc[1] > 140 and mc[1] - max(mc[0], mc[2]) > 60:
        is_bg = (g > 130) & (r < 120) & (b < 120) & ((g - np.maximum(r, b)) > 45)
        arr[is_bg, 3] = 0
        spill = (g > np.maximum(r, b) + 20) & (~is_bg)
        arr[spill, 1] = np.minimum(g[spill], np.maximum(r[spill], b[spill]) + 20)
    elif mc[2] > 140 and mc[2] - max(mc[0], mc[1]) > 60:
        is_bg = (b > 140) & (r < 110) & (g < 115) & ((b - np.maximum(r, g)) > 55)
        arr[is_bg, 3] = 0
    return Image.fromarray(arr.astype(np.uint8), mode="RGBA")


def paste_fit_rgba(dst_im, src_path, box):
    """加工せずそのまま縦横比維持で縮小配置（RGBA透過保持）。"""
    x0, y0, x1, y1 = box
    bw, bh = x1 - x0, y1 - y0
    with Image.open(src_path) as raw:
        im = raw.convert("RGBA")
    scale = min(bw / im.width, bh / im.height)
    nw, nh = max(1, int(im.width * scale)), max(1, int(im.height * scale))
    im = im.resize((nw, nh), Image.LANCZOS)
    px = x0 + (bw - nw) // 2
    py = y0 + (bh - nh) // 2
    dst_im.paste(im, (px, py), im)


def paste_chroma_auto(dst_im, src_path, box):
    x0, y0, x1, y1 = box
    bw, bh = x1 - x0, y1 - y0
    with Image.open(src_path) as raw:
        im = raw.convert("RGBA")
    scale = min(bw / im.width, bh / im.height)
    nw, nh = max(1, int(im.width * scale)), max(1, int(im.height * scale))
    im = im.resize((nw, nh), Image.LANCZOS)
    im = apply_chroma_rgba(im)
    px = x0 + (bw - nw) // 2
    py = y0 + (bh - nh) // 2
    dst_im.paste(im, (px, py), im)


def draw_text_outline(d, xy, text, size, fill=(255, 255, 255), stroke=(0, 0, 0), sw=6):
    d.text(xy, text, font=fnt(size), fill=fill, stroke_width=sw, stroke_fill=stroke)


def draw_ctext_outline(d, cx, y, text, size, fill=(255, 255, 255), stroke=(0, 0, 0), sw=6):
    font = fnt(size)
    for idx, line in enumerate(str(text).split("\n")):
        tw = d.textlength(line, font=font)
        yy = y + idx * int(size * 1.25)
        d.text((cx - tw / 2, yy), line, font=font, fill=fill, stroke_width=sw, stroke_fill=stroke)


def draw_speed_lines(d, cx, cy, color=(255, 255, 255), count=40, inner_r=240, outer_r=1250, width=4):
    for i in range(count):
        ang = (2 * math.pi * i) / count
        d.line(
            (cx + math.cos(ang) * inner_r, cy + math.sin(ang) * inner_r,
             cx + math.cos(ang) * outer_r, cy + math.sin(ang) * outer_r),
            fill=color, width=width,
        )


def draw_cbadge(d, cx, y, text, bg, fg=(255, 255, 255), size=32, pad_x=28, h=62, border=None):
    font = fnt(size)
    tw = d.textlength(text, font=font)
    w = int(tw + pad_x * 2)
    x = int(cx - w / 2)
    d.rounded_rectangle((x, y, x + w, y + h), radius=14, fill=bg, outline=border, width=3 if border else 0)
    d.text((x + pad_x, y + (h - size) // 2 - 2), text, font=font, fill=fg)
    return w


def draw_header(d, label, accent=COLORS["PURPLE"]):
    d.rectangle((0, 0, W, 84), fill=COLORS["CARD"])
    d.rectangle((0, 80, W, 86), fill=accent)
    draw_ctext_outline(d, SCX, 20, label, 38, fill=COLORS["INK"], stroke=COLORS["CARD"], sw=0)


def draw_xp_dialog(d, x, y, w, h, title, msg):
    d.rounded_rectangle((x, y, x + w, y + h), radius=10, fill=(236, 233, 216), outline=(0, 84, 227), width=4)
    d.rectangle((x + 4, y + 4, x + w - 4, y + 44), fill=(0, 84, 227))
    d.text((x + 16, y + 10), title, font=fnt(22), fill=(255, 255, 255))
    d.rounded_rectangle((x + w - 38, y + 8, x + w - 8, y + 38), radius=4, fill=(215, 65, 50))
    d.text((x + w - 30, y + 10), "X", font=fnt(20), fill=(255, 255, 255))
    d.ellipse((x + 24, y + 66, x + 74, y + 116), fill=(215, 45, 45), outline=(140, 20, 20), width=3)
    d.text((x + 39, y + 72), "X", font=fnt(30), fill=(255, 255, 255))
    d.text((x + 92, y + 76), msg, font=fnt(24), fill=(20, 20, 20))
    d.rounded_rectangle((x + w // 2 - 60, y + h - 50, x + w // 2 + 60, y + h - 12),
                        radius=6, fill=(225, 222, 208), outline=(90, 90, 90), width=2)
    draw_ctext_outline(d, x + w // 2, y + h - 43, "OK", 22, fill=(20, 20, 20), stroke=(225, 222, 208), sw=0)


# ---------------------------------------------------------------------------
# 全 34 カット（立ち絵 x:0..340, 1570..1920・字幕 y:850..1080 を絶対に侵食しない）
# ---------------------------------------------------------------------------

def make_cut01():
    im, d = new_canvas((245, 247, 252))
    d.rectangle((0, 0, W, 90), fill=(230, 0, 18))
    d.text((64, 22), "SINFONIA DIRECT  2026.12.14", font=fnt(38), fill=(255, 255, 255))
    draw_speed_lines(d, SCX, 440, color=(220, 226, 236), count=40, inner_r=220, outer_r=1200, width=5)
    d.rounded_rectangle((SX0, 210, SX1, 630), radius=34, fill=(255, 255, 255), outline=(230, 0, 18), width=8)
    draw_ctext_outline(d, SCX, 285, "1年次のみなさんに……", 52, fill=(40, 44, 52), stroke=(255, 255, 255), sw=0)
    draw_ctext_outline(d, SCX, 395, "Sinfonia Game Jam 開幕を", 64, fill=(230, 0, 18), stroke=(255, 255, 255), sw=0)
    draw_ctext_outline(d, SCX, 515, "2026 Winter Opening", 34, fill=(90, 96, 110), stroke=(255, 255, 255), sw=0)
    save_cut(im, "cut01_direct_intro.png")


def make_cut02():
    # 本編では iwata_direct.mp4 を全面再生（フォールバック兼チェック用）
    im, _ = new_canvas((235, 235, 235))
    save_cut(im, "cut02_iwata_direct.png")


def make_cut03():
    # 本編では kiritan_start.mp4 を再生（フォールバック兼チェック用）
    im, _ = new_canvas((240, 240, 240))
    save_cut(im, "cut03_kiritan_start.png")


def make_cut04():
    im, d = new_canvas((0, 0, 255))
    draw_speed_lines(d, SCX, 500, color=(70, 115, 255), count=36, inner_r=210, outer_r=1200, width=6)
    draw_ctext_outline(d, SCX, 68, "ゲームジャムです！！", 118, fill=(255, 255, 255), stroke=(220, 20, 60), sw=14)
    save_cut(im, "cut04_bb_opening.png")


def make_cut05():
    im, d = new_canvas((13, 17, 23))
    draw_header(d, "OPENING // イベント概要", COLORS["PURPLE"])
    d.rounded_rectangle((SX0, 180, SX1, 650), radius=28, fill=COLORS["CARD"], outline=COLORS["PURPLE"], width=5)
    draw_ctext_outline(d, SCX, 240, "Sinfonia Game Jam", 76, fill=COLORS["INK"], stroke=(0, 0, 0), sw=6)
    draw_ctext_outline(d, SCX, 365, "1年次プログラマー限定", 58, fill=COLORS["MB"], stroke=(0, 0, 0), sw=4)
    draw_cbadge(d, SCX, 490, "6日間のリベンジ ＆ 本気挑戦！", (48, 30, 82), fg=(255, 235, 80), size=44, h=86, border=COLORS["PURPLE"])
    save_cut(im, "cut05_welcome_6days.png")


def make_cut06():
    # 左帯 (x:350..740) に悲しみ猫GBが来るためカードは右側セーフゾーン (760..1560)
    im, d = new_canvas((13, 17, 23))
    draw_header(d, "LOOK BACK // あの時の悔しさをバネに", COLORS["MB"])
    d.rounded_rectangle((760, 150, SX1, 740), radius=24, fill=COLORS["CARD"], outline=COLORS["MB"], width=4)
    d.text((810, 200), "オータムゲームジャム", font=fnt(36), fill=COLORS["MUTE"])
    draw_text_outline(d, (810, 275), "「2日間じゃ作り切れなかった…」", 42, fill=COLORS["INK"], stroke=(0, 0, 0), sw=3)
    d.rounded_rectangle((810, 400, SX1 - 50, 660), radius=16, fill=(20, 24, 32), outline=COLORS["BORDER"], width=3)
    d.rounded_rectangle((845, 465, 945, 565), radius=14, fill=(230, 237, 243))
    draw_ctext_outline(d, 895, 480, "F", 58, fill=(13, 17, 23), stroke=(230, 237, 243), sw=0)
    d.text((975, 478), "Press [F] to Pay Respects", font=fnt(34), fill=(255, 215, 80))
    d.text((975, 535), "今度こそ1年次だけでやり切る！", font=fnt(28), fill=COLORS["OK"])
    save_cut(im, "cut06_autumn_revenge.png")


def make_cut07():
    im, d = new_canvas((13, 17, 23))
    draw_header(d, "OBJECTIVE // この6日間でやり切ること", COLORS["OK"])
    steps = [
        ("1", "企画設計", COLORS["MB"]),
        ("2", "開発実装", COLORS["PURPLE"]),
        ("3", "UX作り込み", COLORS["OK"]),
        ("4", "自己分析", (255, 190, 60)),
    ]
    cw = 270
    gap = 26
    x = SCX - (cw * 4 + gap * 3) // 2
    for num, label, col in steps:
        d.rounded_rectangle((x, 220, x + cw, 590), radius=22, fill=COLORS["CARD"], outline=col, width=4)
        draw_ctext_outline(d, x + cw // 2, 275, num, 76, fill=col, stroke=(0, 0, 0), sw=4)
        draw_ctext_outline(d, x + cw // 2, 430, label, 38, fill=COLORS["INK"], stroke=(0, 0, 0), sw=2)
        x += cw + gap
    draw_cbadge(d, SCX, 650, "1年次だけのチームで完成までやり切る 6日間", (24, 52, 40), fg=COLORS["OK"], size=34, h=72, border=COLORS["OK"])
    save_cut(im, "cut07_goal_ux.png")


def make_cut08():
    im, d = new_canvas((13, 17, 23))
    draw_header(d, "THEME POLICY // テーマの決定方法", COLORS["MB"])
    d.rounded_rectangle((SX0, 190, SX1, 630), radius=28, fill=COLORS["CARD"], outline=COLORS["OK"], width=5)
    draw_ctext_outline(d, SCX, 250, "テーマは「ジャンル型」を採用！", 56, fill=COLORS["OK"], stroke=(0, 0, 0), sw=5)
    draw_ctext_outline(d, SCX, 375, "アイデア出しの迷走を防ぎ、\n作り込み・面白さの追求に集中！", 44, fill=COLORS["INK"], stroke=(0, 0, 0), sw=3)
    save_cut(im, "cut08_genre_policy.png")


def make_cut09():
    im, d = new_canvas((8, 10, 16))
    for y in (150, 710):
        d.rectangle((SX0, y, SX1, y + 6), fill=(212, 175, 55))
    draw_ctext_outline(d, SCX, 215, "WORLD PREMIERE", 98, fill=(245, 210, 95), stroke=(60, 40, 10), sw=6)
    draw_ctext_outline(d, SCX, 380, "Sinfonia Game Jam 2026 Winter", 46, fill=COLORS["INK"], stroke=(0, 0, 0), sw=4)
    draw_ctext_outline(d, SCX, 495, "今回の指定ジャンルは……！？", 68, fill=COLORS["PURPLE"], stroke=(0, 0, 0), sw=6)
    save_cut(im, "cut09_world_premiere.png")


def make_cut10():
    # To Be Continued（本編でセピア + 音あり GB nc261342 が重なる）
    im, d = new_canvas((62, 52, 38))
    draw_speed_lines(d, SCX, 440, color=(90, 76, 56), count=36, inner_r=260, outer_r=1200, width=4)
    draw_ctext_outline(d, SCX, 240, "指定ジャンルは……", 82, fill=(240, 225, 195), stroke=(30, 22, 14), sw=9)
    save_cut(im, "cut10_tbc_meme.png")


def make_cut11():
    im, d = new_canvas((18, 22, 28))
    draw_header(d, "GENRE ANNOUNCEMENT", (200, 180, 120))
    d.rounded_rectangle((SX0, 175, SX1, 660), radius=24, fill=(28, 32, 40), outline=(200, 180, 120), width=5)
    draw_ctext_outline(d, SCX, 225, "指定ジャンル", 38, fill=COLORS["MUTE"], stroke=(0, 0, 0), sw=2)
    draw_ctext_outline(d, SCX, 320, "『超リアル確定申告\nシミュレーター』", 74, fill=(255, 230, 110), stroke=(0, 0, 0), sw=8)
    draw_ctext_outline(d, SCX, 550, "領収書仕分け × e-Tax リアルタイムアクション", 36, fill=COLORS["INK"], stroke=(0, 0, 0), sw=2)
    save_cut(im, "cut11_dummy_genre.png")


def make_cut12():
    # 本編では sakurai_lie.mp4 を全面再生
    im, _ = new_canvas((15, 15, 20))
    save_cut(im, "cut12_sakurai_lie.png")


def make_cut13():
    # スマブラ参戦背景ベース（赤斜め帯、本編で nc107717 黒毛筆＆「参戦!!」とポップバナーを重ねる）
    im, d = new_canvas((20, 12, 18))
    d.polygon([(0, 140), (W, 0), (W, 740), (0, 880)], fill=(205, 18, 36))
    d.polygon([(0, 190), (W, 50), (W, 130), (0, 270)], fill=(255, 210, 45))
    draw_speed_lines(d, SCX, 460, color=(255, 140, 140), count=36, inner_r=380, outer_r=1200, width=3)
    draw_ctext_outline(d, SCX, 75, "NEW THEME // ジャンル発表", 42, fill=(255, 255, 255), stroke=(0, 0, 0), sw=6)
    save_cut(im, "cut13_genre_reveal.png")


def make_cut14():
    im, d = new_canvas((13, 17, 23))
    draw_header(d, "THEME // スクロールシューティング", (235, 70, 70))
    d.rounded_rectangle((SX0, 165, SX1, 470), radius=24, fill=COLORS["CARD"], outline=COLORS["OK"], width=5)
    draw_ctext_outline(d, SCX, 215, "縦シュー ／ 横シュー ／ 奥シュー", 56, fill=(255, 235, 80), stroke=(0, 0, 0), sw=6)
    draw_ctext_outline(d, SCX, 325, "2D・3D すべて自由！", 62, fill=COLORS["OK"], stroke=(0, 0, 0), sw=6)
    draw_cbadge(d, SCX, 540, "「シューティングの面白さ」＋ チームのオリジナリティ！", (36, 26, 62), fg=COLORS["PURPLE"], size=36, h=80, border=COLORS["PURPLE"])
    save_cut(im, "cut14_genre_freedom.png")


def make_cut15():
    im, d = new_canvas((24, 96, 152))
    decor = [(220, 200, 90, (42, 130, 190)), (1700, 230, 110, (42, 130, 190)),
             (450, 680, 65, (64, 155, 210)), (1470, 680, 75, (64, 155, 210))]
    for x, y, r, col in decor:
        d.ellipse((x - r, y - r, x + r, y + r), outline=col, width=10)
    draw_ctext_outline(d, SCX, 240, "6 DAYS SCHEDULE", 104, fill=(255, 235, 70), stroke=(18, 42, 84), sw=11)
    draw_ctext_outline(d, SCX, 420, "6日間のスケジュールを確認！", 64, fill=(255, 255, 255), stroke=(18, 42, 84), sw=8)
    save_cut(im, "cut15_timecard_schedule.png")


def make_cut16():
    im, d = new_canvas((13, 17, 23))
    draw_header(d, "SCHEDULE 1 // 開発スタート", COLORS["OK"])
    d.rounded_rectangle((SX0, 180, SX1, 650), radius=28, fill=COLORS["CARD"], outline=COLORS["OK"], width=5)
    draw_ctext_outline(d, SCX, 235, "開発開始", 48, fill=COLORS["OK"], stroke=(0, 0, 0), sw=3)
    draw_ctext_outline(d, SCX, 345, "12/14 (月) 12:30 〜", 92, fill=COLORS["INK"], stroke=(0, 0, 0), sw=8)
    draw_cbadge(d, SCX, 515, "このあと すぐ開発スタート！", (22, 52, 38), fg=COLORS["OK"], size=36, h=74, border=COLORS["OK"])
    save_cut(im, "cut16_sched_start.png")


def make_cut17():
    im, d = new_canvas((13, 17, 23))
    draw_header(d, "SCHEDULE 2 // 企画書提出 ＆ 講評", (255, 200, 60))
    d.rounded_rectangle((SX0, 145, SX1, 330), radius=22, fill=(40, 32, 16), outline=(255, 210, 70), width=4)
    draw_ctext_outline(d, SCX, 205, "12/16 (水)  中間マイルストーン", 60, fill=(255, 225, 90), stroke=(0, 0, 0), sw=5)

    d.rounded_rectangle((SX0, 375, SCX - 20, 690), radius=22, fill=COLORS["CARD"], outline=(255, 110, 70), width=4)
    draw_ctext_outline(d, (SX0 + SCX - 20) // 2, 430, "15:30 締切", 64, fill=(255, 130, 80), stroke=(0, 0, 0), sw=4)
    draw_ctext_outline(d, (SX0 + SCX - 20) // 2, 545, "企画書 PDF 提出", 40, fill=COLORS["INK"], stroke=(0, 0, 0), sw=2)

    d.rounded_rectangle((SCX + 20, 375, SX1, 690), radius=22, fill=COLORS["CARD"], outline=COLORS["MB"], width=4)
    draw_ctext_outline(d, (SCX + 20 + SX1) // 2, 430, "20:30 〜", 64, fill=COLORS["MB"], stroke=(0, 0, 0), sw=4)
    draw_ctext_outline(d, (SCX + 20 + SX1) // 2, 545, "企画書 講評会", 40, fill=COLORS["INK"], stroke=(0, 0, 0), sw=2)
    save_cut(im, "cut17_sched_plan.png")


def make_cut18():
    im, d = new_canvas((13, 17, 23))
    d.rounded_rectangle((SX0, 175, SX1, 640), radius=24, fill=(252, 238, 10), outline=(0, 0, 0), width=6)
    draw_ctext_outline(d, SCX, 225, "IMPORTANT NOTICE", 42, fill=(30, 30, 30), stroke=(252, 238, 10), sw=0)
    draw_ctext_outline(d, SCX, 325, "「延期されたゲームは\nいずれ良くなるが……」", 62, fill=(15, 15, 15), stroke=(252, 238, 10), sw=0)
    draw_ctext_outline(d, SCX, 535, "…………とは言いますが、", 40, fill=(60, 60, 60), stroke=(252, 238, 10), sw=0)
    save_cut(im, "cut18_delay_notice.png")


def make_cut19():
    im, d = new_canvas((13, 17, 23))
    d.rounded_rectangle((SX0, 95, SX1, 250), radius=20, fill=(215, 25, 40), outline=(255, 255, 255), width=4)
    draw_ctext_outline(d, SCX, 138, "12/16 (水) 15:30 企画書提出に延期はありません！！", 44, fill=(255, 255, 255), stroke=(0, 0, 0), sw=4)

    d.rounded_rectangle((SX0, 290, SCX + 120, 730), radius=20, fill=(35, 12, 18), outline=(255, 60, 60), width=5)
    obj_img = os.path.join(CUSTOM_MEMES_DIR, "objection_img.png")
    if os.path.exists(obj_img):
        paste_chroma_auto(im, obj_img, (SX0 + 30, 315, SX0 + 300, 560))
    draw_ctext_outline(d, (SX0 + SCX + 120) // 2 + 80, 385, "遅延 ＝ 減点ペナルティ", 38, fill=(255, 235, 80), stroke=(0, 0, 0), sw=4)
    draw_ctext_outline(d, (SX0 + SCX + 120) // 2, 605, "＋ 講評順が後回し！", 42, fill=(255, 255, 255), stroke=(0, 0, 0), sw=4)

    d.rounded_rectangle((SCX + 150, 290, SX1, 730), radius=20, fill=(6, 6, 8), outline=(90, 20, 20), width=4)
    d.rectangle((SCX + 154, 430, SX1 - 4, 590), fill=(18, 8, 8))
    draw_ctext_outline(d, (SCX + 150 + SX1) // 2, 468, "YOU DIED", 68, fill=(205, 30, 30), stroke=(0, 0, 0), sw=5)
    save_cut(im, "cut19_objection_penalty.png")


def make_cut20():
    im, d = new_canvas((24, 14, 16))
    d.rounded_rectangle((SX0, 55, SX1, 470), radius=16, fill=(30, 32, 38), outline=(220, 60, 60), width=4)
    d.rectangle((SX0 + 4, 59, SX1 - 4, 112), fill=(50, 24, 28))
    d.text((SX0 + 28, 70), "Console   [!] 999+ Errors", font=fnt(28), fill=(255, 95, 95))
    errs = [
        "[Error] NullReferenceException: Object not set",
        "[Error] BuildFailedException: Player build failed (24 errors)",
        "[Error] MergeConflict: Game.unity has conflicts",
    ]
    ey = 138
    for e in errs:
        d.rounded_rectangle((SX0 + 24, ey, SX1 - 24, ey + 72), radius=8, fill=(46, 20, 24), outline=(140, 40, 40), width=2)
        d.text((SX0 + 46, ey + 20), e, font=fnt(26), fill=(255, 160, 160))
        ey += 96

    draw_ctext_outline(d, SCX, 505, "「進捗どうですか？」", 68, fill=(255, 70, 70), stroke=(0, 0, 0), sw=8)
    draw_cbadge(d, SCX, 625, "火曜日のうちにほぼ完成させよう！", (46, 100, 58), fg=(255, 235, 80), size=32, pad_x=24, h=68)
    save_cut(im, "cut20_error_fire.png")


def make_cut21():
    im, d = new_canvas((13, 17, 23))
    draw_header(d, "SCHEDULE 3 // 最終ビルド提出", (235, 110, 45))
    d.rounded_rectangle((SX0, 175, SX1, 645), radius=28, fill=COLORS["CARD"], outline=(235, 110, 45), width=5)
    draw_ctext_outline(d, SCX, 235, "最終ゲームビルド提出締切", 44, fill=(255, 170, 90), stroke=(0, 0, 0), sw=3)
    draw_ctext_outline(d, SCX, 345, "12/18 (金) 20:30 厳守", 84, fill=COLORS["INK"], stroke=(0, 0, 0), sw=8)
    draw_cbadge(d, SCX, 515, "余裕をもってビルド＆動作確認！", (62, 32, 18), fg=(255, 220, 120), size=34, h=72, border=(235, 110, 45))
    save_cut(im, "cut21_sched_build.png")


def make_cut22():
    im, d = new_canvas((13, 17, 23))
    draw_header(d, "SCHEDULE 4 // 試遊・相互評価フェーズ", (102, 192, 244))
    d.rounded_rectangle((SX0, 155, SX1, 670), radius=28, fill=(27, 40, 56), outline=(102, 192, 244), width=5)
    draw_ctext_outline(d, SCX, 205, "12/18(金) 公開後 〜 12/19(土) 18:30", 44, fill=COLORS["OK"], stroke=(0, 0, 0), sw=3)
    draw_ctext_outline(d, SCX, 305, "お互いの作品を遊んで評価！", 54, fill=COLORS["INK"], stroke=(0, 0, 0), sw=4)
    d.rounded_rectangle((SX0 + 120, 425, SX1 - 120, 610), radius=18, fill=(18, 28, 40), outline=(102, 192, 244), width=3)
    draw_ctext_outline(d, SCX, 452, "ユーザーレビュー（目指せ！）:", 28, fill=COLORS["MUTE"], stroke=(0, 0, 0), sw=0)
    draw_ctext_outline(d, SCX, 502, "圧倒的に好評", 72, fill=(102, 192, 244), stroke=(0, 0, 0), sw=5)
    save_cut(im, "cut22_sched_playtest.png")


def make_cut23():
    im, d = new_canvas((13, 17, 23))
    draw_header(d, "SCHEDULE 5 // 結果発表・表彰式", COLORS["PURPLE"])
    d.rounded_rectangle((SX0, 165, SX1, 665), radius=28, fill=COLORS["CARD"], outline=COLORS["PURPLE"], width=5)
    draw_ctext_outline(d, SCX, 220, "結果発表 ＆ 表彰式", 48, fill=COLORS["PURPLE"], stroke=(0, 0, 0), sw=4)
    draw_ctext_outline(d, SCX, 325, "12/19 (土) 19:30 〜", 88, fill=COLORS["INK"], stroke=(0, 0, 0), sw=7)
    draw_cbadge(d, SCX, 495, "会場：6号館 401教室", (36, 26, 62), fg=(255, 235, 90), size=44, h=86, border=COLORS["PURPLE"])
    save_cut(im, "cut23_sched_award.png")


def make_cut24():
    im, d = new_canvas((13, 17, 23))
    draw_header(d, "SUBMISSION // 提出先のルール", COLORS["OK"])
    d.rounded_rectangle((SX0, 170, SCX - 24, 650), radius=24, fill=(22, 48, 36), outline=COLORS["OK"], width=5)
    cx_l = (SX0 + SCX - 24) // 2
    draw_ctext_outline(d, cx_l, 225, "OK：提出先", 44, fill=COLORS["OK"], stroke=(0, 0, 0), sw=3)
    draw_ctext_outline(d, cx_l, 330, "Google Drive\n各チームフォルダ", 52, fill=(255, 255, 255), stroke=(0, 0, 0), sw=4)
    draw_ctext_outline(d, cx_l, 535, "直接アップロード！", 32, fill=COLORS["OK"], stroke=(0, 0, 0), sw=2)

    d.rounded_rectangle((SCX + 24, 170, SX1, 650), radius=24, fill=(52, 20, 26), outline=COLORS["NG"], width=5)
    cx_r = (SCX + 24 + SX1) // 2
    draw_ctext_outline(d, cx_r, 225, "NG：不可", 44, fill=COLORS["NG"], stroke=(0, 0, 0), sw=3)
    draw_ctext_outline(d, cx_r, 340, "itch.io などの\n外部サイト投稿", 48, fill=(255, 200, 200), stroke=(0, 0, 0), sw=4)
    save_cut(im, "cut24_submit_drive.png")


def make_cut25():
    im, d = new_canvas((13, 17, 23))
    draw_header(d, "SUBMISSION 1 // 企画書 PDF", COLORS["MB"])
    d.rounded_rectangle((SX0, 145, SX1, 390), radius=22, fill=COLORS["CARD"], outline=COLORS["MB"], width=4)
    draw_ctext_outline(d, SCX, 185, "テンプレート／記入例を参考に作成", 36, fill=COLORS["MUTE"], stroke=(0, 0, 0), sw=2)
    draw_ctext_outline(d, SCX, 260, "5ページ PDF（12/16 15:30 締切）", 56, fill=COLORS["INK"], stroke=(0, 0, 0), sw=5)

    draw_cbadge(d, SCX, 445, "OK :  チーム名_企画書.pdf", (22, 54, 38), fg=COLORS["OK"], size=40, h=86, border=COLORS["OK"])
    draw_cbadge(d, SCX, 565, "NG :  企画書_最終_ver2.pdf", (60, 22, 26), fg=(255, 160, 160), size=38, h=82, border=COLORS["NG"])
    save_cut(im, "cut25_submit_pdf.png")


def make_cut26():
    im, d = new_canvas((13, 17, 23))
    draw_header(d, "SUBMISSION 2 // ゲーム本体", COLORS["OK"])
    d.rounded_rectangle((SX0, 165, SX1, 560), radius=26, fill=COLORS["CARD"], outline=COLORS["OK"], width=6)
    draw_ctext_outline(d, SCX, 220, "Windows Standalone (.exe) ZIP", 66, fill=(255, 255, 255), stroke=(0, 0, 0), sw=6)
    draw_ctext_outline(d, SCX, 360, "そのまま起動して遊べる状態で圧縮！", 40, fill=COLORS["OK"], stroke=(0, 0, 0), sw=3)
    draw_cbadge(d, SCX, 610, "締切: 12/18(金) 20:30 厳守", (220, 95, 35), fg=(255, 255, 255), size=38, h=78)
    save_cut(im, "cut26_submit_exe.png")


def make_cut27():
    # 農林水産省×くまみね 本物の仕事猫ステッカー（加工せずそのまま左寄りセーフゾーンに配置）
    im, d = new_canvas((234, 238, 244))
    draw_header(d, "WARNING // 提出形式チェック", (220, 45, 45))
    paste_fit_rgba(im, os.path.join(CUSTOM_MEMES_DIR, "shigoto_neko.png"), (355, 145, 795, 585))
    draw_ctext_outline(d, 575, 620, "仕事猫「ヨシ！」", 38, fill=(30, 30, 30), stroke=(255, 255, 255), sw=4)

    d.rounded_rectangle((820, 145, SX1, 300), radius=20, fill=(255, 255, 255), outline=(40, 40, 40), width=4)
    draw_ctext_outline(d, 1190, 195, "「WebGL で提出完了！ヨシ！」", 40, fill=(20, 20, 20), stroke=(255, 255, 255), sw=0)

    draw_xp_dialog(d, 820, 340, 740, 225, "提出チェック.exe", "ダメです！WebGL など他形式は審査対象外です！")
    draw_cbadge(d, 1190, 610, "必ず Windows (.exe) ZIP で提出！", (190, 30, 30), fg=(255, 255, 255), size=34, h=72)
    save_cut(im, "cut27_shigoto_neko_webgl.png")


def make_cut28():
    im, d = new_canvas((13, 17, 23))
    draw_header(d, "ATTENTION // ビルド提出が遅れると…", (240, 160, 40))
    d.rounded_rectangle((SX0, 185, SX1, 635), radius=24, fill=(36, 20, 24), outline=(235, 75, 75), width=5)
    draw_ctext_outline(d, SCX, 240, "1. 試遊フォルダへの公開が遅れる", 48, fill=(255, 215, 80), stroke=(0, 0, 0), sw=4)
    draw_ctext_outline(d, SCX, 345, "↓", 54, fill=(255, 120, 120), stroke=(0, 0, 0), sw=2)
    draw_ctext_outline(d, SCX, 445, "2. 他の参加者から評価される機会が減る", 48, fill=(255, 255, 255), stroke=(0, 0, 0), sw=4)
    save_cut(im, "cut28_late_warning.png")


def make_cut29():
    im, d = new_canvas((16, 12, 28))
    d.rounded_rectangle((SX0, 190, SX1, 610), radius=26, fill=(32, 26, 56), outline=(255, 80, 180), width=6)
    draw_ctext_outline(d, SCX, 265, "【限定公開】優勝できる極秘チートシート！", 48, fill=(255, 235, 80), stroke=(0, 0, 0), sw=6)
    draw_cbadge(d, SCX, 430, ">>>  ここをクリックして今すぐ見る  <<<", (230, 30, 90), fg=(255, 255, 255), size=36, h=86)
    save_cut(im, "cut29_rickroll_bait.png")


def make_cut30():
    im, d = new_canvas((13, 17, 23))
    draw_header(d, "RULES 1 // 開発環境・フレームワーク", COLORS["MB"])
    d.rounded_rectangle((SX0, 155, SX1, 390), radius=22, fill=COLORS["CARD"], outline=COLORS["MB"], width=4)
    d.text((SX0 + 44, 190), "Unity 指定バージョン", font=fnt(34), fill=COLORS["MB"])
    d.text((SX0 + 44, 260), "Unity 6.3 (6000.3.28f1) / URP / Input System", font=fnt(40), fill=COLORS["INK"])

    d.rounded_rectangle((SX0, 430, SX1, 665), radius=22, fill=COLORS["CARD"], outline=COLORS["PURPLE"], width=4)
    d.text((SX0 + 44, 465), "Symphony Framework", font=fnt(34), fill=COLORS["PURPLE"])
    d.text((SX0 + 44, 535), "導入・初期設定済み（解説動画あり！）", font=fnt(40), fill=COLORS["INK"])
    save_cut(im, "cut30_rules_env.png")


def make_cut31():
    im, d = new_canvas((13, 17, 23))
    draw_header(d, "RULES 2 // アセット・AI規約 ＆ 評価基準", COLORS["OK"])
    d.rounded_rectangle((SX0, 155, SX1, 390), radius=22, fill=COLORS["CARD"], outline=COLORS["PU"], width=4)
    d.text((SX0 + 44, 190), "アセット ＆ AI 利用ルール", font=fnt(34), fill=COLORS["PU"])
    d.text((SX0 + 44, 260), "常設無料アセットのみ / AIはコード・資料作成のみ許可", font=fnt(36), fill=COLORS["INK"])

    d.rounded_rectangle((SX0, 430, SX1, 665), radius=22, fill=COLORS["CARD"], outline=COLORS["OK"], width=4)
    d.text((SX0 + 44, 465), "評価基準（合計 125点満点）", font=fnt(34), fill=COLORS["OK"])
    d.text((SX0 + 44, 535), "企画書（5軸）× ゲーム（5軸）で総合審査！", font=fnt(40), fill=COLORS["INK"])
    save_cut(im, "cut31_rules_ai_score.png")


def make_cut32():
    im, d = new_canvas((13, 17, 23))
    draw_header(d, "SUPPORT // ルール詳細 ＆ 相談窓口", COLORS["MB"])
    d.rounded_rectangle((SX0, 185, SX1, 630), radius=28, fill=COLORS["CARD"], outline=COLORS["MB"], width=5)
    draw_ctext_outline(d, SCX, 250, "詳細は Discord 配布資料を確認！", 54, fill=COLORS["INK"], stroke=(0, 0, 0), sw=4)
    draw_cbadge(d, SCX, 415, "困ったら専用 Discord でいつでも運営に相談してください！", (28, 52, 86), fg=(255, 235, 90), size=34, h=86, border=COLORS["MB"])
    save_cut(im, "cut32_rules_discord.png")


def make_cut33():
    im, d = new_canvas((0, 0, 0))
    draw_ctext_outline(d, SCX, 75, "A SINFONIA STUDIO GAME", 32, fill=COLORS["MUTE"], stroke=(0, 0, 0), sw=0)
    d.rectangle((SX0, 165, SX1, 520), fill=(0, 0, 0), outline=(255, 255, 255), width=9)
    hx, hy = SX0 + 90, 275
    d.polygon([(hx, hy + 42), (hx - 36, hy + 4), (hx - 36, hy - 16), (hx - 18, hy - 30),
               (hx, hy - 12), (hx + 18, hy - 30), (hx + 36, hy - 16), (hx + 36, hy + 4)],
              fill=(255, 0, 0))
    d.text((SX0 + 165, 240), "* 1年次プログラマーたちは", font=fnt(50), fill=(255, 255, 255))
    d.text((SX0 + 165, 335), "  ケツイが　みなぎった！", font=fnt(50), fill=(255, 235, 60))
    draw_ctext_outline(d, SCX, 615, "Sinfonia Game Jam 開発スタート！！", 62, fill=COLORS["PURPLE"], stroke=(255, 255, 255), sw=6)
    save_cut(im, "cut33_undertale_start.png")


def make_cut34():
    # TV提供スポンサー風クレジット画面（立ち絵非表示で画面全体を豪華に表示）
    im, d = new_canvas((10, 12, 22))
    # 背景装飾ライン（シネマ上下ゴールド線）
    d.rectangle((180, 130, W - 180, 136), fill=(215, 175, 70))
    d.rectangle((180, H - 150, W - 180, H - 144), fill=(215, 175, 70))
    draw_speed_lines(d, W // 2, H // 2, color=(28, 36, 62), count=32, inner_r=360, outer_r=1200, width=3)

    draw_ctext_outline(d, W // 2, 185, "この番組は、ご覧のスポンサーの提供でお送りしました", 38, fill=(220, 226, 238), stroke=(0, 0, 0), sw=3)

    d.rounded_rectangle((280, 310, W - 280, 580), radius=28, fill=(18, 24, 42), outline=(215, 175, 70), width=5)
    draw_ctext_outline(d, W // 2, 355, "制　作", 40, fill=(215, 175, 70), stroke=(0, 0, 0), sw=2)
    draw_ctext_outline(d, W // 2, 435, "Sinfonia Studio", 96, fill=(255, 255, 255), stroke=(0, 0, 0), sw=6)

    draw_ctext_outline(d, W // 2, 650, "Sinfonia Game Jam 2026 Winter 運営委員会", 36, fill=COLORS["INK"], stroke=(0, 0, 0), sw=2)
    draw_ctext_outline(d, W // 2, 725, "音楽：魔王魂「シャイニングスター」  /  しゃろう（BGM）", 32, fill=(190, 210, 245), stroke=(0, 0, 0), sw=2)
    draw_ctext_outline(d, W // 2, 785, "音声：VOICEVOX（冥鳴ひまり・ずんだもん） / 東北きりたん", 30, fill=COLORS["MUTE"], stroke=(0, 0, 0), sw=2)
    draw_ctext_outline(d, W // 2, 855, "それでは、6日間のゲームジャムを楽しんでください！", 34, fill=(255, 235, 90), stroke=(0, 0, 0), sw=3)
    save_cut(im, "cut34_sponsor_credits.png")


def make_thumbnail():
    im, d = new_canvas((0, 0, 255))
    draw_speed_lines(d, 1340, 560, color=(80, 120, 255), count=40, inner_r=200, outer_r=1300, width=7)

    happy_vid = os.path.join(CUSTOM_MEMES_DIR, "happy_cat.mp4")
    frame_png = os.path.join(OUT_DIR, "_tmp_happy_thumb.png")
    extract_video_frame(happy_vid, 1.0, frame_png)
    paste_chroma_auto(im, frame_png, (640, 110, 2060, 1060))
    if os.path.exists(frame_png):
        os.remove(frame_png)

    w_t = int(d.textlength("Sinfonia Game Jam 2026 開会式.exe", font=fnt(38)) + 60)
    d.rounded_rectangle((70, 70, 70 + w_t, 144), radius=12, fill=(20, 20, 30), outline=(255, 235, 50), width=3)
    d.text((100, 86), "Sinfonia Game Jam 2026 開会式.exe", font=fnt(38), fill=(255, 255, 255))
    draw_text_outline(d, (70, 230), "ついに", 136, fill=(255, 255, 255), stroke=(0, 0, 0), sw=15)
    draw_text_outline(d, (70, 385), "始まりました。", 136, fill=(255, 235, 50), stroke=(0, 0, 0), sw=15)
    draw_text_outline(d, (70, 555), "ゲームジャム", 140, fill=(255, 255, 255), stroke=(220, 20, 60), sw=17)
    draw_text_outline(d, (70, 720), "です！！", 140, fill=(255, 255, 255), stroke=(220, 20, 60), sw=17)
    w_b = int(d.textlength("テーマ発表・スケジュール・提出ルール", font=fnt(38)) + 60)
    d.rounded_rectangle((70, 920, 70 + w_b, 994), radius=12, fill=(230, 0, 18), outline=(255, 255, 255), width=3)
    d.text((100, 936), "テーマ発表・スケジュール・提出ルール", font=fnt(38), fill=(255, 255, 255))

    os.makedirs(OUT_DIR, exist_ok=True)
    thumb_path = os.path.join(OUT_DIR, "thumbnail.png")
    im.save(thumb_path)
    print(f"Saved thumbnail: {thumb_path}")


def main():
    os.makedirs(ASSETS_DIR, exist_ok=True)
    for old in glob.glob(os.path.join(ASSETS_DIR, "cut*.png")):
        os.remove(old)

    makers = [
        make_cut01, make_cut02, make_cut03, make_cut04, make_cut05, make_cut06,
        make_cut07, make_cut08, make_cut09, make_cut10, make_cut11, make_cut12,
        make_cut13, make_cut14, make_cut15, make_cut16, make_cut17, make_cut18,
        make_cut19, make_cut20, make_cut21, make_cut22, make_cut23, make_cut24,
        make_cut25, make_cut26, make_cut27, make_cut28, make_cut29, make_cut30,
        make_cut31, make_cut32, make_cut33, make_cut34,
    ]
    for fn in makers:
        fn()
    make_thumbnail()
    print(f"OK: {len(makers)} cuts generated in {ASSETS_DIR}")


if __name__ == "__main__":
    main()
