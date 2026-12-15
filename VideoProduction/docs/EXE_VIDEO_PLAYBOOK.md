# 開会式 EXE 編集動画 制作プレイブック（gamejam-opening）

`VideoProduction/projects/gamejam-opening/` で採用している EXE 編集・ミーム動画制作の設計仕様と運用手順です。一般的な手順・数値設計はグローバルスキル `exe-meme-video-craft` にも保存されています。

## 1. ファイル構成

- `VideoProduction/projects/gamejam-opening/`
  - `script.txt`：全 34 カット／42 セリフの台本（字幕の数字は `{アラビア数字|かな読み}` で表記統一）
  - `make_assets.py`：1920x1080・1スライド1メッセージの全 34 カット＆サムネイル生成
  - `build_opening_exe.py`：VOICEVOX `1.28x` 無音カット、実写・ミーム動画カットイン、右向き反転ずんだもん立ち絵、2-pass `loudnorm` (`I=-14.0 LUFS`) MP4 ビルダー
  - `make_audio.py`：SE・BGM 生成＋`custom_sfx/` 優先上書きローダー
  - `project.json`：タイトル・概要・音楽／VOICEVOX クレジット
  - `custom_memes/`・`custom_sfx/`：取得した動画・画像・音源（`VideoProduction/.gitignore` で管理対象外）
- `VideoProduction/output/gamejam-opening/`
  - `gamejam-opening.mp4`・`thumbnail.png`・`credits_niconi_commons.txt`（`.gitignore` 対象）

## 2. ビルド ＆ 検証コマンド

```powershell
# 1. スライド画像とサムネイル生成
python VideoProduction/projects/gamejam-opening/make_assets.py

# 2. プロジェクト・台本・解像度チェック
python VideoProduction/tools/check_project.py gamejam-opening --strict-ascii

# 3. 動画ビルド（※ VOICEVOX エンジン http://127.0.0.1:50021 が起動していること）
python VideoProduction/projects/gamejam-opening/build_opening_exe.py

# 4. 自動テスト・音量チェック
python VideoProduction/tools/test_movie_tools.py
$ffmpeg = python -c "import imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())"
& $ffmpeg -i "VideoProduction/output/gamejam-opening/gamejam-opening.mp4" -af volumedetect -vn -f null NUL
```

## 3. 仕様変更時の同期ルール

日程・会場・ルール・提出仕様を変更する場合は、以下のファイルを必ずセットで更新し、動画も再ビルドする。

1. `Docs/JamPlan.md`（企画書）
2. `Docs/OperationChecklist.md`（運営チェックリスト）
3. `SinfoniaGameJam_Unity/README.md`（参加者向け資料 ※運営メモは書かない）
4. `VideoProduction/projects/gamejam-opening/script.txt`・`make_assets.py`（開会式動画）

## 4. 実装上の固定ポイント

- **立ち絵セーフゾーン**: スライド要素は中央帯 `x: 360..1560`, `y <= 820` 内に収め、左下ずんだもん（左右反転して右向き表示）・右下冥鳴ひまり・下部字幕に重ねない。
- **クロマキー明示**: `explosion.mp4` 等は冒頭白煙で色判定が外れるため `mode="blue"` / `mode="green"` を明示する。
- **音量バランス**: VOICEVOX（`0.17`）・実写/きりたんクリップ（`0.18`）・SE（`0.16`/`0.13`）・BGM（`0.056`/`0.060` + `0.08s` 移動平均ダッキング）・末尾スポンサー枠の魔王魂『シャイニングスター』（`52.95s〜` RMS `0.145`）を合成後、2-pass `loudnorm` で `mean_volume ≈ -13.5 dB`, `max_volume ≈ -0.9 dB` に整える。
