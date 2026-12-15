"""gamejam-quickstart 用の Unity 実画面風 UI 図解モック（ss_*.png 8枚）を生成する。

本物のスクリーンショットに差し替えた後、誤って上書きしないようデフォルトでは
既存ファイルをスキップする。再生成したい場合は --force を付けて実行する。

使い方:
    python make_mock_screenshots.py          # 未配置の ss_*.png のみ生成
    python make_mock_screenshots.py --force  # 8枚すべて再生成
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools"))
from slide_kit import COLORS, MARGIN_X, SAFE_Y, SlideDeck, W  # noqa: E402

ASSETS_DIR = os.path.join(HERE, "assets")

# Unity Dark Theme 風の補助色
U_WIN = (42, 45, 52)
U_PANEL = (32, 35, 41)
U_INPUT = (22, 24, 29)
U_SELECT = (44, 93, 135)
U_RED = (235, 87, 87)
U_WARN_BG = (60, 32, 36)
U_OK_BG = (25, 48, 36)
U_BLUE_BG = (28, 42, 62)


def draw_badge(c, x, y, label, bg, fg=(255, 255, 255), size=22, pad_x=16, h=38):
    fnt = c.font(size)
    tw = c.draw.textlength(label, font=fnt)
    bw = int(tw + pad_x * 2)
    c.box((x, y, x + bw, y + h), radius=8, fill=bg, outline=None, width=0)
    c.text((x + pad_x, y + (h - size) // 2 - 2), label, size=size, fill=fg)
    return bw


def build_inspector_before_after(deck, filename):
    c = deck.new_slide("① 実画面イメージ: Inspector 属性の適用前後", filename=filename)
    col_w = 850
    y = 148
    h = SAFE_Y - 18 - y

    # 左: Before
    lx = MARGIN_X
    c.box((lx, y, lx + col_w, y + h), radius=16, fill=U_WIN, outline=COLORS["NG"], width=3)
    c.ctext(lx + col_w / 2, y + 18, "Before: 通常の [SerializeField]", size=34, fill=COLORS["NG"])

    # Inspector 内カード
    iy = y + 76
    c.box((lx + 24, iy, lx + col_w - 24, y + h - 24), radius=12, fill=U_PANEL, outline=COLORS["BORDER"], width=2)
    c.text((lx + 46, iy + 18), "PlayerMove (Script)", size=26, fill=COLORS["INK"])
    c.draw.line((lx + 24, iy + 58, lx + col_w - 24, iy + 58), fill=COLORS["BORDER"], width=2)

    fields_before = [
        ("Next Scene", "InGmae", "← 1文字ミスしてもエラーにならない！", U_RED),
        ("Player Tag", "Playre", "← 手入力なので綴りミスしやすい", U_RED),
        ("Current Score", "1500", "← 実行中も手で書き換えられてしまう", COLORS["PU"]),
    ]
    fy = iy + 84
    for label, val, warn, wcol in fields_before:
        c.text((lx + 48, fy + 10), label, size=25, fill=COLORS["MUTE"])
        c.box((lx + 310, fy, lx + col_w - 50, fy + 48), radius=6, fill=U_INPUT, outline=wcol, width=2)
        c.text((lx + 326, fy + 10), val, size=25, fill=COLORS["INK"])
        c.text((lx + 310, fy + 58), warn, size=22, fill=wcol)
        fy += 135

    # 右: After
    rx = MARGIN_X + col_w + 60
    c.box((rx, y, rx + col_w, y + h), radius=16, fill=U_WIN, outline=COLORS["OK"], width=3)
    c.ctext(rx + col_w / 2, y + 18, "After: Symphony 属性を付与", size=34, fill=COLORS["OK"])

    c.box((rx + 24, iy, rx + col_w - 24, y + h - 24), radius=12, fill=U_PANEL, outline=COLORS["BORDER"], width=2)
    c.text((rx + 46, iy + 18), "PlayerMove (Script)", size=26, fill=COLORS["INK"])
    c.draw.line((rx + 24, iy + 58, rx + col_w - 24, iy + 58), fill=COLORS["BORDER"], width=2)

    # DisplayText メモ
    dy = iy + 74
    c.box((rx + 44, dy, rx + col_w - 44, dy + 68), radius=8, fill=U_BLUE_BG, outline=COLORS["MB"], width=2)
    c.text((rx + 62, dy + 8), "[DisplayText]  次のシーンと対象タグを選択", size=22, fill=COLORS["MB"])
    c.text((rx + 62, dy + 38), "※ チームメンバーが迷わず設定できる説明メモ", size=20, fill=COLORS["INK"])

    # SceneNameSelector (開いたプルダウン表現)
    sy = dy + 86
    c.text((rx + 48, sy + 10), "Next Scene", size=25, fill=COLORS["INK"])
    c.box((rx + 310, sy, rx + col_w - 50, sy + 46), radius=6, fill=U_INPUT, outline=COLORS["OK"], width=2)
    c.text((rx + 326, sy + 9), "InGame", size=25, fill=COLORS["INK"])
    c.text((rx + col_w - 88, sy + 9), "▼", size=22, fill=COLORS["OK"])

    # プルダウンリスト展開
    py = sy + 48
    c.box((rx + 310, py, rx + col_w - 50, py + 122), radius=6, fill=(26, 29, 36), outline=COLORS["OK"], width=2)
    opts = [("  Title", False), ("✓ InGame", True), ("  Result", False)]
    for idx, (opt, active) in enumerate(opts):
        oy = py + 6 + idx * 38
        if active:
            c.draw.rectangle((rx + 314, oy, rx + col_w - 54, oy + 34), fill=U_SELECT)
        c.text((rx + 324, oy + 4), opt, size=23, fill=COLORS["INK"])

    # TagSelector
    ty = py + 140
    c.text((rx + 48, ty + 10), "Player Tag", size=25, fill=COLORS["INK"])
    c.box((rx + 310, ty, rx + col_w - 50, ty + 46), radius=6, fill=U_INPUT, outline=COLORS["OK"], width=2)
    c.text((rx + 326, ty + 9), "Player", size=25, fill=COLORS["INK"])
    c.text((rx + col_w - 88, ty + 9), "▼", size=22, fill=COLORS["OK"])

    # ReadOnly
    ry2 = ty + 72
    c.text((rx + 48, ry2 + 10), "Current Score", size=25, fill=COLORS["MUTE"])
    c.box((rx + 310, ry2, rx + col_w - 50, ry2 + 46), radius=6, fill=(28, 30, 35), outline=COLORS["BORDER"], width=2)
    c.text((rx + 326, ry2 + 9), "1500   (ReadOnly: 閲覧専用)", size=22, fill=COLORS["MUTE"])

    return deck.save(c, filename)


def build_auto_enum_files(deck, filename):
    c = deck.new_slide("② 実画面イメージ: 自動生成 Enum と入力補完", filename=filename)
    y = 148
    h = SAFE_Y - 18 - y

    # 左: Unity Project ウィンドウ (幅 740)
    lw = 740
    c.box((MARGIN_X, y, MARGIN_X + lw, y + h), radius=14, fill=U_WIN, outline=COLORS["BORDER"], width=2)
    c.text((MARGIN_X + 24, y + 18), "Project — 自動生成されるファイル", size=28, fill=COLORS["INK"])
    c.draw.line((MARGIN_X, y + 62, MARGIN_X + lw, y + 62), fill=COLORS["BORDER"], width=2)

    c.text((MARGIN_X + 28, y + 78), "[Folder] Assets/Scripts/SymphonyFramework/", size=24, fill=COLORS["PURPLE"])
    files = [
        ("SceneListEnum.cs", "Build Settings のシーン一覧"),
        ("TagsEnum.cs", "Tag Manager のタグ一覧"),
        ("LayersEnum.cs", "レイヤー一覧"),
        ("AudioGroupTypeEnum.cs", "AudioMixer グループ一覧"),
        ("SymphonyFramework.Enum.asmdef", "自動生成アセンブリ定義"),
    ]
    fy = y + 126
    for fname, desc in files:
        c.box((MARGIN_X + 44, fy, MARGIN_X + lw - 24, fy + 64), radius=8, fill=U_PANEL, outline=COLORS["BORDER"], width=1)
        c.text((MARGIN_X + 64, fy + 8), f"C#  {fname}", size=23, fill=COLORS["TY"])
        c.text((MARGIN_X + 64, fy + 36), desc, size=19, fill=COLORS["MUTE"])
        fy += 74

    # 手動編集NG 警告ボックス
    wy = y + h - 106
    c.box((MARGIN_X + 24, wy, MARGIN_X + lw - 24, y + h - 20), radius=10, fill=U_WARN_BG, outline=COLORS["PU"], width=2)
    c.text((MARGIN_X + 44, wy + 12), "[!] 自動生成ファイルは中身を書き換えないでください", size=23, fill=COLORS["PU"])
    c.text((MARGIN_X + 44, wy + 46), "次に Enum が更新されると上書きされます（使うだけ！）", size=20, fill=COLORS["INK"])

    # 右: IDE 補完ポップアップ (幅 960)
    rx = MARGIN_X + lw + 40
    rw = W - MARGIN_X - rx
    c.box((rx, y, rx + rw, y + h), radius=14, fill=(24, 27, 34), outline=COLORS["PURPLE"], width=2)
    c.text((rx + 24, y + 18), "IDE エディタ — 入力補完がそのまま効く", size=28, fill=COLORS["INK"])
    c.draw.line((rx, y + 62, rx + rw, y + 62), fill=COLORS["BORDER"], width=2)

    # Build Settings 対応表示
    c.box((rx + 24, y + 80, rx + rw - 24, y + 148), radius=10, fill=U_PANEL, outline=COLORS["BORDER"], width=2)
    c.text((rx + 42, y + 90), "Build Settings の登録シーン:", size=21, fill=COLORS["MUTE"])
    c.text((rx + 42, y + 116), "0: Title    |    1: InGame    |    2: Result", size=24, fill=COLORS["OK"])

    # コード＆補完ボックス
    cy = y + 170
    c.code(
        rx + 24,
        cy,
        rw - 48,
        [
            "// 文字列の直書きではなく Enum から選ぶ",
            "string next = SceneListEnum.",
            "SceneManager.LoadScene(SceneListEnum.InGame.ToString());",
        ],
        size=25,
        hl={1, 2},
    )

    # 補完ポップアップ
    py = cy + 165
    c.box((rx + 260, py, rx + 760, py + 178), radius=10, fill=(30, 34, 42), outline=COLORS["MB"], width=3)
    c.text((rx + 280, py + 12), "入力候補（自動生成された Enum）", size=21, fill=COLORS["MB"])
    items = [("Title", False), ("InGame", True), ("Result", False)]
    for idx, (name, sel) in enumerate(items):
        iy2 = py + 48 + idx * 40
        if sel:
            c.draw.rectangle((rx + 266, iy2, rx + 754, iy2 + 36), fill=U_SELECT)
        c.text((rx + 286, iy2 + 5), f"◆ SceneListEnum.{name}", size=24, fill=COLORS["INK"])

    # 下部補足
    c.box((rx + 24, y + h - 98, rx + rw - 24, y + h - 20), radius=10, fill=U_OK_BG, outline=COLORS["OK"], width=2)
    c.text((rx + 44, y + h - 84), "シーン名を変えたり打ち間違えたりしても", size=22, fill=COLORS["INK"])
    c.text((rx + 44, y + h - 52), "エディタが赤い波線ですぐ教えてくれるので安全！", size=22, fill=COLORS["OK"])

    return deck.save(c, filename)


def build_sonority_demo(deck, filename):
    c = deck.new_slide("③ 実画面イメージ: AudioSource 不要の再生＆音量スライダー", filename=filename)
    y = 148
    h = SAFE_Y - 18 - y

    # 左: Hierarchy & Inspector
    lw = 820
    c.box((MARGIN_X, y, MARGIN_X + lw, y + h), radius=14, fill=U_WIN, outline=COLORS["BORDER"], width=2)
    c.text((MARGIN_X + 24, y + 18), "Unity Editor — 音を鳴らす準備", size=28, fill=COLORS["INK"])
    c.draw.line((MARGIN_X, y + 62, MARGIN_X + lw, y + 62), fill=COLORS["BORDER"], width=2)

    # Hierarchy ミニ枠
    c.box((MARGIN_X + 24, y + 82, MARGIN_X + lw - 24, y + 258), radius=10, fill=U_PANEL, outline=COLORS["BORDER"], width=2)
    c.text((MARGIN_X + 42, y + 94), "Hierarchy", size=22, fill=COLORS["MUTE"])
    c.text((MARGIN_X + 60, y + 130), "[Cam] Main Camera", size=24, fill=COLORS["INK"])
    c.draw.rectangle((MARGIN_X + 42, y + 164, MARGIN_X + lw - 42, y + 200), fill=U_SELECT)
    c.text((MARGIN_X + 60, y + 169), "[Obj] SoundController", size=24, fill=COLORS["INK"])
    c.text((MARGIN_X + 60, y + 208), "✓ AudioSource をシーンに置く必要なし！", size=22, fill=COLORS["OK"])

    # Inspector ミニ枠
    iy = y + 276
    c.box((MARGIN_X + 24, iy, MARGIN_X + lw - 24, y + h - 24), radius=10, fill=U_PANEL, outline=COLORS["PURPLE"], width=2)
    c.text((MARGIN_X + 42, iy + 16), "Inspector — SoundController (Script)", size=24, fill=COLORS["INK"])
    c.draw.line((MARGIN_X + 24, iy + 54, MARGIN_X + lw - 24, iy + 54), fill=COLORS["BORDER"], width=2)

    clips = [("Bgm Clip", "[Audio] battle_bgm.wav"), ("Se Clip", "[Audio] shot_se.wav")]
    cy = iy + 76
    for lbl, val in clips:
        c.text((MARGIN_X + 48, cy + 10), lbl, size=24, fill=COLORS["MUTE"])
        c.box((MARGIN_X + 240, cy, MARGIN_X + lw - 48, cy + 48), radius=6, fill=U_INPUT, outline=COLORS["BORDER"], width=2)
        c.text((MARGIN_X + 258, cy + 10), val, size=24, fill=COLORS["ST"])
        cy += 68

    c.box((MARGIN_X + 44, y + h - 116, MARGIN_X + lw - 44, y + h - 40), radius=8, fill=U_OK_BG, outline=COLORS["OK"], width=2)
    c.text((MARGIN_X + 62, y + h - 102), "AudioClip をインスペクターにセットするだけ", size=22, fill=COLORS["OK"])
    c.text((MARGIN_X + 62, y + h - 72), "DontDestroyOnLoad の自作スクリプトも不要です", size=21, fill=COLORS["INK"])

    # 右: Game View オプション画面
    rx = MARGIN_X + lw + 40
    rw = W - MARGIN_X - rx
    c.box((rx, y, rx + rw, y + h), radius=14, fill=(18, 22, 30), outline=COLORS["MB"], width=3)
    c.text((rx + 24, y + 18), "Game View — オプション音量スライダー", size=28, fill=COLORS["INK"])
    c.draw.line((rx, y + 62, rx + rw, y + 62), fill=COLORS["BORDER"], width=2)

    # オプションUI風パネル
    oy = y + 94
    c.box((rx + 42, oy, rx + rw - 42, oy + 320), radius=14, fill=U_PANEL, outline=COLORS["BORDER"], width=2)
    c.ctext(rx + rw / 2, oy + 18, "SOUND SETTINGS", size=30, fill=COLORS["PURPLE"])

    sliders = [
        ("BGM 音量", 0.70, "AudioGroupTypeEnum.BGM"),
        ("SE 音量", 0.85, "AudioGroupTypeEnum.SE"),
    ]
    sy = oy + 82
    bar_x = rx + 210
    bar_w = rw - 380
    for name, val, enum_name in sliders:
        c.text((rx + 66, sy + 2), name, size=26, fill=COLORS["INK"])
        # トラック背景
        c.draw.rounded_rectangle((bar_x, sy + 12, bar_x + bar_w, sy + 26), radius=7, fill=(60, 66, 78))
        fill_w = int(bar_w * val)
        c.draw.rounded_rectangle((bar_x, sy + 12, bar_x + fill_w, sy + 26), radius=7, fill=COLORS["PURPLE"])
        kx = bar_x + fill_w
        c.draw.ellipse((kx - 14, sy + 5, kx + 14, sy + 33), fill=(255, 255, 255), outline=COLORS["PURPLE"], width=3)
        c.text((bar_x + bar_w + 22, sy + 2), f"{val:.2f}", size=26, fill=COLORS["OK"])
        c.text((bar_x, sy + 42), f"→ Sonority.SetVolume(nameof({enum_name}), {val:.2f}f);", size=20, fill=COLORS["MUTE"])
        sy += 110

    # 下部カード
    c.box((rx + 42, y + h - 180, rx + rw - 42, y + h - 26), radius=12, fill=U_BLUE_BG, outline=COLORS["MB"], width=2)
    c.text((rx + 64, y + h - 162), "0.0（無音）〜 1.0（最大）をそのまま渡すだけ", size=26, fill=COLORS["MB"])
    c.text((rx + 64, y + h - 118), "面倒な 20 * Mathf.Log10(vol) のデシベル変換は", size=23, fill=COLORS["INK"])
    c.text((rx + 64, y + h - 82), "Sonority が自動で処理してくれます。", size=23, fill=COLORS["INK"])

    return deck.save(c, filename)


def build_debug_hud(deck, filename):
    c = deck.new_slide("④ 実画面イメージ: Shift + D + P と HUD.AddText", filename=filename)

    # 上半分: Game View + HUD オーバーレイ (Y=142..482)
    gy0, gy1 = 142, 482
    gw = W - MARGIN_X * 2
    c.box((MARGIN_X, gy0, MARGIN_X + gw, gy1), radius=14, fill=(14, 18, 28), outline=COLORS["BORDER"], width=2)

    # シューティング風背景デコレーション（星とプレイヤー機）
    stars = [(560, 210), (720, 380), (920, 190), (1120, 340), (1380, 220), (1540, 410), (1680, 260)]
    for sx, sy in stars:
        c.draw.ellipse((sx - 3, sy - 3, sx + 3, sy + 3), fill=(110, 125, 160))
    # 自機アイコン風三角
    px, py = 960, 360
    c.draw.polygon([(px, py - 28), (px - 22, py + 20), (px + 22, py + 20)], fill=COLORS["MB"])
    c.draw.rectangle((px - 4, py - 68, px + 4, py - 38), fill=COLORS["TEAL"])
    # 敵機アイコン風
    c.draw.polygon([(960, 220), (932, 180), (988, 180)], fill=COLORS["NG"])

    # 左上 HUD オーバーレイ
    c.box((MARGIN_X + 20, gy0 + 18, MARGIN_X + 510, gy0 + 220), radius=10, fill=(10, 14, 20), outline=COLORS["OK"], width=2)
    hud_lines = [
        ("FPS: 60.0  (16.6 ms)", COLORS["OK"]),
        ("Memory: 128 MB", COLORS["OK"]),
        ("Player HP: 80 / 100", COLORS["INK"]),
        ("State: Attack", COLORS["TY"]),
    ]
    hy = gy0 + 32
    for line, col in hud_lines:
        c.text((MARGIN_X + 38, hy), line, size=25, fill=col)
        hy += 44

    c.text((MARGIN_X + 24, gy1 - 44), "Game View（プレイ中にリアルタイム表示）", size=22, fill=COLORS["MUTE"])

    # 右上バッジ群
    draw_badge(c, W - MARGIN_X - 420, gy0 + 22, "Shift + D + P で即表示 / 非表示", COLORS["PURPLE"], size=22, h=42)
    draw_badge(c, W - MARGIN_X - 420, gy0 + 78, "本番ビルドでは自動で無効化（安心）", COLORS["OK"], fg=(13, 17, 23), size=22, h=42)

    # 下半分: 台本「下のコードのように HUD.AddText を使います」に合わせたコード
    cy = 502
    code_w = 1140
    c.code(
        MARGIN_X,
        cy,
        code_w,
        [
            "using SymphonyFramework.Debugger;",
            "private Func<string> _hpProvider;",
            "void OnEnable() {",
            "    _hpProvider = () => $\"Player HP: {_hp} / {_maxHp}\";",
            "    HUD.AddText(_hpProvider);",
            "}",
            "void OnDisable() => HUD.RemoveText(_hpProvider);",
        ],
        size=24,
        hl={3, 4, 6},
    )

    nx = MARGIN_X + code_w + 32
    nw = W - MARGIN_X - nx
    c.box((nx, cy, nx + nw, SAFE_Y - 14), radius=14, fill=U_PANEL, outline=COLORS["PURPLE"], width=2)
    c.text((nx + 24, cy + 20), "そのままコピペでOK", size=28, fill=COLORS["PURPLE"])
    c.wrapped_text(
        nx + 24,
        cy + 68,
        "\"...\" の中身を自分の変数名に変えるだけで毎フレーム更新されます。",
        size=24,
        fill=COLORS["INK"],
        max_w=nw - 48,
    )
    c.wrapped_text(
        nx + 24,
        cy + 178,
        "OnEnable で AddText、OnDisable で RemoveText を必ずセットで書きます。",
        size=24,
        fill=COLORS["OK"],
        max_w=nw - 48,
    )

    return deck.save(c, filename)


def build_partitura_component(deck, filename):
    c = deck.new_slide("⑤ 実画面イメージ: Inspector の Auto Register 設定", filename=filename)
    y = 148
    h = SAFE_Y - 18 - y

    # 左: Hierarchy
    lw = 620
    c.box((MARGIN_X, y, MARGIN_X + lw, y + h), radius=14, fill=U_WIN, outline=COLORS["BORDER"], width=2)
    c.text((MARGIN_X + 24, y + 18), "Hierarchy", size=28, fill=COLORS["INK"])
    c.draw.line((MARGIN_X, y + 62, MARGIN_X + lw, y + 62), fill=COLORS["BORDER"], width=2)

    nodes = [
        ("▼ GameScene", False, 0),
        ("[Cam] Main Camera", False, 1),
        ("[Mgr] ScoreManager", True, 1),
        ("[Obj] Player", False, 1),
        ("[Obj] EnemySpawner", False, 1),
    ]
    ny = y + 88
    for label, sel, indent in nodes:
        if sel:
            c.draw.rectangle((MARGIN_X + 12, ny - 6, MARGIN_X + lw - 12, ny + 42), fill=U_SELECT)
        c.text((MARGIN_X + 30 + indent * 34, ny), label, size=27, fill=COLORS["INK"])
        ny += 58

    c.box((MARGIN_X + 24, y + h - 138, MARGIN_X + lw - 24, y + h - 24), radius=10, fill=U_BLUE_BG, outline=COLORS["MB"], width=2)
    c.wrapped_text(
        MARGIN_X + 42,
        y + h - 122,
        "シーン上の共有したいオブジェクト（ScoreManager など）を選択します。",
        size=23,
        fill=COLORS["INK"],
        max_w=lw - 84,
    )

    # 右: Inspector
    rx = MARGIN_X + lw + 40
    rw = W - MARGIN_X - rx
    c.box((rx, y, rx + rw, y + h), radius=14, fill=U_WIN, outline=COLORS["BORDER"], width=2)
    c.text((rx + 24, y + 18), "Inspector — ScoreManager", size=28, fill=COLORS["INK"])
    c.draw.line((rx, y + 62, rx + rw, y + 62), fill=COLORS["BORDER"], width=2)

    # Script 1
    c.box((rx + 24, y + 84, rx + rw - 24, y + 196), radius=10, fill=U_PANEL, outline=COLORS["BORDER"], width=2)
    c.text((rx + 46, y + 100), "▼ C#  ScoreManager (Script)", size=26, fill=COLORS["INK"])
    c.text((rx + 74, y + 144), "Current Score:  0", size=23, fill=COLORS["MUTE"])

    # Partitura Component
    py = y + 218
    c.box((rx + 24, py, rx + rw - 24, y + h - 24), radius=12, fill=U_PANEL, outline=COLORS["PURPLE"], width=3)
    c.text((rx + 46, py + 18), "▼ Partitura Auto Register (Component)", size=28, fill=COLORS["PURPLE"])
    c.draw.line((rx + 24, py + 62, rx + rw - 24, py + 62), fill=COLORS["BORDER"], width=2)

    c.text((rx + 54, py + 94), "Target Component", size=24, fill=COLORS["MUTE"])
    c.box((rx + 360, py + 84, rx + rw - 54, py + 130), radius=6, fill=U_INPUT, outline=COLORS["BORDER"], width=2)
    c.text((rx + 378, py + 94), "ScoreManager (ScoreManager)", size=23, fill=COLORS["INK"])

    c.text((rx + 54, py + 162), "Lifetime", size=24, fill=COLORS["MUTE"])
    c.box((rx + 360, py + 152, rx + rw - 54, py + 198), radius=6, fill=U_INPUT, outline=COLORS["BORDER"], width=2)
    c.text((rx + 378, py + 162), "Scene", size=24, fill=COLORS["INK"])
    c.text((rx + rw - 92, py + 162), "▼", size=22, fill=COLORS["MUTE"])

    # 赤枠強調: Auto Register
    ay = py + 224
    c.box((rx + 40, ay, rx + rw - 40, ay + 84), radius=10, fill=U_WARN_BG, outline=U_RED, width=4)
    c.text((rx + 64, ay + 24), "Auto Register", size=28, fill=(255, 255, 255))
    # チェックボックス
    cb_x = rx + 360
    c.box((cb_x, ay + 20, cb_x + 42, ay + 62), radius=6, fill=COLORS["OK"], outline=(255, 255, 255), width=2)
    c.text((cb_x + 9, ay + 23), "✓", size=28, fill=(13, 17, 23))
    c.text((cb_x + 62, ay + 26), "← チェックを入れるだけ！", size=26, fill=U_RED)

    c.text((rx + 54, py + 334), "コードを書かなくても、再生と同時に自動で共有ボックスへ登録されます。", size=24, fill=COLORS["OK"])

    return deck.save(c, filename)


def build_admin_partitura(deck, filename):
    c = deck.new_slide("⑦ 管理画面: Symphony Administrator (Partitura パネル)", filename=filename)

    # メニューバー再現 (Y=136..182)
    my = 136
    c.box((MARGIN_X, my, W - MARGIN_X, my + 46), radius=8, fill=U_WIN, outline=COLORS["BORDER"], width=2)
    c.text((MARGIN_X + 24, my + 10), "File    Edit    Assets    GameObject    Component", size=22, fill=COLORS["MUTE"])
    c.draw.rectangle((MARGIN_X + 640, my + 4, MARGIN_X + 760, my + 42), fill=U_SELECT)
    c.text((MARGIN_X + 656, my + 10), "Window", size=22, fill=(255, 255, 255))
    c.text((MARGIN_X + 786, my + 10), "→   SymphonyFramework   →   Symphony Administrator", size=22, fill=COLORS["PURPLE"])

    # メインウィンドウ
    wy = 200
    wh = SAFE_Y - 16 - wy
    c.box((MARGIN_X, wy, W - MARGIN_X, wy + wh), radius=14, fill=U_WIN, outline=COLORS["PURPLE"], width=3)
    c.text((MARGIN_X + 24, wy + 14), "Symphony Administrator", size=26, fill=COLORS["INK"])
    c.draw.line((MARGIN_X, wy + 54, W - MARGIN_X, wy + 54), fill=COLORS["BORDER"], width=2)

    # 左タブ
    tw = 360
    c.draw.line((MARGIN_X + tw, wy + 54, MARGIN_X + tw, wy + wh), fill=COLORS["BORDER"], width=2)
    tabs = [
        ("Partitura", True),
        ("Manuscript", False),
        ("Auto Enum Generator", False),
        ("Sonority", False),
        ("Debug HUD", False),
    ]
    ty = wy + 76
    for tname, active in tabs:
        if active:
            c.box((MARGIN_X + 18, ty, MARGIN_X + tw - 18, ty + 54), radius=8, fill=COLORS["PURPLE"], outline=None, width=0)
            c.text((MARGIN_X + 36, ty + 13), f"▶ {tname}", size=24, fill=(13, 17, 23))
        else:
            c.text((MARGIN_X + 36, ty + 13), f"  {tname}", size=24, fill=COLORS["MUTE"])
        ty += 68

    # 右パネル: Partitura 登録済み一覧
    px = MARGIN_X + tw + 30
    pw = W - MARGIN_X - px - 24
    c.text((px, wy + 74), "Partitura — 現在共有ボックスに登録されている型一覧", size=26, fill=COLORS["INK"])

    rows = [
        ("ScoreManager", "Scene", "Active ✓", COLORS["OK"]),
        ("PlayerController", "Scene", "Active ✓", COLORS["OK"]),
        ("GameStateManager", "Persistent", "Active ✓", COLORS["MB"]),
    ]
    ry = wy + 130
    for cls_name, life, stat, col in rows:
        c.box((px, ry, px + pw, ry + 84), radius=10, fill=U_PANEL, outline=COLORS["BORDER"], width=2)
        c.text((px + 26, ry + 25), cls_name, size=27, fill=COLORS["TY"])
        draw_badge(c, px + 460, ry + 22, f"Lifetime: {life}", U_INPUT, fg=COLORS["INK"], size=21, h=40)
        draw_badge(c, px + pw - 210, ry + 22, stat, U_OK_BG, fg=col, size=21, h=40)
        ry += 102

    # 下部ポイント
    c.box((px, wy + wh - 110, px + pw, wy + wh - 22), radius=10, fill=U_BLUE_BG, outline=COLORS["MB"], width=2)
    c.text((px + 24, wy + wh - 96), "「Partitura.Get<T>() で見つからない！」とエラーが出たときは、", size=23, fill=COLORS["INK"])
    c.text((px + 24, wy + wh - 60), "この一覧を見るだけで登録忘れや型名の勘違いが数秒で分かります。", size=23, fill=COLORS["MB"])

    return deck.save(c, filename)


def build_admin_manuscript(deck, filename):
    c = deck.new_slide("⑦ 管理画面: Manuscript 確認＆Enum 手動再生成", filename=filename)
    y = 148
    h = SAFE_Y - 18 - y
    col_w = 850

    # 左: Manuscript パネル
    lx = MARGIN_X
    c.box((lx, y, lx + col_w, y + h), radius=14, fill=U_WIN, outline=COLORS["PURPLE"], width=3)
    c.text((lx + 24, y + 18), "Symphony Administrator > Manuscript", size=28, fill=COLORS["PURPLE"])
    c.draw.line((lx, y + 62, lx + col_w, y + 62), fill=COLORS["BORDER"], width=2)

    saves = [
        ("HighScoreData", "Loaded ✓", "Best: 1500"),
        ("AudioSettingsData", "Loaded ✓", "BgmVol: 0.70"),
    ]
    sy = y + 86
    for sname, st, preview in saves:
        c.box((lx + 24, sy, lx + col_w - 24, sy + 114), radius=10, fill=U_PANEL, outline=COLORS["BORDER"], width=2)
        c.text((lx + 44, sy + 16), sname, size=27, fill=COLORS["TY"])
        draw_badge(c, lx + col_w - 220, sy + 14, st, U_OK_BG, fg=COLORS["OK"], size=21, h=38)
        c.text((lx + 44, sy + 64), f"現在のキャッシュ値:  {preview}", size=23, fill=COLORS["INK"])
        sy += 134

    # リセット操作強調
    by = sy + 20
    c.box((lx + 24, by, lx + col_w - 24, by + 110), radius=10, fill=U_WARN_BG, outline=U_RED, width=3)
    draw_badge(c, lx + 48, by + 22, "Reload", U_PANEL, fg=COLORS["INK"], size=24, pad_x=28, h=52)
    draw_badge(c, lx + 230, by + 22, "Reset Save Data", U_RED, fg=(255, 255, 255), size=24, pad_x=28, h=52)
    c.text((lx + 530, by + 35), "← 初回起動テストに便利！", size=22, fill=COLORS["INK"])

    c.text((lx + 28, y + h - 54), "セーブデータの読み込み状態確認と初期化がエディタ上から行えます。", size=22, fill=COLORS["MUTE"])

    # 右: Auto Enum Generator パネル
    rx = MARGIN_X + col_w + 60
    c.box((rx, y, rx + col_w, y + h), radius=14, fill=U_WIN, outline=COLORS["OK"], width=3)
    c.text((rx + 24, y + 18), "Symphony Administrator > Auto Enum Generator", size=27, fill=COLORS["OK"])
    c.draw.line((rx, y + 62, rx + col_w, y + 62), fill=COLORS["BORDER"], width=2)

    enums = [
        ("SceneListEnum", "3 items"),
        ("TagsEnum", "8 items"),
        ("LayersEnum", "10 items"),
        ("AudioGroupTypeEnum", "2 items"),
    ]
    ey = y + 86
    for ename, cnt in enums:
        c.box((rx + 24, ey, rx + col_w - 24, ey + 72), radius=10, fill=U_PANEL, outline=COLORS["BORDER"], width=2)
        c.text((rx + 46, ey + 20), ename, size=25, fill=COLORS["INK"])
        c.text((rx + col_w - 300, ey + 20), f"{cnt}  |  Up to date ✓", size=22, fill=COLORS["OK"])
        ey += 88

    ry2 = ey + 26
    c.box((rx + 24, ry2, rx + col_w - 24, ry2 + 106), radius=10, fill=U_OK_BG, outline=COLORS["OK"], width=3)
    draw_badge(c, rx + 42, ry2 + 24, "Regenerate All Enums", COLORS["OK"], fg=(13, 17, 23), size=23, pad_x=22, h=54)
    c.text((rx + 372, ry2 + 37), "← タグ追加後に反映されないとき押す", size=21, fill=COLORS["INK"])

    c.text((rx + 28, y + h - 54), "自動生成が走らない場合も、ボタン一つで手動再生成できます。", size=22, fill=COLORS["MUTE"])

    return deck.save(c, filename)


def build_docs_search(deck, filename):
    c = deck.new_slide("公式ドキュメント: Ctrl + K で 10秒検索", filename=filename)

    # ブラウザ枠
    by0 = 142
    by1 = SAFE_Y - 16
    c.box((MARGIN_X, by0, W - MARGIN_X, by1), radius=14, fill=(18, 22, 29), outline=COLORS["BORDER"], width=2)
    c.text((MARGIN_X + 24, by0 + 16), "[Docs]  https://hibiki5201.github.io/SymphonyFramework/", size=24, fill=COLORS["MB"])
    draw_badge(c, W - MARGIN_X - 240, by0 + 10, "Ctrl + K で検索", COLORS["PURPLE"], fg=(13, 17, 23), size=22, h=40)
    c.draw.line((MARGIN_X, by0 + 58, W - MARGIN_X, by0 + 58), fill=COLORS["BORDER"], width=2)

    # 中央検索モーダル
    mx0, mx1 = MARGIN_X + 180, W - MARGIN_X - 180
    my0, my1 = by0 + 82, by1 - 84
    c.box((mx0, my0, mx1, my1), radius=16, fill=(24, 29, 38), outline=COLORS["PURPLE"], width=4)

    # 検索バー
    c.box((mx0 + 28, my0 + 24, mx1 - 28, my0 + 88), radius=10, fill=U_INPUT, outline=COLORS["MB"], width=2)
    c.text((mx0 + 48, my0 + 39), "[Search]  Sonority", size=30, fill=COLORS["INK"])
    c.text((mx1 - 110, my0 + 42), "[ESC]", size=22, fill=COLORS["MUTE"])

    # 検索結果候補
    results = [
        ("Sonority — 音源と音量の管理", "GetSource / TryGetSource でシーンを跨いで AudioSource を取得…", True),
        ("Sonority.SetVolume(groupName, volume)", "0.0〜1.0 の比率で音量を変更（dB 変換は自動）", False),
        ("レシピ: オプション画面の音量スライダー連携", "そのままコピーして使える C# サンプルコード付き", False),
    ]
    ry = my0 + 110
    for title, desc, sel in results:
        bg = U_SELECT if sel else U_PANEL
        out = COLORS["PURPLE"] if sel else COLORS["BORDER"]
        c.box((mx0 + 28, ry, mx1 - 28, ry + 112), radius=10, fill=bg, outline=out, width=2)
        c.text((mx0 + 50, ry + 16), title, size=27, fill=COLORS["INK"])
        c.text((mx0 + 50, ry + 62), desc, size=22, fill=(220, 226, 236) if sel else COLORS["MUTE"])
        ry += 126

    c.ctext(W / 2, by1 - 54, "「音量」「セーブ」「Sonority」など日本語・英語どちらでも 10秒で検索できます", size=28, fill=COLORS["OK"])

    return deck.save(c, filename)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true", help="既存の ss_*.png を上書き再生成する")
    args = ap.parse_args()

    deck = SlideDeck(
        ASSETS_DIR,
        "Sinfonia Game Jam 向け Symphony Framework 入門",
        accent=COLORS["PURPLE"],
        strict=True,
    )

    builders = [
        ("ss_inspector_before_after.png", build_inspector_before_after),
        ("ss_auto_enum_files.png", build_auto_enum_files),
        ("ss_sonority_demo.png", build_sonority_demo),
        ("ss_debug_hud.png", build_debug_hud),
        ("ss_partitura_component.png", build_partitura_component),
        ("ss_admin_partitura.png", build_admin_partitura),
        ("ss_admin_manuscript.png", build_admin_manuscript),
        ("ss_docs_search.png", build_docs_search),
    ]

    skipped = 0
    for fname, fn in builders:
        out_path = os.path.join(ASSETS_DIR, fname)
        if os.path.exists(out_path) and not args.force:
            print(f"SKIP (exists): {fname}")
            skipped += 1
            continue
        fn(deck, fname)

    if deck.saved_files:
        deck.verify_all()
    print(f"Done: generated={len(deck.saved_files)}, skipped={skipped}")


if __name__ == "__main__":
    main()
