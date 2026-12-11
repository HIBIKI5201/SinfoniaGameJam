"""gamejam-opening v4 ビルダー（細分化34カット・右向きずんだもん・実写/ミーム動画・2-pass loudnorm）。

使い方:
    python build_opening_exe.py
"""
import json
import math
import os
import re
import shutil
import subprocess
import sys
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
MOVIES_ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
TOOLS_DIR = os.path.join(MOVIES_ROOT, "tools")
sys.path.insert(0, TOOLS_DIR)
sys.path.insert(0, HERE)

import make_audio  # noqa: E402
from movie_common import SPEAKERS, find_font, output_dir, parse_script, project_dir  # noqa: E402

PROJECT = "gamejam-opening"
W, H, FPS = 1920, 1080, 30
SR = 24000
TACHIE_DIR = os.path.join(MOVIES_ROOT, "assets", "himari", "png")
CUSTOM_MEMES_DIR = os.path.join(HERE, "custom_memes")
CUSTOM_SFX_DIR = os.path.join(HERE, "custom_sfx")
BUST_BOX = (240, 200, 940, 1040)
HIMARI_H = 420
ZUNDA_H = 340

LEAD = 0.25
GAP = 0.04
TAIL = 0.40
VOICE_SPEED = 1.28

STRONG_SFX = {"homerun", "objection", "vine_boom", "metal_pipe", "bonk", "you_died", "airhorn", "record_scratch", "alert"}


def ffmpeg_path():
    path = shutil.which("ffmpeg")
    if path:
        return path
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


def normalize_active_rms(pcm, target_rms, min_gain=0.45, max_gain=2.5, peak_limit=0.88):
    if len(pcm) == 0:
        return pcm
    active = pcm[np.abs(pcm) > 0.012]
    rms = float(np.sqrt(np.mean(active ** 2))) if len(active) > 100 else float(np.sqrt(np.mean(pcm ** 2)))
    if rms < 1e-5:
        return pcm
    gain = max(min_gain, min(max_gain, target_rms / rms))
    out = pcm * gain
    peak = float(np.max(np.abs(out)))
    if peak > peak_limit:
        out = out * (peak_limit / peak)
    return out


def load_wav_float(path):
    with wave.open(path, "rb") as w:
        rate = w.getframerate()
        raw = w.readframes(w.getnframes())
    if rate != SR:
        raise ValueError(f"Expected {SR}Hz, got {rate}Hz: {path}")
    return np.frombuffer(raw, dtype=np.int16).astype(np.float64) / 32768.0


def load_jetcut_voice(wav_path, speed=VOICE_SPEED):
    """VOICEVOX 音声から前後・内部の長無音をジェットカットし、speed 倍速＋RMS正規化する。"""
    ff = ffmpeg_path()
    af = (
        f"silenceremove=start_periods=1:start_threshold=-40dB"
        f":stop_periods=-1:stop_duration=0.06:stop_threshold=-40dB,atempo={speed}"
    )
    cmd = [ff, "-y", "-loglevel", "error", "-i", wav_path, "-af", af, "-ar", str(SR), "-ac", "1", "-f", "s16le", "-"]
    raw = subprocess.run(cmd, check=True, stdout=subprocess.PIPE).stdout
    pcm = np.frombuffer(raw, dtype=np.int16).astype(np.float64) / 32768.0
    if len(pcm) < int(0.15 * SR):
        cmd2 = [ff, "-y", "-loglevel", "error", "-i", wav_path, "-af", f"atempo={speed}",
                "-ar", str(SR), "-ac", "1", "-f", "s16le", "-"]
        raw2 = subprocess.run(cmd2, check=True, stdout=subprocess.PIPE).stdout
        pcm = np.frombuffer(raw2, dtype=np.int16).astype(np.float64) / 32768.0
    return normalize_active_rms(pcm, target_rms=0.17, min_gain=0.55, max_gain=2.4)


def load_audio_segment(wav_path, start_sec=0.0, speed=1.0):
    ff = ffmpeg_path()
    flt = [f"atempo={speed}"] if abs(speed - 1.0) > 1e-3 else ["anull"]
    cmd = [ff, "-y", "-loglevel", "error", "-ss", f"{start_sec:.3f}", "-i", wav_path,
           "-af", ",".join(flt), "-ar", str(SR), "-ac", "1", "-f", "s16le", "-"]
    raw = subprocess.run(cmd, check=True, stdout=subprocess.PIPE).stdout
    return np.frombuffer(raw, dtype=np.int16).astype(np.float64) / 32768.0


def apply_chroma_array(arr, tw, th, mode="auto"):
    if mode == "speedlines_white":
        lum = arr.mean(axis=-1)
        alpha = np.clip((245.0 - lum) * 1.4, 0, 210).astype(np.uint8)
        white = np.full((len(arr), th, tw, 3), 255, dtype=np.uint8)
        rgba = np.concatenate([white, alpha[:, :, :, None]], axis=-1)
        return [Image.fromarray(rgba[i], mode="RGBA") for i in range(len(arr))]

    c0 = arr[0]
    corners = np.array([c0[2, 2], c0[2, tw - 3], c0[th - 3, 2], c0[th - 3, tw - 3]], dtype=np.float32)
    mc = corners.mean(axis=0)
    r = arr[:, :, :, 0].astype(np.int16)
    g = arr[:, :, :, 1].astype(np.int16)
    b = arr[:, :, :, 2].astype(np.int16)
    alpha = np.full((len(arr), th, tw), 255, dtype=np.uint8)

    if mode == "green" or (mode == "auto" and mc[1] > 140 and mc[1] - max(mc[0], mc[2]) > 50):
        is_bg = (g > 130) & (r < 120) & (b < 120) & ((g - np.maximum(r, b)) > 45)
        alpha[is_bg] = 0
        spill = (g > np.maximum(r, b) + 20) & (~is_bg)
        g = np.where(spill, np.minimum(g, np.maximum(r, b) + 20), g)
    elif mode == "blue" or (mode == "auto" and mc[2] > 140 and mc[2] - max(mc[0], mc[1]) > 50):
        is_bg = (b > 130) & (r < 115) & (g < 120) & ((b - np.maximum(r, g)) > 48)
        alpha[is_bg] = 0
        spill = (b > np.maximum(r, g) + 20) & (~is_bg)
        b = np.where(spill, np.minimum(b, np.maximum(r, g) + 20), b)

    rgba = np.stack([r.astype(np.uint8), g.astype(np.uint8), b.astype(np.uint8), alpha], axis=-1)
    return [Image.fromarray(rgba[i], mode="RGBA") for i in range(len(arr))]


