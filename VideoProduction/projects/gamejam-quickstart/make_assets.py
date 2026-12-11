"""gamejam-quickstart のスライド素材（12枚）を生成し、実画面スクショ（8枚）の存在を確認する。
使い方: python make_assets.py
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools"))
from slide_kit import SlideDeck, COLORS

ASSETS_DIR = os.path.join(HERE, "assets")
deck = SlideDeck(
    ASSETS_DIR,
    "Sinfonia Game Jam 向け Symphony Framework 入門",
    accent=COLORS["PURPLE"],
)

# 1. タイトル
deck.title_slide(
    "title.png",
    "Symphony Framework 入門",
    "Unity経験6か月向け・即使える6機能＋管理画面",
    series="Sinfonia Game Jam 2026",
)

# 2. 全体像
deck.bullets_slide(
    "overview.png",
    "初期設定は運営が完了済み。使う機能だけ選んでOK",
    [
        ("① Inspector属性", "誤編集防止・タグやシーン名をプルダウン化"),
        ("② AutoEnumGenerator", "シーン・タグ・レイヤー・Audioを自動Enum化"),
        ("③ Sonority", "シーン跨ぎのBGM/SE再生と 0〜1 の音量調整"),
        ("④ Debug HUD", "Shift+D+P でFPS・メモリ・変数を画面表示"),
        ("⑤ Partitura", "チーム開発で安全な「共有ボックス」"),
        ("⑥ Manuscript ＋ 管理画面", "3ステップ保存＆Symphony Administratorで状態確認"),
    ],
    footer="全部覚えなくてOK。担当箇所に合う機能から1つずつ使ってみよう",
)

# 3. Inspector属性 概念
deck.code_slide(
    "attr_concept.png",
    "① Inspector属性: [SerializeField] に1行足すだけ",
    [
        "using SymphonyFramework.Attribute;",
        "using UnityEngine;",
        "",
        "[DisplayText(\"次のシーンと対象タグを選択\")]",
        "[SerializeField, SceneNameSelector] private string _nextScene;",
        "[SerializeField, TagSelector]       private string _playerTag;",
        "[SerializeField, ReadOnly]          private int _currentScore;",
    ],
    notes=[
        ("DisplayText / ReadOnly", "説明メモの表示と、確認用変数の誤編集ガード"),
        ("SceneName / TagSelector", "手入力の文字列をプルダウン選択へ変換"),
    ],
    hl={3, 4, 5, 6},
)

# 5. AutoEnumGenerator 比較
deck.compare_slide(
    "auto_enum_compare.png",
    "② AutoEnumGenerator: 文字列の打ち間違いをゼロに",
    {
        "title": "文字列の直書き（ハマりやすい）",
        "color": COLORS["NG"],
        "lines": [
            "\"InGmae\" と打ち間違えても赤線が出ない",
            "ゲームを動かして初めてエラーに気づく",
            "シーン名を変えたとき修正漏れが起きる",
        ],
    },
    {
        "title": "自動生成Enum（安全・爆速）",
        "color": COLORS["OK"],
        "lines": [
            "Build SettingsやTag変更で自動生成",
            "SceneListEnum. と打つだけで候補が出る",
            "打ち間違いはコンパイル時に赤線で即検知",
        ],
    },
)

# 7. Sonority 概念
deck.compare_slide(
    "sonority_concept.png",
    "③ Sonority: 音と音量の定番トラブルを丸ごと解決",
    {
        "title": "Unity標準で自作すると大変",
        "color": COLORS["NG"],
        "lines": [
            "シーン遷移するとBGMがブツッと切れる",
            "AudioSource管理用Managerを毎回自作",
            "スライダー(0〜1)→デシベル変換が難しい",
        ],
    },
    {
        "title": "Sonority（響き）を使うと",
        "color": COLORS["OK"],
        "lines": [
            "運営設定済みのBGM/SEスピーカーを借りるだけ",
            "シーンを切り替えても音が途切れない",
            "音量は 0(無音)〜1(最大) の小数でそのままOK",
        ],
    },
)

# 8. Sonority コード
deck.code_slide(
    "sonority_code.png",
    "③ Sonority: 覚えるのは GetSource と SetVolume だけ",
    [
        "using SymphonyFramework.Enum;",
        "using SymphonyFramework.SonorityModule;",
        "",
        "// BGMを流す（シーンを跨いでも途切れない）",
        "var bgm = Sonority.GetSource(nameof(AudioGroupTypeEnum.BGM));",
        "bgm.clip = _bgmClip; bgm.Play();",
        "",
        "// 効果音を鳴らす / 音量を変える（0.0〜1.0）",
        "Sonority.GetSource(nameof(AudioGroupTypeEnum.SE)).PlayOneShot(_se);",
        "Sonority.SetVolume(nameof(AudioGroupTypeEnum.BGM), 0.5f);",
    ],
    notes=[
        ("GetSource / TryGetSource", "無いかもしれないグループは例外が出ない TryGetSource"),
        ("SetVolume(name, 0f〜1f)", "UIのSlider値をそのまま渡せる（dB変換は自動）"),
    ],
    hl={4, 8, 9},
)

# 10. Debug HUD 概念
deck.compare_slide(
    "debug_hud_concept.png",
    "④ Debug HUD: Console を汚さずにリアルタイム確認",
    {
        "title": "Update() に Debug.Log を書くと…",
        "color": COLORS["NG"],
        "lines": [
            "毎フレーム出力されてConsoleが流れる",
            "本当に見たいエラーログが埋もれてしまう",
            "本番提出前に消し忘れて重くなる",
        ],
    },
    {
        "title": "Debug HUD を使うと",
        "color": COLORS["OK"],
        "lines": [
            "Shift + D + P 一発でFPSとメモリを表示",
            "HPや現在ステートを画面の隅へ固定表示",
            "本番ビルドでは自動で無効化され消し忘れ安心",
        ],
    },
)

# 12. Partitura 概念
deck.compare_slide(
    "partitura_concept.png",
    "⑤ Partitura: チーム開発で安全な「共有ボックス」",
    {
        "title": "Find / Singleton量産の落とし穴",
        "color": COLORS["NG"],
        "lines": [
            "Inspectorの手動アサインがシーン改変で切れやすい",
            "FindObjectOfType は重く、どれが取れるか曖昧",
            "static Instance が増えると依存関係が迷子になる",
        ],
    },
    {
        "title": "Partitura（総譜＝共有ボックス）",
        "color": COLORS["OK"],
        "lines": [
            "1つの型につき1つを共有ボックスへ預ける",
            "どのシーン・どのクラスからも型指定で取得",
            "登録側と利用側がお互いを知らなくてよい",
        ],
    },
)

# 13. Partitura コード
deck.code_slide(
    "partitura_code.png",
    "⑤ Partitura: 預ける・片付ける・取り出すの3つだけ",
    [
        "using SymphonyFramework.PartituraModule;",
        "",
        "// 預ける側（OnEnable と OnDisable で必ずセット）",
        "void OnEnable()  => Partitura.Register(this, LifetimeEnum.Scene);",
        "void OnDisable() => Partitura.Unregister(this);",
        "",
        "// 取り出す側（必ずあるなら Get、任意なら TryGet）",
        "ScoreManager score = Partitura.Get<ScoreManager>();",
    ],
    notes=[
        ("LifetimeEnum.Scene", "このシーンの間だけ預ける（永続にしたいときは Persistent）"),
        ("コード不要の登録もOK", "次の実画面: Inspector の Auto Register チェックだけで登録可能"),
    ],
    hl={3, 4, 7},
)

# 15. Manuscript 概念
deck.bullets_slide(
    "manuscript_concept.png",
    "⑥ Manuscript: 保存したい変数を「データ箱」にまとめる",
    [
        ("PlayerPrefsの悩み", "変数が増えるたびにキー名管理と型変換が煩雑になる"),
        ("Manuscriptの考え方", "Contentを継承したクラスに保存したい変数を全部まとめる"),
        ("初期設定は不要", "既定のJSON保存が運営テンプレートで準備済み"),
        ("主な使いどころ", "ハイスコア・クリア状況・オプション音量設定の保存"),
    ],
)

# 16. Manuscript コード
deck.code_slide(
    "manuscript_code.png",
    "⑥ Manuscript: 読み込み → 書き換え → 保存の3ステップ",
    [
        "[Serializable]",
        "public sealed class HighScoreData : Content { public int Best; }",
        "",
        "async void SaveHighScore(int score) { // awaitを使うのでasyncを付ける",
        "    var data = await Manuscript.LoadAsync<HighScoreData>(); // 1. 読む",
        "    data.Best = Mathf.Max(data.Best, score);                // 2. 書換",
        "    await Manuscript.SaveAsync<HighScoreData>();            // 3. 保存",
        "}",
    ],
    notes=[
        ("初回は LoadAsync", "データが無くても自動で新規生成される"),
        ("確認は IsLoaded<T>()", "読み込み済みなら Manuscript.Get<T>() で同期取得もOK"),
    ],
    hl={1, 3, 4, 6},
)

# 20. まとめ
deck.table_slide(
    "summary.png",
    "まとめ: 困ったら Administrator と Ctrl+K 検索！",
    ["やりたいこと", "使う機能・画面"],
    [
        ["Inspectorを安全・見やすく", "Inspector属性（ReadOnly / Selector等）"],
        ["文字列の打ち間違い防止", "AutoEnumGenerator（SceneListEnum等）"],
        ["BGM・SE再生と音量調整", "Sonority（GetSource / SetVolume）"],
        ["FPS・変数の画面デバッグ", "Debug HUD（Shift + D + P / AddText）"],
        ["Manager等のシーン跨ぎ共有", "Partitura（Register / Get / Auto Register）"],
        ["ハイスコア・設定の保存", "Manuscript（LoadAsync / SaveAsync）"],
        ["動かないときの原因調査", "Window > SymphonyFramework > Symphony Administrator"],
    ],
    col_ratios=[0.40, 0.60],
    footer="公式ドキュメント（Ctrl+K検索）: https://hibiki5201.github.io/SymphonyFramework/",
)

deck.verify_all()

# 手動撮影する実画面スクショ8枚の存在チェック
REQUIRED_SCREENSHOTS = [
    "ss_inspector_before_after.png",
    "ss_auto_enum_files.png",
    "ss_sonority_demo.png",
    "ss_debug_hud.png",
    "ss_partitura_component.png",
    "ss_admin_partitura.png",
    "ss_admin_manuscript.png",
    "ss_docs_search.png",
]
missing = [f for f in REQUIRED_SCREENSHOTS if not os.path.exists(os.path.join(ASSETS_DIR, f))]
if missing:
    print("[WARN] 未配置の実画面スクショがあります:", ", ".join(missing))
else:
    print("[OK] 実画面スクショ8枚もすべて揃っています")
