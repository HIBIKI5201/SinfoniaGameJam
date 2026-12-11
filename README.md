# Sinfonia GameJam 2026 Winter（運営）

Sinfonia Studio 有志が主催する、一年次プログラマー向けゲームジャムの **運営用リポジトリ** です。
参加者向けの情報（ルール・スケジュール・セットアップ・提出方法）は、Unity プロジェクト側の [SinfoniaGameJam_Unity の README](SinfoniaGameJam_Unity/README.md) に書いています。

| 項目 | 内容 |
| --- | --- |
| 期間 | 12/14（月）〜 12/19（土） |
| 対象 | 一年次プログラマー専攻（3・4年制） |
| 規模 | 10〜25人、1チーム4〜5人、3〜5チーム |
| ジャンル | スクロールシューティング |
| 環境 | Unity 6000.3.28f1 / URP / Input System / Windows exe |

## 資料

| 資料 | 中身 |
| --- | --- |
| [Docs/JamPlan.md](Docs/JamPlan.md) | 企画書（動機・目的・方針・スケジュール・評価軸） |
| [Docs/OperationChecklist.md](Docs/OperationChecklist.md) | 運営がやることのチェックリスト（日付順） |
| [SinfoniaGameJam_Unity/](SinfoniaGameJam_Unity/) | 参加者に配る Unity プロジェクトのテンプレート（サブモジュール） |

## 構成

```
SinfoniaGameJam/                 運営用（このリポジトリ）
├─ Docs/                         企画書・運営チェックリスト
├─ Setup.bat                     クローン後のセットアップ
├─ Tools/                        セットアップのスクリプト
└─ SinfoniaGameJam_Unity/        参加者向けテンプレート（サブモジュール）
   ├─ README.md                  参加者向けのルール・手順
   ├─ AGENTS.md                  参加者の AI エージェント向けルール
   ├─ Setup.bat                  参加者のセットアップ
   └─ Assets/ Packages/ ...      Unity プロジェクト
```

各チームの代表が `SinfoniaGameJam_Unity` を **フォーク** して、チームのリポジトリにします（手順と注意は [運営チェックリスト](Docs/OperationChecklist.md#github)）。
運営用のこのリポジトリは参加者に配りません。

## セットアップ（運営メンバー）

```powershell
git clone --recurse-submodules https://github.com/HIBIKI5201/SinfoniaGameJam.git
```

クローンしたら、リポジトリ直下の `Setup.bat` をダブルクリックします。
サブモジュールの取得と Git の設定を行い、続けて Unity プロジェクト側のセットアップ（Unity のバージョン確認など）を実行します。

## テンプレートを直すとき

1. `SinfoniaGameJam_Unity/` で変更をコミットし、push する。
2. このリポジトリで `SinfoniaGameJam_Unity` の参照（サブモジュールのコミット）を更新してコミットし、push する。

サブモジュールを先に push してください。逆にすると、GitHub 上に無いコミットを参照してしまいます。

チームがフォークした後にテンプレートを直した場合、チームのリポジトリには自動では反映されません。
各チームに、GitHub のリポジトリページの「Sync fork」で取り込むよう Discord で案内してください。
チームが同じファイルを編集していると衝突するので、ジャム中の変更は最小限にします。

## 開発環境について

テンプレートの構成は [SymphonyKillChord](https://github.com/HIBIKI5201/SymphonyKillChord) の開発環境を参考に、一年次の短期開発向けに絞ったものです。

| SymphonyKillChord | このジャム |
| --- | --- |
| `Setup.bat` でサブモジュール・git 設定・Unity を確認 | 同じ形。サブモジュールは無く、git 設定と Unity の確認だけ |
| `AGENTS.md` / `CLAUDE.md` で AI エージェントのルールを共有 | 同じ形。「コーディングと資料作成だけ」のジャムのルールを書く |
| Unity CLI + `com.unity.pipeline` でエージェントが Unity を操作 | 同じ（`com.unity.pipeline` を最初から入れている） |
| PR・Issue テンプレート | 項目を減らした簡易版 |
| UniTask・LitMotion などの外部ライブラリ | Symphony Framework のみ導入・初期設定済み。その他の外部ライブラリは入れない（Unity Registry のパッケージだけ。初期設定でつまずかないため） |
| feature → master → develop のブランチ運用 | `feature/作業名` → `main` だけ |
| 1つのリポジトリで開発 | チームごとにテンプレートをフォークして開発 |