def load_chroma_video_frames(mp4_path, start_sec, dur_sec, size_wh, mode="auto"):
    """BB / GB / 白黒集中線 動画を ffmpeg で 30fps 抽出し RGBA Image リストを返す。"""
    if not os.path.exists(mp4_path):
        return []
    tw, th = size_wh
    cmd = [
        ffmpeg_path(), "-y", "-loglevel", "error",
        "-ss", f"{start_sec:.3f}", "-t", f"{dur_sec:.3f}",
        "-i", mp4_path,
        "-vf", f"fps={FPS},scale={tw}:{th}:force_original_aspect_ratio=decrease,pad={tw}:{th}:(ow-iw)/2:(oh-ih)/2",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-",
    ]
    raw = subprocess.run(cmd, check=True, stdout=subprocess.PIPE).stdout
    frame_bytes = tw * th * 3
    n_frames = len(raw) // frame_bytes
    if n_frames == 0:
        return []
    arr = np.frombuffer(raw[:n_frames * frame_bytes], dtype=np.uint8).reshape((n_frames, th, tw, 3))
    return apply_chroma_array(arr, tw, th, mode=mode)


def load_video_clip_frames_and_audio(mp4_path, start_sec, dur_sec, size_wh=(W, H), chroma=None):
    """実写・ミーム動画クリップから 30fps 映像フレームと RMS 正規化済み音声 PCM を読み込む。"""
    if not os.path.exists(mp4_path):
        return [], np.zeros(0, dtype=np.float64)
    tw, th = size_wh
    ff = ffmpeg_path()
    vcmd = [
        ff, "-y", "-loglevel", "error",
        "-ss", f"{start_sec:.3f}", "-t", f"{dur_sec:.3f}",
        "-i", mp4_path,
        "-vf", f"fps={FPS},scale={tw}:{th}:force_original_aspect_ratio=decrease,pad={tw}:{th}:(ow-iw)/2:(oh-ih)/2:black",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-",
    ]
    vraw = subprocess.run(vcmd, check=True, stdout=subprocess.PIPE).stdout
    fb = tw * th * 3
    nf = len(vraw) // fb
    arr = np.frombuffer(vraw[:nf * fb], dtype=np.uint8).reshape((nf, th, tw, 3)) if nf else np.zeros((0, th, tw, 3), dtype=np.uint8)
    if chroma:
        frames = apply_chroma_array(arr, tw, th, mode=chroma)
    else:
        frames = [Image.fromarray(arr[i], mode="RGB") for i in range(nf)]

    acmd = [
        ff, "-y", "-loglevel", "error",
        "-ss", f"{start_sec:.3f}", "-t", f"{dur_sec:.3f}",
        "-i", mp4_path, "-vn", "-ar", str(SR), "-ac", "1", "-f", "s16le", "-",
    ]
    araw = subprocess.run(acmd, check=True, stdout=subprocess.PIPE).stdout
    apcm = np.frombuffer(araw, dtype=np.int16).astype(np.float64) / 32768.0
    apcm = normalize_active_rms(apcm, target_rms=0.18, min_gain=0.6, max_gain=3.6)
    return frames, apcm


def load_tachie(expr, mouth):
    path = os.path.join(TACHIE_DIR, f"{expr}_{mouth}.png")
    if not os.path.exists(path):
        return None
    im = Image.open(path).convert("RGBA").crop(BUST_BOX)
    return im.resize((int(im.width * HIMARI_H / im.height), HIMARI_H), Image.LANCZOS)


def load_zundamon_tachie():
    path = os.path.join(CUSTOM_MEMES_DIR, "zundamon_tachie.png")
    if not os.path.exists(path):
        return None
    with Image.open(path) as raw:
        im = raw.convert("RGBA")
        bbox = im.getbbox()
        if bbox:
            im = im.crop(bbox)
        # 左下の立ち位置から中央（右）を向くよう左右反転
        im = im.transpose(Image.FLIP_LEFT_RIGHT)
        tw = max(1, int(im.width * ZUNDA_H / im.height))
        return im.resize((tw, ZUNDA_H), Image.NEAREST)


def wrap_text(draw, text, font, max_w):
    rows, cur = [], ""
    for ch in text:
        if cur and draw.textlength(cur + ch, font=font) > max_w:
            rows.append(cur)
            cur = ""
        cur += ch
    if cur:
        rows.append(cur)
    return rows


def render_subtitle_box(font_path, name, text):
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    font = ImageFont.truetype(font_path, 48)
    rows = wrap_text(d, text, font, W - 460)
    box_h = 32 + 62 * len(rows)
    top = H - 20 - box_h
    d.rounded_rectangle((220, top, W - 220, H - 20), radius=20, fill=(10, 12, 18, 224))

    col = SPEAKERS[name]["color"]
    tag = ImageFont.truetype(font_path, 32)
    tag_w = int(d.textlength(name, font=tag))
    d.rounded_rectangle((244, top - 26, 280 + tag_w, top + 20), radius=10, fill=col + (255,))
    d.text((262, top - 21), name, font=tag, fill=(255, 255, 255))

    for i, row in enumerate(rows):
        rw = d.textlength(row, font=font)
        x = (W - rw) / 2
        y = top + 20 + i * 62
        d.text((x, y), row, font=font, fill=col, stroke_width=8, stroke_fill=(0, 0, 0))
        d.text((x, y), row, font=font, fill=(255, 255, 255), stroke_width=4, stroke_fill=col)
    return layer


