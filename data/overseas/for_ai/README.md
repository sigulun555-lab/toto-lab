# 他のAI向け: 第1686〜1692回の予想データ

この3つだけで予想できます。チーム名は results.csv と fixtures.csv で同じ表記です。

1. 対戦カード: https://raw.githubusercontent.com/sigulun555-lab/toto-lab/claude/overseas-teams-schedule/data/overseas/for_ai/fixtures.csv
2. 試合結果（2025-08-05〜2026-12-29、3537試合）: https://raw.githubusercontent.com/sigulun555-lab/toto-lab/claude/overseas-teams-schedule/data/overseas/for_ai/results.csv
3. プレミアのけが・出場停止（FPL公式）: https://raw.githubusercontent.com/sigulun555-lab/toto-lab/claude/overseas-teams-schedule/data/overseas/injuries/pl_fpl_all20_20261226.json

## 混ぜる割合は全員同じ
予想は独自に作り、オッズ・投票率を混ぜるときは決まった割合だけを使ってください（AIごとに変えない）。割合・式・計算例は [`docs/FORECAST_METHOD.md`](https://github.com/sigulun555-lab/toto-lab/blob/claude/overseas-teams-schedule/docs/FORECAST_METHOD.md)。独自予想と配合後の予想は、別のファイルに分けてください。

## お願い
- **予想ができたら、画面に載せるために `data/screen/README.md` の形で1ファイル置いてください**（https://github.com/sigulun555-lab/toto-lab/blob/claude/overseas-teams-schedule/data/screen/README.md ）。
- Claudeの予想（`data/overseas/predictions/`）は見ずに、独立して計算してください。
- 勝敗は「ホーム勝ち・引き分け・アウェイ勝ち」、GOAL3（fixtures.csv の goal3=yes の試合）は各チームの「0点・1点・2点・3点以上」の確率を出してください。
- 投票率を混ぜる場合は、混ぜる前の数字も別に残してください。
- 予想する日より前の結果だけを使い、どこまでの結果を使ったかを書いてください。

## 注意
- 得点は90分のもの。延長に入ったカップ戦は入れていません。
- `ELC`=イングランド2部、`UCL`=CL、`pl`=プレミア、`bl1`=ブンデス。大会をまたぐ比較は、CLやカップ戦の結果を手がかりにしてください。
- 結果の試合数が少ないチーム（14試合未満）: Slovan Bratislava
- 1688回の7〜13番はFA杯です。toto13は1688回から（1686・1687はmini A=1〜5番、B=6〜10番）。
- 投票率、先発、プレミア以外のけが情報は入っていません。
