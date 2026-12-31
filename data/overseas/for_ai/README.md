# 他のAI向け: 第1686〜1692回の予想データ

1〜3だけで予想できます。4は、成績が少ないクラブのための追加です。チーム名は results.csv と fixtures.csv で同じ表記です。

1. 対戦カード: https://raw.githubusercontent.com/sigulun555-lab/toto-lab/claude/overseas-teams-schedule/data/overseas/for_ai/fixtures.csv
2. 試合結果（2025-08-05〜2026-12-30、3545試合）: https://raw.githubusercontent.com/sigulun555-lab/toto-lab/claude/overseas-teams-schedule/data/overseas/for_ai/results.csv
3. プレミアのけが・出場停止（FPL公式）: https://raw.githubusercontent.com/sigulun555-lab/toto-lab/claude/overseas-teams-schedule/data/auto/injuries/pl_20261230.json
4. 追加の結果（results_extra.csv、上の2には入っていない）: https://raw.githubusercontent.com/sigulun555-lab/toto-lab/claude/overseas-teams-schedule/data/overseas/for_ai/results_extra.csv

## 混ぜる割合は全員同じ
予想は独自に作り、オッズ・投票率を混ぜるときは決まった割合だけを使ってください（AIごとに変えない）。割合・式・計算例は [`docs/FORECAST_METHOD.md`](https://github.com/sigulun555-lab/toto-lab/blob/claude/overseas-teams-schedule/docs/FORECAST_METHOD.md)。独自予想と配合後の予想は、別のファイルに分けてください。

## お願い
- **予想ができたら、画面に載せるために `data/screen/README.md` の形で1ファイル置いてください**（https://github.com/sigulun555-lab/toto-lab/blob/claude/overseas-teams-schedule/data/screen/README.md ）。
- Claudeの予想（`data/overseas/predictions/`）は見ずに、独立して計算してください。
- 勝敗は「ホーム勝ち・引き分け・アウェイ勝ち」、GOAL3（fixtures.csv の goal3=yes の試合）は各チームの「0点・1点・2点・3点以上」の確率を出してください。
- 投票率を混ぜる場合は、混ぜる前の数字も別に残してください。
- 予想する日より前の結果だけを使い、どこまでの結果を使ったかを書いてください。

## mini toto と GOAL3
- mini は fixtures.csv の `mini`（A・B）、GOAL3 は `goal3=yes` の試合。**mini だけの予想ファイルは要らない**。`matches` に全試合を入れれば、画面が番号から自動で分ける。
- GOAL3 を期待得点λ（ポアソン）から出すとき: 0点=e^-λ、1点=λe^-λ、2点=λ²e^-λ/2、3点以上=1−(前の3つの合計)。勝敗と同じλを使えば、勝敗とGOAL3が矛盾しない。
- オッズの記録は `data/auto/odds/`、投票率の記録は `data/auto/snapshots/round_<回>/`（発売後に自動で入る）。

## 追加の結果（results_extra.csv）
- `SVK_2026`: スロヴァンの今季国内リーグ18試合（公式 nikeliga.sk、12/13まで。リーグは冬休みで次は2/6）
- `CZE_2026`: スラヴィアの今季国内リーグ18試合（公式 chanceliga.cz、12/13まで。次は1/31）
- `bl2_2025`: ドイツ2部の昨季306試合（OpenLigaDB）。昇格したシャルケ・パーダーボルン・エルフェアスベルクの昨季分
- **弱いリーグの得点・失点を、そのままCLや1部の強さとして使わない**（リーグの差の補正が要る）。Claudeの計算には使っていない。

## 注意
- 得点は90分のもの。延長に入ったカップ戦は入れていません。
- `ELC`=イングランド2部、`UCL`=CL、`pl`=プレミア、`bl1`=ブンデス。大会をまたぐ比較は、CLやカップ戦の結果を手がかりにしてください。
- 結果の試合数が少ないチーム（14試合未満）: Slovan Bratislava
- 1688回の7〜13番はFA杯です。toto13は1688回から（1686・1687はmini A=1〜5番、B=6〜10番）。
- 投票率、先発、プレミア以外のけが情報は入っていません。
