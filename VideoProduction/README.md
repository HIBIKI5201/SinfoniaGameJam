# VideoProduction（Sinfonia Game Jam 解説動画）

Sinfonia Game Jam 向けの解説動画（冥鳴ひまり単独ナレーション）を台本から生成するための一式です。

## 流れ

```powershell
python VideoProduction/tools/export_tachie.py                      # 初回のみ（assets/himari/冥鳴ひまり.psd から表情 PNG を生成）
python VideoProduction/projects/gamejam-quickstart/make_assets.py # スライド画像を生成
python VideoProduction/tools/check_project.py gamejam-quickstart   # 事前チェック
python VideoProduction/tools/build.py gamejam-quickstart           # 音声合成→MP4 書き出し（VOICEVOX エンジンを起動しておく）
python VideoProduction/tools/build.py gamejam-quickstart --ymmp    # YMM4 で手直しする場合
```

- 出力先は `VideoProduction/output/gamejam-quickstart/` です。
- 冥鳴ひまりは VOICEVOX のスタイル ID `14` を使用します。

## 台本（`projects/<名前>/script.txt`）

`冥鳴ひまり: セリフ`、`[画像: x.png]`、`[表情: normal|smile|explain|good|think|peace]`、`[間: 秒]`、`{表示|読み}` の書式で記述します。

## 注意

- `assets/`（立ち絵・配布元規約により再配布禁止）、`**/custom_memes/`、`**/custom_sfx/` および `output/`（生成された音声・MP4・`.ymmp`）は `.gitignore` により Git の管理対象外です。
- 動画を公開・共有する際は、説明欄に「`VOICEVOX:冥鳴ひまり`」および公式ドキュメント URL（`https://hibiki5201.github.io/SymphonyFramework/`）を記載してください。

## 開会式・EXE 編集動画（`gamejam-opening`）

```powershell
python VideoProduction/projects/gamejam-opening/make_assets.py
python VideoProduction/tools/check_project.py gamejam-opening --strict-ascii
python VideoProduction/projects/gamejam-opening/build_opening_exe.py
python VideoProduction/tools/test_movie_tools.py
```

- 細分化レイアウト・実写/ミーム動画カットイン・立ち絵反転・2-pass `loudnorm` 音量調整・検証手順の詳細は [docs/EXE_VIDEO_PLAYBOOK.md](docs/EXE_VIDEO_PLAYBOOK.md) を参照してください。
