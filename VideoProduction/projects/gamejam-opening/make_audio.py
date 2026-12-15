"""gamejam-opening 用の合成 SE（15種）および BPM132 ループ BGM を生成する。

custom_sfx/<name>.wav（ニコニ・コモンズ等の手持ち素材）が存在する場合は、
24000Hz / 16bit mono へ自動変換して優先採用する。

使い方:
    python make_audio.py
"""
import os
import wave
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
MOVIES_ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
SFX_OUT_DIR = os.path.join(MOVIES_ROOT, "output", "gamejam-opening", "sfx")
CUSTOM_SFX_DIR = os.path.join(HERE, "custom_sfx")
SR = 24000


def save_wav(path, audio):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    peak = float(np.max(np.abs(audio))) if len(audio) else 0.0
    if peak > 0.98:
        audio = audio * (0.95 / peak)
    pcm = np.clip(audio * 32767.0, -32768, 32767).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def load_custom_wav(path):
    """任意の mono/stereo, 任意レート WAV を 24000Hz float32 mono へ変換する。"""
    with wave.open(path, "rb") as w:
        ch = w.getnchannels()
        sw = w.getsampwidth()
        rate = w.getframerate()
        raw = w.readframes(w.getnframes())

    if sw == 1:
        data = (np.frombuffer(raw, dtype=np.uint8).astype(np.float32) - 128.0) / 128.0
    elif sw == 2:
        data = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    elif sw == 4:
        data = np.frombuffer(raw, dtype=np.int32).astype(np.float32) / 2147483648.0
    else:
        raise ValueError(f"Unsupported sample width {sw}: {path}")

    if ch > 1:
        data = data.reshape(-1, ch).mean(axis=1)

    if rate != SR and len(data) > 1:
        new_len = max(1, int(round(len(data) * SR / rate)))
        xp = np.linspace(0.0, 1.0, len(data))
        x = np.linspace(0.0, 1.0, new_len)
        data = np.interp(x, xp, data).astype(np.float32)
    return data


def _t(dur):
    return np.arange(int(SR * dur), dtype=np.float64) / SR


def _env_exp(n, rate=8.0):
    t = np.linspace(0.0, 1.0, n)
    return np.exp(-rate * t)


def gen_xp_startup():
    notes = [(0.00, 0.45, 523.25), (0.14, 0.40, 659.25), (0.28, 0.45, 783.99),
             (0.42, 0.85, 987.77), (0.58, 1.00, 1174.66)]
    buf = np.zeros(int(SR * 1.7), dtype=np.float64)
    for st, dur, f in notes:
        i0 = int(st * SR)
        t = _t(dur)
        tone = (np.sin(2 * np.pi * f * t) * 0.55
                + np.sin(2 * np.pi * f * 2 * t) * 0.25
                + np.sin(2 * np.pi * f * 0.5 * t) * 0.20)
        atk = np.minimum(1.0, t / 0.025)
        rel = np.exp(-3.2 * t)
        end = min(len(buf), i0 + len(t))
        buf[i0:end] += (tone * atk * rel)[:end - i0] * 0.35
    return buf


def gen_airhorn():
    # MLG 風3発ショートバースト + ロング
    bursts = [(0.00, 0.14), (0.17, 0.14), (0.34, 0.62)]
    buf = np.zeros(int(SR * 1.05), dtype=np.float64)
    for st, dur in bursts:
        i0 = int(st * SR)
        t = _t(dur)
        f_base = 466.16 * (1.0 - 0.08 * np.maximum(0.0, t - dur * 0.55) / dur)
        sig = np.zeros_like(t)
        for ratio in (0.992, 1.0, 1.009, 1.501):
            phase = 2 * np.pi * np.cumsum(f_base * ratio) / SR
            saw = 2.0 * ((phase / (2 * np.pi)) % 1.0) - 1.0
            sig += saw
        sig = np.tanh(sig * 0.8)
        atk = np.minimum(1.0, t / 0.01)
        rel = np.minimum(1.0, (dur - t) / 0.03)
        end = min(len(buf), i0 + len(t))
        buf[i0:end] += (sig * atk * rel)[:end - i0] * 0.45
    return buf


