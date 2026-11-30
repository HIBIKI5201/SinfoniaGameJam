# AI エージェント向けのルール（運営リポジトリ）

このリポジトリは、一年次プログラマー向けゲームジャムの運営用である。
参加者に配る Unity プロジェクトは、サブモジュール `SinfoniaGameJam_Unity/` にある。

## 資料の置き場

- 企画書は [Docs/JamPlan.md](Docs/JamPlan.md)。ジャムのルール・日程・評価軸の元はこれ。
- 運営のやることは [Docs/OperationChecklist.md](Docs/OperationChecklist.md)。
- 参加者向けの説明は `SinfoniaGameJam_Unity/README.md` に書く。運営向けの内容（未確定の調整・人の手配など）は参加者向けの資料に書かない。

## 企画書と参加者向け資料を合わせる

- 日程・ルール・評価軸を変えるときは、`Docs/JamPlan.md` と `SinfoniaGameJam_Unity/README.md` の両方を直す。片方だけ直さない。

## サブモジュール

- `SinfoniaGameJam_Unity/` の変更は、先にそのリポジトリでコミット・push してから、このリポジトリでサブモジュールの参照を更新する。
- `SinfoniaGameJam_Unity/` の中で作業するときは、そのフォルダの [AGENTS.md](SinfoniaGameJam_Unity/AGENTS.md) に従う。

## Git

- コミット・push は、ユーザーに頼まれたときだけ行う。