def render_pop_banner(font_path, text, fill_col, stroke_col=(0, 0, 0), size=120):
    fnt = ImageFont.truetype(font_path, size)
    dummy = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    tw = int(dummy.textlength(text, font=fnt)) + 80
    th = int(size * 1.45)
    im = Image.new("RGBA", (max(100, tw), th), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.text((40, 12), text, font=fnt, fill=fill_col, stroke_width=14, stroke_fill=stroke_col)
    return im


def make_xp_popup_layer(font_path):
    font_title = ImageFont.truetype(font_path, 22)
    font_body = ImageFont.truetype(font_path, 24)
    boxes = [
        (370, 130, "警告.exe", "WebGL ビルドは審査対象外です！"),
        (460, 290, "提出規定エラー.exe", "Windows Standalone (.exe) ZIP が必須です！"),
        (550, 450, "仕事猫.exe", "ヨシ！じゃありません！！"),
    ]
    layers = []
    for x, y, title, msg in boxes:
        w, h = 680, 175
        im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((0, 0, w - 1, h - 1), radius=10, fill=(236, 233, 216, 250), outline=(0, 84, 227, 255), width=4)
        d.rectangle((4, 4, w - 5, 42), fill=(0, 84, 227, 255))
        d.text((14, 10), title, font=font_title, fill=(255, 255, 255))
        d.rounded_rectangle((w - 36, 8, w - 8, 36), radius=4, fill=(215, 65, 50, 255))
        d.text((w - 28, 9), "X", font=font_title, fill=(255, 255, 255))
        d.ellipse((22, 64, 72, 114), fill=(215, 45, 45, 255), outline=(140, 20, 20, 255), width=3)
        d.text((38, 70), "X", font=ImageFont.truetype(font_path, 30), fill=(255, 255, 255))
        d.text((90, 72), msg, font=font_body, fill=(20, 20, 20))
        d.rounded_rectangle((w // 2 - 55, h - 46, w // 2 + 55, h - 12), radius=6,
                            fill=(220, 216, 202, 255), outline=(90, 90, 90, 255), width=2)
        d.text((w // 2 - 14, h - 41), "OK", font=font_title, fill=(20, 20, 20))
        layers.append((x, y, im))
    return layers


def build_confetti_particles(seed=2026, count=80):
    rng = np.random.default_rng(seed)
    colors = [(255, 235, 60), (171, 125, 248), (68, 147, 248), (63, 185, 80), (248, 81, 73), (255, 255, 255)]
    parts = []
    for _ in range(count):
        parts.append((
            float(rng.uniform(40, W - 40)),
            float(rng.uniform(-400, 120)),
            float(rng.uniform(-110, 110)),
            float(rng.uniform(320, 620)),
            int(rng.integers(10, 22)),
            colors[int(rng.integers(0, len(colors)))],
            float(rng.uniform(0, 6.28)),
        ))
    return parts


def apply_confetti(img, particles, local_t):
    d = ImageDraw.Draw(img)
    for x0, y0, vx, vy, sz, col, ph in particles:
        x = (x0 + vx * local_t + 34.0 * math.sin(local_t * 5.0 + ph)) % W
        y = y0 + vy * local_t
        if -30 <= y <= H + 30:
            w = max(4, int(sz * (0.45 + 0.55 * abs(math.cos(local_t * 8.0 + ph)))))
            d.rectangle((x - w / 2, y - sz / 2, x + w / 2, y + sz / 2), fill=col)


def apply_zoom_and_shake(img, zoom, shake_x, shake_y):
    if zoom <= 1.001 and shake_x == 0 and shake_y == 0:
        return img
    cw = max(1, int(W / zoom))
    ch = max(1, int(H / zoom))
    cx = W // 2 - int(shake_x)
    cy = H // 2 - int(shake_y)
    x0 = max(0, min(W - cw, cx - cw // 2))
    y0 = max(0, min(H - ch, cy - ch // 2))
    cropped = img.crop((x0, y0, x0 + cw, y0 + ch))
    return cropped.resize((W, H), Image.BILINEAR)


def apply_rgb_glitch(img, shift_px):
    if shift_px <= 0:
        return img
    arr = np.array(img)
    out = arr.copy()
    out[:, shift_px:, 0] = arr[:, :-shift_px, 0]
    out[:, :-shift_px, 2] = arr[:, shift_px:, 2]
    return Image.fromarray(out, mode="RGB")


def apply_sepia(img):
    arr = np.array(img, dtype=np.float32)
    gray = arr[:, :, 0] * 0.299 + arr[:, :, 1] * 0.587 + arr[:, :, 2] * 0.114
    sep = np.stack([
        np.clip(gray * 1.08, 0, 255),
        np.clip(gray * 0.94, 0, 255),
        np.clip(gray * 0.72, 0, 255),
    ], axis=-1)
    return Image.fromarray(sep.astype(np.uint8), mode="RGB")


def apply_loudnorm_two_pass(raw_wav, master_wav):
    """ffmpeg 2-pass loudnorm (I=-14, TP=-1.0, LRA=9) で YouTube 基準にマスタリング。"""
    ff = ffmpeg_path()
    p1 = subprocess.run(
        [ff, "-y", "-i", raw_wav, "-af", "loudnorm=I=-14:TP=-1.0:LRA=9:print_format=json", "-f", "null", "NUL"],
        check=True, capture_output=True, text=True,
    )
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", p1.stderr, re.DOTALL)
    if not m:
        raise RuntimeError(f"loudnorm pass 1 JSON not found:\n{p1.stderr[-500:]}")
    stats = json.loads(m.group(0))
    af2 = (
        f"loudnorm=I=-14:TP=-1.0:LRA=9:linear=true"
        f":measured_I={stats['input_i']}"
        f":measured_TP={stats['input_tp']}"
        f":measured_LRA={stats['input_lra']}"
        f":measured_thresh={stats['input_thresh']}"
        f":offset={stats['target_offset']}"
    )
    subprocess.run(
        [ff, "-y", "-loglevel", "error", "-i", raw_wav, "-af", af2, "-ar", str(SR), "-ac", "1", "-c:a", "pcm_s16le", master_wav],
        check=True,
    )
    print(f"Loudnorm stats: input_i={stats['input_i']}dB TP={stats['input_tp']}dB -> normalized to I=-14.0 LUFS")


def main():
    subprocess.run([sys.executable, os.path.join(TOOLS_DIR, "synthesize.py"), PROJECT], check=True)
    make_audio.build_all_sfx()

    src = project_dir(PROJECT)
    out_dir = output_dir(PROJECT)
    voice_dir = os.path.join(out_dir, "voices")
    sfx_dir = os.path.join(out_dir, "sfx")

    events = parse_script(os.path.join(src, "script.txt"))
    index = json.load(open(os.path.join(voice_dir, "index.json"), encoding="utf-8"))
    voices = [e for e in events if e[0] == "voice"]
    if [(e["speaker"], e["reading"]) for e in index] != [(v[1], v[3]) for v in voices]:
        raise SystemExit("音声キャッシュが台本と一致しません")

    pcms = [load_jetcut_voice(os.path.join(voice_dir, e["file"]), speed=VOICE_SPEED) for e in index]

    t = LEAD
    lines = []
    scenes = []
    exprs = [(0.0, "normal")]
    scene_line_counter = {}

    for e in events:
        if e[0] == "expr":
            exprs.append((t, e[1]))
        elif e[0] == "image":
            img_name = e[1]
            st = 0.0 if not lines and not scenes else t
            if scenes:
                scenes[-1] = (scenes[-1][0], st, scenes[-1][2], scenes[-1][3])
            scenes.append((st, st, img_name, os.path.join(src, "assets", img_name)))
            scene_line_counter[img_name] = 0
        elif e[0] == "pause":
            t += e[1]
        else:
            li = len(lines)
            pcm = pcms[li]
            dur = len(pcm) / SR
            cur_scene = scenes[-1][2]
            in_idx = scene_line_counter[cur_scene]
            scene_line_counter[cur_scene] += 1
            lines.append((t, t + dur + GAP, e[1], e[2], pcm, cur_scene, in_idx))
            t += dur + GAP

    total = t - GAP + TAIL
    if scenes:
        scenes[-1] = (scenes[-1][0], total, scenes[-1][2], scenes[-1][3])

    scene_map = {name: (st, en) for st, en, name, _ in scenes}
    line_by_key = {(sc, idx): (st, en) for st, en, _, _, _, sc, idx in lines}

    sfx_events = []
    clip_audio_events = []  # (start_sec, pcm)
    bgm_mute_spans = []
    hide_tachie_spans = []
    fx_zooms = []
    fx_shakes = []
    fx_flashes = []
    fx_glitches = []
    fx_confetti = []
    fx_xp_popups = []
    fx_happy_cat = []
    fx_sad_meme = []
    fx_muhehehe = []
    fx_maracas = []
    fx_fire = []
    fx_speedlines = []
    fx_explosions = []
    fx_smash = []
    fx_tbc_gb = []
    fx_pop_banners = []

    def add_zoom(t0, dur=0.30, peak=1.11):
        fx_zooms.append((t0, dur, peak))

    def add_shake(t0, dur=0.30, amp=18):
        fx_shakes.append((t0, dur, amp))

    def add_flash(t0, dur=0.18, col=(255, 255, 255)):
        fx_flashes.append((t0, dur, col))

    # カットイン動画以外の切替にスナップインズーム
    skip_zoom_cuts = {
        "cut02_iwata_direct.png", "cut03_kiritan_start.png",
        "cut10_tbc_meme.png", "cut12_sakurai_lie.png", "cut34_sponsor_credits.png",
    }
    for st, _, name, _ in scenes[1:]:
        if name not in skip_zoom_cuts:
            add_zoom(st, 0.22, 1.10)

    # 外部動画クリップ事前読み込み
    iwata_frames, iwata_pcm = load_video_clip_frames_and_audio(os.path.join(CUSTOM_MEMES_DIR, "iwata_direct.mp4"), 0.0, 2.50)
    kiritan_frames, kiritan_pcm = load_video_clip_frames_and_audio(os.path.join(CUSTOM_MEMES_DIR, "kiritan_start.mp4"), 0.0, 2.00)
    sakurai_frames, sakurai_pcm = load_video_clip_frames_and_audio(os.path.join(CUSTOM_MEMES_DIR, "sakurai_lie.mp4"), 0.0, 3.15)
    tbc_frames, tbc_pcm = load_video_clip_frames_and_audio(os.path.join(CUSTOM_MEMES_DIR, "tbc_meme.mp4"), 2.35, 4.30, chroma="green")

    # cut01: Windows XP 起動音 + 直接前振り
    sfx_events.append((0.02, "xp_startup", 0.58))

    # cut02: 岩田社長「直接！」本人動画カットイン
    if "cut02_iwata_direct.png" in scene_map:
        st, en = scene_map["cut02_iwata_direct.png"]
        bgm_mute_spans.append((st, en))
        hide_tachie_spans.append((st, en))
        clip_audio_events.append((st, iwata_pcm))

    # cut03: 東北きりたん「ついに始まりました。」本人動画カットイン
    if "cut03_kiritan_start.png" in scene_map:
        st, en = scene_map["cut03_kiritan_start.png"]
        bgm_mute_spans.append((st, en))
        hide_tachie_spans.append((st, en))
        clip_audio_events.append((st, kiritan_pcm))

    # cut04: ゲームジャムです！！ + エアホーン + ハッピー猫GB + 集中線 + 紙吹雪
    if "cut04_bb_opening.png" in scene_map:
        st, en = scene_map["cut04_bb_opening.png"]
        sfx_events.append((st, "airhorn", 0.58))
        add_flash(st, 0.20, (255, 255, 255))
        add_shake(st, 0.35, 22)
        add_zoom(st, 0.40, 1.15)
        fx_confetti.append((st, min(4.0, en - st)))
        fx_happy_cat.append((st, en))
        fx_speedlines.append((st, en))
        if ("cut04_bb_opening.png", 1) in line_by_key:
            zst, _ = line_by_key[("cut04_bb_opening.png", 1)]
            sfx_events.append((zst, "vine_boom", 0.68))
            add_shake(zst, 0.24, 15)

    # cut06: オータムの無念（悲しみの猫ミーム + バイオリン）
    if "cut06_autumn_revenge.png" in scene_map:
        st, en = scene_map["cut06_autumn_revenge.png"]
        bgm_mute_spans.append((st, en))
        sfx_events.append((st + 0.02, "sad_violin", 0.58))
        fx_sad_meme.append((st, en))

    # cut09: WORLD PREMIERE + ドラムロール
    if "cut09_world_premiere.png" in scene_map:
        st, en = scene_map["cut09_world_premiere.png"]
        bgm_mute_spans.append((st, en))
        sfx_events.append((max(st, en - 1.7), "drumroll", 0.65))

    # cut10: To Be Continued 音あり GB ミーム + セピア
    if "cut10_tbc_meme.png" in scene_map:
        st, en = scene_map["cut10_tbc_meme.png"]
        bgm_mute_spans.append((st, en))
        clip_audio_events.append((st, tbc_pcm[:int((en - st) * SR)]))
        fx_tbc_gb.append((st, en))

    # cut11: ダミージャンル
    if ("cut11_dummy_genre.png", 0) in line_by_key:
        st, _ = line_by_key[("cut11_dummy_genre.png", 0)]
        sfx_events.append((st + 0.8, "metal_pipe", 0.68))
        add_shake(st + 0.8, 0.26, 16)
    if ("cut11_dummy_genre.png", 1) in line_by_key:
        st, _ = line_by_key[("cut11_dummy_genre.png", 1)]
        sfx_events.append((st, "vine_boom", 0.65))

    # cut12: 桜井政博「ま、嘘なんですけどね」本人動画カットイン
    if "cut12_sakurai_lie.png" in scene_map:
        st, en = scene_map["cut12_sakurai_lie.png"]
        bgm_mute_spans.append((st, en))
        hide_tachie_spans.append((st, en))
        clip_audio_events.append((st, sakurai_pcm))

    # cut13: スクロールシューティング 参戦！！（スマブラ参戦BB + TNT爆発BB + 集中線 + ホームラン音）
    if "cut13_genre_reveal.png" in scene_map:
        st, en = scene_map["cut13_genre_reveal.png"]
        sfx_events.append((st, "homerun", 0.72))
        add_flash(st, 0.20, (255, 255, 255))
        add_shake(st, 0.42, 22)
        add_zoom(st, 0.50, 1.16)
        fx_confetti.append((st, en - st))
        fx_speedlines.append((st, en))
        fx_explosions.append((st, 0.95))
        fx_smash.append((st, en))
        fx_pop_banners.append((st + 0.20, en, "genre"))

    # cut14: ジャンル自由
    if "cut14_genre_freedom.png" in scene_map:
        st, _ = scene_map["cut14_genre_freedom.png"]
        fx_glitches.append((st, 0.18, 16))

    # cut15: Time card
    if "cut15_timecard_schedule.png" in scene_map:
        st, _ = scene_map["cut15_timecard_schedule.png"]
        sfx_events.append((st, "whoosh", 0.62))

    # cut19: 異議あり＋減点＋YOU DIED
    if "cut19_objection_penalty.png" in scene_map:
        st, en = scene_map["cut19_objection_penalty.png"]
        bgm_mute_spans.append((st, st + 1.05))
        sfx_events.append((st, "objection", 0.72))
        add_flash(st, 0.20, (255, 70, 70))
        add_shake(st, 0.36, 20)
        fx_speedlines.append((st, min(en, st + 1.4)))
        fx_pop_banners.append((st, min(en, st + 0.72), "objection"))
        mid = st + (en - st) * 0.48
        sfx_events.append((mid, "you_died", 0.64))
        sfx_events.append((mid, "vine_boom", 0.62))
        fx_pop_banners.append((mid, min(en, mid + 0.80), "penalty"))

    # cut20: エラー999件＋左右たき火BB
    if "cut20_error_fire.png" in scene_map:
        st, en = scene_map["cut20_error_fire.png"]
        sfx_events.append((st, "alert", 0.68))
        add_flash(st, 0.16, (255, 40, 40))
        add_shake(st, 0.28, 14)
        fx_fire.append((st, en))

    # cut22: 圧倒的に好評
    if ("cut22_sched_playtest.png", 1) in line_by_key:
        st, _ = line_by_key[("cut22_sched_playtest.png", 1)]
        sfx_events.append((st, "undertale", 0.60))

    # cut24 / cut25: NG強調
    if "cut24_submit_drive.png" in scene_map:
        st, _ = scene_map["cut24_submit_drive.png"]
        sfx_events.append((st + 1.1, "xp_error", 0.60))
    if ("cut25_submit_pdf.png", 1) in line_by_key:
        st, _ = line_by_key[("cut25_submit_pdf.png", 1)]
        sfx_events.append((st, "bonk", 0.68))
        add_shake(st, 0.22, 14)

    # cut26: .exe マラカス猫 BB
    if ("cut26_submit_exe.png", 1) in line_by_key:
        st, en = line_by_key[("cut26_submit_exe.png", 1)]
        sfx_events.append((st, "vine_boom", 0.68))
        fx_glitches.append((st, 0.22, 18))
        fx_maracas.append((st, en))
        fx_pop_banners.append((st + 0.25, min(en, st + 1.05), "exe"))

    # cut27: 仕事猫「ヨシ！」→ ダメです！XPエラー連鎖
    if ("cut27_shigoto_neko_webgl.png", 1) in line_by_key:
        st, en = line_by_key[("cut27_shigoto_neko_webgl.png", 1)]
        sfx_events.append((st, "bonk", 0.70))
        sfx_events.append((st + 0.12, "xp_error", 0.62))
        sfx_events.append((st + 0.38, "xp_error", 0.62))
        sfx_events.append((st + 0.64, "xp_error", 0.62))
        add_shake(st, 0.32, 18)
        fx_xp_popups.append((st + 0.12, en))
        fx_pop_banners.append((st + 0.55, min(en, st + 1.45), "rejected"))

    # cut29: チートシート釣り → 嘘です！！ + MUHEHEHE猫
    if "cut29_rickroll_bait.png" in scene_map:
        st, _ = scene_map["cut29_rickroll_bait.png"]
        sfx_events.append((st, "alert", 0.62))
        if ("cut29_rickroll_bait.png", 1) in line_by_key:
            st2, en2 = line_by_key[("cut29_rickroll_bait.png", 1)]
            sfx_events.append((st2, "record_scratch", 0.68))
            fx_pop_banners.append((st2, en2, "lie"))
            fx_muhehehe.append((st2, en2))

    # cut33: 開発スタート
    if "cut33_undertale_start.png" in scene_map:
        st, en = scene_map["cut33_undertale_start.png"]
        sfx_events.append((st + 0.2, "homerun", 0.70))
        add_flash(st + 0.2, 0.18, (255, 255, 255))
        fx_confetti.append((st + 0.2, en - (st + 0.2)))
        fx_speedlines.append((st + 0.2, en))
        fx_explosions.append((st + 0.2, 0.95))
        if ("cut33_undertale_start.png", 1) in line_by_key:
            zst, _ = line_by_key[("cut33_undertale_start.png", 1)]
            sfx_events.append((zst, "undertale", 0.64))
            fx_pop_banners.append((zst + 0.45, en, "start"))

    # cut34: 提供スポンサー（立ち絵非表示・最後フェード）
    if "cut34_sponsor_credits.png" in scene_map:
        st, en = scene_map["cut34_sponsor_credits.png"]
        hide_tachie_spans.append((st, en))
        add_flash(st, 0.25, (255, 255, 255))

    # ------------------------------------------------------------------
    # 本格的音声ミキシング（個別RMS正規化 + 滑らかダッキング + 2-pass loudnorm）
    # ------------------------------------------------------------------
    n_audio = int(total * SR) + 1
    voice_bus = np.zeros(n_audio, dtype=np.float64)
    for st, _, _, _, pcm, _, _ in lines:
        i0 = int(st * SR)
        end = min(n_audio, i0 + len(pcm))
        voice_bus[i0:end] += pcm[:end - i0]
    for st, apcm in clip_audio_events:
        i0 = int(st * SR)
        end = min(n_audio, i0 + len(apcm))
        if end > i0:
            voice_bus[i0:end] += apcm[:end - i0]

    sfx_bus = np.zeros(n_audio, dtype=np.float64)
    sfx_cache = {}
    for t0, name, gain in sfx_events:
        if name not in sfx_cache:
            raw_sfx = load_wav_float(os.path.join(sfx_dir, f"{name}.wav"))
            trms = 0.16 if name in STRONG_SFX else 0.13
            sfx_cache[name] = normalize_active_rms(raw_sfx, target_rms=trms, min_gain=0.45, max_gain=2.4)
        spcm = sfx_cache[name]
        i0 = int(t0 * SR)
        end = min(n_audio, i0 + len(spcm))
        if end > i0:
            sfx_bus[i0:end] += spcm[:end - i0] * gain

    bgm_main = load_audio_segment(os.path.join(sfx_dir, "bgm_main.wav"), start_sec=0.0, speed=1.03)
    hype_path = os.path.join(CUSTOM_SFX_DIR, "bgm_hype.wav")
    bgm_hype = load_audio_segment(hype_path, start_sec=0.0, speed=1.03) if os.path.exists(hype_path) else bgm_main
    shining_path = os.path.join(CUSTOM_SFX_DIR, "bgm_shining_star.wav")
    bgm_shining = load_audio_segment(shining_path, start_sec=52.95, speed=1.0) if os.path.exists(shining_path) else bgm_hype

    def tile_bgm(track, target_rms):
        rms = float(np.sqrt(np.mean(track ** 2)))
        scale = (target_rms / rms) if rms > 1e-5 else 0.20
        reps = int(math.ceil(n_audio / len(track))) + 1
        return np.tile(track, reps)[:n_audio] * scale

    bus_main = tile_bgm(bgm_main, 0.056)
    bus_hype = tile_bgm(bgm_hype, 0.060)

    bgm_bus = bus_main.copy()
    hype_spans = []
    if "cut13_genre_reveal.png" in scene_map and "cut16_sched_start.png" in scene_map:
        hype_spans.append((scene_map["cut13_genre_reveal.png"][0], scene_map["cut16_sched_start.png"][0]))
    if "cut26_submit_exe.png" in scene_map and "cut34_sponsor_credits.png" in scene_map:
        hype_spans.append((scene_map["cut26_submit_exe.png"][0], scene_map["cut34_sponsor_credits.png"][0]))
    for hst, hen in hype_spans:
        i0, i1 = int(hst * SR), min(n_audio, int(hen * SR))
        bgm_bus[i0:i1] = bus_hype[i0:i1]

    duck = np.ones(n_audio, dtype=np.float64)
    for st, en, *_ in lines:
        i0 = max(0, int((st - 0.04) * SR))
        i1 = min(n_audio, int((en - GAP + 0.04) * SR))
        duck[i0:i1] = 0.40
    for mst, men in bgm_mute_spans:
        i0 = max(0, int(mst * SR))
        i1 = min(n_audio, int(men * SR))
        duck[i0:i1] = 0.0

    # 0.08秒移動平均でダッキングの切り替わりを滑らかにする
    klen = max(1, int(0.08 * SR))
    duck = np.convolve(duck, np.ones(klen) / klen, mode="same")
    bgm_bus *= duck

    # 提供スポンサー枠（魔王魂シャイニングスター サビを主役音量で再生）
    if "cut34_sponsor_credits.png" in scene_map:
        sp_st, _ = scene_map["cut34_sponsor_credits.png"]
        i0 = int(sp_st * SR)
        rem = n_audio - i0
        if rem > 0:
            s_rms = float(np.sqrt(np.mean(bgm_shining[:min(len(bgm_shining), rem)] ** 2)))
            s_scale = (0.145 / s_rms) if s_rms > 1e-5 else 0.65
            seg = (np.tile(bgm_shining, int(math.ceil(rem / len(bgm_shining))) + 1)[:rem]) * s_scale
            fin = min(rem, int(0.35 * SR))
            fout = min(rem, int(1.30 * SR))
            seg[:fin] *= np.linspace(0.0, 1.0, fin)
            seg[-fout:] *= np.linspace(1.0, 0.0, fout)
            bgm_bus[i0:n_audio] = seg

    mix = voice_bus + sfx_bus + bgm_bus
    mix_pcm = np.clip(mix * 32767.0, -32768, 32767).astype(np.int16)

    raw_wav = os.path.join(out_dir, "mix_raw.wav")
    master_wav = os.path.join(out_dir, "mix_master.wav")
    with wave.open(raw_wav, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(mix_pcm.tobytes())
    apply_loudnorm_two_pass(raw_wav, master_wav)

    # ------------------------------------------------------------------
    # フレームレンダリング
    # ------------------------------------------------------------------
    font_path = find_font()
    scene_bases = []
    for _, _, _, p in scenes:
        with Image.open(p) as raw:
            scene_bases.append(raw.convert("RGB").resize((W, H), Image.LANCZOS))

    tachie_cache = {}
    zunda_tachie = load_zundamon_tachie()
    xp_popups = make_xp_popup_layer(font_path)
    confetti_parts = build_confetti_particles()
    subs_cache = {}

    pop_banners = {
        "genre": render_pop_banner(font_path, "スクロールシューティング！！", (255, 240, 70), (0, 0, 0), 96),
        "objection": render_pop_banner(font_path, "異議あり！！", (255, 235, 60), (210, 20, 30), 132),
        "penalty": render_pop_banner(font_path, "延期なし！減点！", (255, 70, 70), (0, 0, 0), 116),
        "exe": render_pop_banner(font_path, ".exe 編集！！", (190, 145, 255), (0, 0, 0), 132),
        "rejected": render_pop_banner(font_path, "審査対象外！！", (255, 50, 50), (0, 0, 0), 128),
        "lie": render_pop_banner(font_path, "嘘です！！", (255, 60, 60), (255, 255, 255), 140),
        "start": render_pop_banner(font_path, "開発スタート！！", (255, 235, 60), (130, 50, 220), 124),
    }

    happy_frames = load_chroma_video_frames(os.path.join(CUSTOM_MEMES_DIR, "happy_cat.mp4"), 0.0, 9.0, (860, 484), mode="green")
    sad_frames = load_chroma_video_frames(os.path.join(CUSTOM_MEMES_DIR, "sad_meme.mp4"), 0.5, 6.5, (540, 380), mode="green")
    muhehehe_frames = load_chroma_video_frames(os.path.join(CUSTOM_MEMES_DIR, "cat_muhehehe.mp4"), 0.0, 3.0, (520, 468), mode="green")
    maracas_frames = load_chroma_video_frames(os.path.join(CUSTOM_MEMES_DIR, "cat_maracas.mp4"), 0.0, 0.58, (540, 304), mode="blue")
    fire_frames = load_chroma_video_frames(os.path.join(CUSTOM_MEMES_DIR, "fire_bb.mp4"), 0.0, 2.0, (250, 250), mode="blue")
    speedline_frames = load_chroma_video_frames(os.path.join(CUSTOM_MEMES_DIR, "speedlines.mp4"), 0.0, 4.0, (W, H), mode="speedlines_white")
    explosion_frames = load_chroma_video_frames(os.path.join(CUSTOM_MEMES_DIR, "explosion.mp4"), 4.85, 0.95, (W, H), mode="blue")
    smash_frames = load_chroma_video_frames(os.path.join(CUSTOM_MEMES_DIR, "smash_bg.mp4"), 0.45, 4.20, (W, H), mode="blue")

    mp4 = os.path.join(out_dir, f"{PROJECT}.mp4")
    ff = subprocess.Popen(
        [
            ffmpeg_path(), "-y", "-loglevel", "error",
            "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
            "-i", master_wav,
            "-c:v", "libx264", "-preset", "medium", "-crf", "19",
            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest",
            "-movflags", "+faststart", mp4,
        ],
        stdin=subprocess.PIPE,
    )

    total_frames = int(total * FPS)
    rng = np.random.default_rng(777)
    last_static_key = None
    last_static_buf = None

    def active_local(spans, now):
        for st, en in spans:
            if st <= now < en:
                return now - st
        return None

    iwata_span = [scene_map["cut02_iwata_direct.png"]] if "cut02_iwata_direct.png" in scene_map else []
    kiritan_span = [scene_map["cut03_kiritan_start.png"]] if "cut03_kiritan_start.png" in scene_map else []
    sakurai_span = [scene_map["cut12_sakurai_lie.png"]] if "cut12_sakurai_lie.png" in scene_map else []
    zunda_intro_start = scene_map["cut04_bb_opening.png"][0] if "cut04_bb_opening.png" in scene_map else 0.0

    for fi in range(total_frames):
        now = fi / FPS
        si = max(i for i, (st, _, _, _) in enumerate(scenes) if st <= now)
        li = next((i for i, (s, e, *_) in enumerate(lines) if (s - 0.05) <= now < e), -1)
        expr = [x for tt, x in exprs if tt <= now][-1]

        hide_tachie = active_local(hide_tachie_spans, now) is not None
        mouth = "closed"
        himari_speaking = False
        zunda_speaking = False
        if li >= 0:
            st, _, spk, _, pcm, _, _ = lines[li]
            himari_speaking = (spk == "冥鳴ひまり")
            zunda_speaking = (spk == "ずんだもん")
            if now >= st and not hide_tachie:
                a = int((now - st) * SR)
                seg = pcm[a:a + SR // FPS]
                rms = float(np.sqrt((seg ** 2).mean())) if len(seg) else 0.0
                if spk == "冥鳴ひまり" and rms > 0.036:
                    mouth = "open"

        zoom = 1.0
        for zst, zdur, peak in fx_zooms:
            if zst <= now < zst + zdur:
                zoom = max(zoom, 1.0 + (peak - 1.0) * math.exp(-5.0 * (now - zst) / zdur))

        sx, sy = 0, 0
        for sst, sdur, amp in fx_shakes:
            if sst <= now < sst + sdur:
                decay = 1.0 - (now - sst) / sdur
                sx += int(rng.uniform(-amp, amp) * decay)
                sy += int(rng.uniform(-amp, amp) * decay)

        flash_alpha, flash_col = 0.0, (255, 255, 255)
        for fst, fdur, col in fx_flashes:
            if fst <= now < fst + fdur:
                flash_alpha = max(flash_alpha, 0.72 * (1.0 - (now - fst) / fdur))
                flash_col = col

        glitch_px = 0
        for gst, gdur, gshift in fx_glitches:
            if gst <= now < gst + gdur:
                glitch_px = max(glitch_px, gshift)

        iw_local = active_local(iwata_span, now) if iwata_frames else None
        kr_local = active_local(kiritan_span, now) if kiritan_frames else None
        sk_local = active_local(sakurai_span, now) if sakurai_frames else None
        tbc_local = active_local(fx_tbc_gb, now) if tbc_frames else None
        confetti_local = active_local(fx_confetti, now)
        happy_local = active_local(fx_happy_cat, now) if happy_frames else None
        sad_local = active_local(fx_sad_meme, now) if sad_frames else None
        muh_local = active_local(fx_muhehehe, now) if muhehehe_frames else None
        mar_local = active_local(fx_maracas, now) if maracas_frames else None
        fire_local = active_local(fx_fire, now) if fire_frames else None
        sl_local = active_local(fx_speedlines, now) if speedline_frames else None
        sm_local = active_local(fx_smash, now) if smash_frames else None

        exp_local = None
        if explosion_frames:
            for est, edur in fx_explosions:
                if est <= now < est + edur:
                    exp_local = now - est
                    break

        xp_count = 0
        for xst, xen in fx_xp_popups:
            if xst <= now < xen:
                xp_count = min(3, 1 + int((now - xst) / 0.24))
                break

        banner_item = None
        for bst, ben, bkey in fx_pop_banners:
            if bst <= now < ben:
                banner_item = (bkey, min(1.0, (now - bst) / 0.14))
                break

        has_anim = (
            zoom > 1.001 or sx != 0 or sy != 0 or flash_alpha > 0.01 or glitch_px > 0
            or iw_local is not None or kr_local is not None or sk_local is not None
            or tbc_local is not None or confetti_local is not None or xp_count > 0
            or happy_local is not None or sad_local is not None or muh_local is not None
            or mar_local is not None or fire_local is not None or sl_local is not None
            or sm_local is not None or exp_local is not None or banner_item is not None
        )

        static_key = (si, li, expr, mouth, himari_speaking, zunda_speaking, hide_tachie)
        if not has_anim and static_key == last_static_key and last_static_buf is not None:
            ff.stdin.write(last_static_buf)
            continue

        # ベース映像（実写・きりたんカットインは動画で置換）
        if iw_local is not None:
            img = iwata_frames[min(len(iwata_frames) - 1, int(iw_local * FPS))].copy()
        elif kr_local is not None:
            img = kiritan_frames[min(len(kiritan_frames) - 1, int(kr_local * FPS))].copy()
        elif sk_local is not None:
            img = sakurai_frames[min(len(sakurai_frames) - 1, int(sk_local * FPS))].copy()
        else:
            img = scene_bases[si].copy()

        # To Be Continued 音あり GB + セピア（立ち絵・字幕を避けて上に配置）
        if tbc_local is not None:
            if tbc_local >= 1.45:
                img = apply_sepia(img)
            tf = tbc_frames[min(len(tbc_frames) - 1, int(tbc_local * FPS))]
            img.paste(tf, (340, -170), tf)

        # ハッピー猫 GB（cut04 中央）
        if happy_local is not None:
            hf = happy_frames[int(happy_local * FPS) % len(happy_frames)]
            img.paste(hf, ((W - hf.width) // 2, 260), hf)

        # 悲しみ猫 GB（cut06 左側セーフゾーン）
        if sad_local is not None:
            sf = sad_frames[int(sad_local * FPS) % len(sad_frames)]
            img.paste(sf, (240, 260), sf)

        # たき火 BB（cut20 左右）
        if fire_local is not None:
            ff_im = fire_frames[int(fire_local * FPS) % len(fire_frames)]
            for fx in (350, 1320):
                img.paste(ff_im, (fx, 560), ff_im)

        # MUHEHEHE 猫 GB（cut29）
        if muh_local is not None:
            mf = muhehehe_frames[int(muh_local * FPS) % len(muhehehe_frames)]
            img.paste(mf, ((W - mf.width) // 2, 250), mf)

        # マラカス猫 BB（cut26 右寄りセーフゾーン）
        if mar_local is not None:
            mf = maracas_frames[int(mar_local * FPS) % len(maracas_frames)]
            img.paste(mf, (1080, 290), mf)

        # XP エラー連鎖
        for k in range(xp_count):
            px, py, pimg = xp_popups[k]
            img.paste(pimg, (px, py), pimg)

        # スマブラ参戦 毛筆＋ロゴ BB アニメ（cut13）
        if sm_local is not None:
            smf = smash_frames[min(len(smash_frames) - 1, int(sm_local * FPS))]
            img.paste(smf, (0, 0), smf)

        # マイクラ TNT 爆発 BB
        if exp_local is not None:
            ef = explosion_frames[min(len(explosion_frames) - 1, int(exp_local * FPS))]
            img.paste(ef, (0, 0), ef)

        # 動く集中線
        if sl_local is not None:
            slf = speedline_frames[int(sl_local * FPS) % len(speedline_frames)]
            img.paste(slf, (0, 0), slf)

        # 紙吹雪
        if confetti_local is not None:
            apply_confetti(img, confetti_parts, confetti_local)

        if zoom > 1.001 or sx != 0 or sy != 0:
            img = apply_zoom_and_shake(img, zoom, sx, sy)
        if glitch_px > 0:
            img = apply_rgb_glitch(img, glitch_px)
        if flash_alpha > 0.01:
            ov = Image.new("RGB", (W, H), flash_col)
            img = Image.blend(img, ov, flash_alpha)

        if banner_item is not None:
            bkey, prog = banner_item
            bim = pop_banners[bkey]
            sc = 1.38 - 0.38 * prog
            bw, bh = max(1, int(bim.width * sc)), max(1, int(bim.height * sc))
            bs = bim.resize((bw, bh), Image.BILINEAR)
            img.paste(bs, ((W - bw) // 2, 340 - bh // 2), bs)

        if not hide_tachie:
            tachie = tachie_cache.setdefault((expr, mouth), load_tachie(expr, mouth))
            if tachie is not None:
                hy = (905 - HIMARI_H) + (-14 if himari_speaking else 16)
                img.paste(tachie, (W - tachie.width - 10, hy), tachie)

            if zunda_tachie is not None and (zunda_speaking or now >= zunda_intro_start):
                zy = (900 - ZUNDA_H) + (-16 if zunda_speaking else 22)
                img.paste(zunda_tachie, (14, zy), zunda_tachie)

        if li >= 0:
            if li not in subs_cache:
                subs_cache[li] = render_subtitle_box(font_path, lines[li][2], lines[li][3])
            img.paste(subs_cache[li], (0, 0), subs_cache[li])

        buf = img.tobytes()
        ff.stdin.write(buf)

        if not has_anim:
            last_static_key = static_key
            last_static_buf = buf

    ff.stdin.close()
    if ff.wait() != 0:
        raise SystemExit("ffmpeg が失敗しました")
    for wtmp in (raw_wav, master_wav):
        if os.path.exists(wtmp):
            os.remove(wtmp)
    print(f"OK: {mp4}（{total:.1f} 秒、セリフ {len(lines)} 件）")


if __name__ == "__main__":
    main()