def gen_vine_boom():
    dur = 1.35
    t = _t(dur)
    freq = 68.0 * np.exp(-3.5 * t) + 28.0
    phase = 2 * np.pi * np.cumsum(freq) / SR
    sub = np.sin(phase) * np.exp(-2.8 * t)
    click = np.random.default_rng(1).normal(0, 0.5, len(t)) * np.exp(-75.0 * t)
    sig = np.tanh((sub * 1.4 + click) * 1.2)
    return sig * 0.85


def gen_sad_violin():
    melody = [(0.00, 0.55, 440.0), (0.55, 0.50, 415.30), (1.05, 0.85, 349.23)]
    buf = np.zeros(int(SR * 2.0), dtype=np.float64)
    for st, dur, f in melody:
        i0 = int(st * SR)
        t = _t(dur)
        vib = 1.0 + 0.012 * np.sin(2 * np.pi * 5.5 * t)
        phase = 2 * np.pi * np.cumsum(f * vib) / SR
        saw = (2.0 * ((phase / (2 * np.pi)) % 1.0) - 1.0) * 0.4 + np.sin(phase) * 0.6
        atk = np.minimum(1.0, t / 0.08)
        rel = np.minimum(1.0, (dur - t) / 0.12)
        end = min(len(buf), i0 + len(t))
        buf[i0:end] += (saw * atk * rel)[:end - i0] * 0.55
    return buf


def gen_drumroll():
    dur = 1.5
    buf = np.zeros(int(SR * dur), dtype=np.float64)
    rng = np.random.default_rng(42)
    hits = np.linspace(0.0, 1.28, 34)
    for idx, ht in enumerate(hits):
        i0 = int(ht * SR)
        hl = int(SR * 0.055)
        t = np.arange(hl) / SR
        amp = 0.25 + 0.65 * (idx / len(hits))
        snare = (rng.normal(0, 0.7, hl) + np.sin(2 * np.pi * 195 * t) * 0.5) * np.exp(-38 * t)
        end = min(len(buf), i0 + hl)
        buf[i0:end] += snare[:end - i0] * amp * 0.55
    # 最後にシンバルヒット
    ci = int(1.30 * SR)
    ct = _t(0.20)
    cym = rng.normal(0, 0.8, len(ct)) * np.exp(-10 * ct)
    end = min(len(buf), ci + len(ct))
    buf[ci:end] += cym[:end - ci] * 0.65
    return buf


def gen_record_scratch():
    dur = 0.45
    t = _t(dur)
    rng = np.random.default_rng(7)
    freq = 900.0 * np.exp(-7.0 * t) + 120.0 * np.sin(2 * np.pi * 18 * t)
    phase = 2 * np.pi * np.cumsum(np.maximum(60.0, freq)) / SR
    scr = np.sin(phase) * 0.6 + rng.normal(0, 0.35, len(t))
    env = np.minimum(1.0, t / 0.015) * np.exp(-5.0 * t)
    return scr * env * 0.8


def gen_alert():
    dur = 0.55
    t = _t(dur)
    sig = (np.sin(2 * np.pi * 1174.66 * t) * 0.55
           + np.sin(2 * np.pi * 2349.32 * t) * 0.45
           + np.sin(2 * np.pi * 1760.00 * t) * 0.35)
    sig = np.tanh(sig * 1.6)
    env = np.minimum(1.0, t / 0.005) * np.exp(-7.5 * t)
    return sig * env * 0.75


def gen_objection():
    dur = 0.70
    t = _t(dur)
    f = 330.0 + 330.0 * np.minimum(1.0, t / 0.08)
    phase = 2 * np.pi * np.cumsum(f) / SR
    hit = np.tanh((np.sin(phase) + np.sin(2 * phase) * 0.6 + np.sin(1.5 * phase) * 0.5) * 1.4)
    rng = np.random.default_rng(9)
    slap = rng.normal(0, 0.8, len(t)) * np.exp(-45.0 * t)
    env = np.exp(-4.5 * t)
    return (hit * env * 0.65 + slap * 0.45)


def gen_you_died():
    dur = 2.0
    t = _t(dur)
    drone = (np.sin(2 * np.pi * 65.41 * t) * 0.6
             + np.sin(2 * np.pi * 69.30 * t) * 0.45
             + np.sin(2 * np.pi * 130.81 * t) * 0.35
             + np.sin(2 * np.pi * 196.00 * t) * 0.25)
    atk = np.minimum(1.0, t / 0.12)
    rel = np.exp(-1.5 * t)
    return np.tanh(drone * 1.1) * atk * rel * 0.75


def gen_xp_error():
    dur = 0.35
    t = _t(dur)
    sig = np.sin(2 * np.pi * 783.99 * t) * 0.55 + np.sin(2 * np.pi * 1046.50 * t) * 0.45
    env = np.minimum(1.0, t / 0.006) * np.exp(-10.0 * t)
    return sig * env * 0.7


def gen_bonk():
    dur = 0.30
    t = _t(dur)
    freq = 280.0 + 420.0 * np.exp(-45.0 * t)
    phase = 2 * np.pi * np.cumsum(freq) / SR
    sig = np.sin(phase) + 0.35 * np.sin(2.4 * phase)
    env = np.minimum(1.0, t / 0.003) * np.exp(-18.0 * t)
    return sig * env * 0.85


def gen_metal_pipe():
    dur = 1.4
    t = _t(dur)
    partials = [(880.0, 1.0, 2.8), (1395.0, 0.85, 3.2), (2120.0, 0.7, 4.0),
                (3180.0, 0.55, 5.5), (4410.0, 0.4, 7.0)]
    sig = np.zeros_like(t)
    for f, a, d in partials:
        sig += np.sin(2 * np.pi * f * t) * a * np.exp(-d * t)
    # バウンド感
    bounce = np.exp(-2.5 * t) * (1.0 + 0.35 * np.maximum(0.0, np.sin(2 * np.pi * 7.5 * t)))
    return np.tanh(sig * 0.7) * bounce * 0.75


def gen_homerun():
    dur = 1.2
    t = _t(dur)
    rng = np.random.default_rng(12)
    crack = rng.normal(0, 0.9, len(t)) * np.exp(-55.0 * t)
    ping = (np.sin(2 * np.pi * 1950 * t) * 0.6 + np.sin(2 * np.pi * 2925 * t) * 0.4) * np.exp(-4.5 * t)
    sweep = np.sin(2 * np.pi * np.cumsum(300 + 1800 * t) / SR) * np.exp(-3.2 * t) * 0.45
    sub = np.sin(2 * np.pi * np.cumsum(90 * np.exp(-4 * t) + 32) / SR) * np.exp(-3.5 * t) * 0.65
    return np.tanh((crack + ping + sweep + sub) * 1.1) * 0.8


def gen_undertale():
    notes = [(0.00, 0.11, 523.25), (0.10, 0.11, 659.25), (0.20, 0.11, 783.99), (0.30, 0.45, 1046.50)]
    buf = np.zeros(int(SR * 0.85), dtype=np.float64)
    for st, dur, f in notes:
        i0 = int(st * SR)
        t = _t(dur)
        sq = np.sign(np.sin(2 * np.pi * f * t)) * 0.5 + np.sin(2 * np.pi * f * t) * 0.3
        env = np.minimum(1.0, t / 0.005) * np.exp(-5.0 * t)
        end = min(len(buf), i0 + len(t))
        buf[i0:end] += (sq * env)[:end - i0] * 0.55
    return buf


def gen_whoosh():
    dur = 0.32
    t = _t(dur)
    rng = np.random.default_rng(99)
    n = rng.normal(0, 0.8, len(t))
    # 簡易ローパス移動平均風
    k = 12
    n = np.convolve(n, np.ones(k) / k, mode="same")
    env = np.sin(np.pi * t / dur) ** 1.5
    return n * env * 0.85


def gen_bgm_main():
    # BPM 132 の 8小節（32拍）シームレスループ
    bpm = 132.0
    beat = 60.0 / bpm
    step = beat / 4.0  # 16分音符
    total_steps = 128  # 8小節 = 32拍 = 128ステップ (約14.54秒ループ)
    total_sec = total_steps * step
    n_samples = int(round(total_sec * SR))
    buf = np.zeros(n_samples, dtype=np.float64)
    rng = np.random.default_rng(2026)

    # コード進行（C - G - Am - F - C - G - F - G, 1小節16ステップ）
    bass_roots = [130.81, 98.00, 110.00, 87.31, 130.81, 98.00, 87.31, 98.00]
    arp_chords = [
        [261.63, 329.63, 392.00, 523.25],
        [196.00, 246.94, 293.66, 392.00],
        [220.00, 261.63, 329.63, 440.00],
        [174.61, 220.00, 261.63, 349.23],
        [261.63, 329.63, 392.00, 523.25],
        [196.00, 246.94, 293.66, 392.00],
        [174.61, 220.00, 261.63, 349.23],
        [196.00, 246.94, 293.66, 493.88],
    ]

    for s in range(total_steps):
        i0 = int(round(s * step * SR))
        bar = s // 16
        in_bar = s % 16

        # 4つ打ちキック (0, 4, 8, 12)
        if in_bar % 4 == 0:
            kt = _t(0.14)
            kf = 135.0 * np.exp(-28.0 * kt) + 46.0
            kick = np.sin(2 * np.pi * np.cumsum(kf) / SR) * np.exp(-18.0 * kt)
            end = min(n_samples, i0 + len(kick))
            buf[i0:end] += kick[:end - i0] * 0.45

        # 裏拍スネア (4, 12)
        if in_bar in (4, 12):
            st_t = _t(0.12)
            sn = (rng.normal(0, 0.55, len(st_t)) + np.sin(2 * np.pi * 185 * st_t) * 0.35) * np.exp(-26.0 * st_t)
            end = min(n_samples, i0 + len(sn))
            buf[i0:end] += sn[:end - i0] * 0.30

        # 8分裏ハイハット
        if in_bar % 2 == 1:
            ht = _t(0.05)
            hh = (rng.normal(0, 0.4, len(ht)) - np.roll(rng.normal(0, 0.3, len(ht)), 1)) * np.exp(-65.0 * ht)
            end = min(n_samples, i0 + len(hh))
            buf[i0:end] += hh[:end - i0] * 0.16

        # オクターブベース (8分刻み)
        if in_bar % 2 == 0:
            bf = bass_roots[bar] * (2.0 if (in_bar % 4 == 2) else 1.0)
            bt = _t(step * 1.8)
            bs = (np.sin(2 * np.pi * bf * bt) * 0.65
                  + (2.0 * ((bf * bt) % 1.0) - 1.0) * 0.25) * np.exp(-7.0 * bt)
            end = min(n_samples, i0 + len(bs))
            buf[i0:end] += bs[:end - i0] * 0.26

        # 明るいチップチューンアルペジオ (毎16分)
        af = arp_chords[bar][in_bar % 4]
        at = _t(step * 0.92)
        arp = (np.sign(np.sin(2 * np.pi * af * at)) * 0.3 + np.sin(2 * np.pi * af * at) * 0.5) * np.exp(-11.0 * at)
        end = min(n_samples, i0 + len(arp))
        buf[i0:end] += arp[:end - i0] * 0.16

    return np.tanh(buf * 1.05) * 0.72


GENERATORS = {
    "xp_startup": gen_xp_startup,
    "airhorn": gen_airhorn,
    "vine_boom": gen_vine_boom,
    "sad_violin": gen_sad_violin,
    "drumroll": gen_drumroll,
    "record_scratch": gen_record_scratch,
    "alert": gen_alert,
    "objection": gen_objection,
    "you_died": gen_you_died,
    "xp_error": gen_xp_error,
    "bonk": gen_bonk,
    "metal_pipe": gen_metal_pipe,
    "homerun": gen_homerun,
    "undertale": gen_undertale,
    "whoosh": gen_whoosh,
    "bgm_main": gen_bgm_main,
}


def build_all_sfx():
    os.makedirs(SFX_OUT_DIR, exist_ok=True)
    custom_used = 0
    for name, fn in GENERATORS.items():
        custom_path = os.path.join(CUSTOM_SFX_DIR, f"{name}.wav")
        out_path = os.path.join(SFX_OUT_DIR, f"{name}.wav")
        if os.path.exists(custom_path):
            audio = load_custom_wav(custom_path)
            save_wav(out_path, audio)
            custom_used += 1
        else:
            audio = fn()
            save_wav(out_path, audio)
    print(f"OK: {len(GENERATORS)} audio files in {SFX_OUT_DIR} (custom override: {custom_used})")


if __name__ == "__main__":
    build_all_sfx()
