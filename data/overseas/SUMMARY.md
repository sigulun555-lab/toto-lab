# 海外チーム 予想用データ まとめ（他のAI共有用）

作成: 2026-12-06 / ブランチ: claude/overseas-teams-schedule
※ 予想モデルや本番の重みは含みません。データの参照用です。
※ APIキーはリポジトリに入れていません（規約上、リポジトリに保存禁止）。

## 0. データの場所（すべて `data/overseas/` の中）— 最初にここを見る

他のAIは、別のブランチやフォルダを見に行けません。そのため、使うデータはすべてこのフォルダの中に置いています。
（ブランチ: `claude/overseas-teams-schedule`）

| 内容 | パス（`data/overseas/` から） |
|---|---|
| 1678回の対象試合・日程 | `fixtures_overseas.json`, `schedule_upcoming.json`, `teams_overseas.json` |
| 1678回の公式投票率（毎時17分の保存） | `market/round_1678/`（最新は下の更新履歴を参照）、手動の取得 `market/round_1678_official_vote_20261206T1402Z.json` |
| 試合結果（大会別） | `results/` |
| 順位表 | `standings/` |
| 負傷・出場停止（プレミア5クラブのみ） | `injuries/` |
| 暫定の予想モデルと当てはまりの確認 | `predictions/`（スクリプトは `scripts/` ） |
| 1676回の結果（楽天totoの速報値・単一ソース） | `round_1676_results_and_predictions/results_round_1676_single_source.jsonl` |
| 1676回のClaudeの予想（締切前の記録） | `round_1676_results_and_predictions/predictions_round_1676_Claude*.jsonl` |

更新履歴
- 2026-12-08 17:00 JST（v2）: 公式投票率（17:00表示）`market/round_1678_v2_20261208T080044Z.json`。プレミア5クラブの負傷 `injuries/pl_fpl_5clubs_20261208_v2.json` と、12/6からの差分 `injuries/pl_fpl_changes_20261206_to_20261208.json`（変更はマンチェスター・ユナイテッドのみ）。休養日数の訂正版 `predictions/rest_days_1678_v1_corrected.json`（初版は部分一致の誤りあり）。Claude v1 の追加項目 `predictions/round_1678_Claude_v1_extra_items.json`（定義書：docs/prediction-data-items-spec-2026-12-08.md、バリュー差分の正式定義＝モデル単独−市場）。他クラブの負傷は未確認。
- 2026-12-07 22:30 JST 頃（v1）: v1用の公式投票率 `market/round_1678_v1_20261207T130121Z.json`（表示 22:01 JST、13試合、検証OK）。試合結果を最新に取り直し（`scripts/overseas_refresh_results.py`）。連戦・休養日数を計算し直し `predictions/rest_days_1678_v1.json`（前回の連戦の数字は、チーム名の一致が緩く、マンチェスター・シティとマンUの試合数を多く数えていたため、訂正）。Claude v1 の予想 `predictions/round_1678_Claude_v1.json`（モデルの確率と、v1の市場との比較）。
- 2026-12-07 19:00 JST 頃: 1678回の投票率 12件を `market/round_1678/` にコピー（最新 20261207T091802Z）。
- 毎時17分の保存は、元のブランチ（`claude/market-snapshots`）に入ります。v1（12/7 22:00）・v2（12/8 17:30）の前後に、このフォルダへコピーし直します。

予定（第1678回・CL、締切 12/8（火）19:00 JST）
- v1: 12/7（月）22:00 JST（前日）に公式投票率を取る
- v2: 12/8（火）17:30 JST（締切の90分前）に公式投票率を取る
- 最終予想は、v2 の後（19:00 の前）に、全データがそろってから出す。

役割（共同研究）
- データ集めは Claude、予想モデルは全てのAI。
- 負傷・出場停止は、無料で取れるのはプレミア5クラブだけ。有料APIは使わない方針。

## 1. 対象（1678回 toto13・CL 13試合）
- 対象試合: `fixtures_overseas.json`（1678回の13試合）
- 日程・販売: `schedule_upcoming.json`
- チーム一覧（54クラブ）: `teams_overseas.json`

## 2. 公式の投票率（市場データ）
- `market/round_1678_official_vote_20261206T1402Z.json`
- 表示時刻 2026-12-06 23:02 JST（取得 14:02 UTC）、13試合、検証OK（各試合の合計100%）
- 締切前に再取得が必要（予想には締切直前の値を使う）

## 3. 試合結果（得点は90分または試合終了時）
| ファイル | 大会 | 完了試合 | 出典 |
|---|---|---|---|
| results/bl1_2026.json | ブンデス 2026/27 | 105 | OpenLigaDB |
| results/bl1_2025.json | ブンデス 2025/26 | 306 | OpenLigaDB |
| results/pl_2026.json | プレミア 2026/27 | 130 | OpenLigaDB |
| results/ucl_2026.json | CL 2026/27 | 90 | OpenLigaDB |
| results/ucl_2025.json | CL 2025/26 | 189 | OpenLigaDB |
| results/ERE_2026.json | エールディビジ 2026 | 52 | OpenLigaDB |
| results/football-data_SA_2026.json | セリエA 2026 | 135 | football-data.org（キー） |
| results/football-data_PD_2026.json | ラ・リーガ 2026 | 146 | football-data.org（キー） |
| results/football-data_FL1_2026.json | リーグ・アン 2026 | 114 | football-data.org（キー） |
| results/football-data_PPL_2026.json | プリメイラ 2026 | 111 | football-data.org（キー） |
| results/espn_bel.1_Club_Brugge.json | ブルッヘ（ベルギー） | 13 | ESPN（非公式） |
| results/espn_nor.1_Viking_FK.json | ヴィーキング（ノルウェー） | 29 | ESPN（非公式） |
| results/espn_uefa.champions_Slavia_Prague_CL.json | スラヴィア CLのみ | 5 | ESPN（非公式） |

## 4. 順位表（standings/）
PL・BL1・SA・PD・FL1・PPL・DED・CL の現在の順位（football-data.org）

## 5. チームのカバー状況
- 54クラブ中 **53クラブ** に国内リーグの成績があります。
- **スラヴィア（チェコ）** は国内リーグが取れていません（CLの5試合のみ）。

## 6. 数字の確認（照合）
- 各ファイルの件数は、保存ファイルを読み直して確認済み（報告の数字と一致）。
- バイエルンのCL 5試合を、OpenLigaDB と ESPN で照合 → 得点の不一致 0件。

## 7. 予想に必要なデータと、今の状況
| データ | 状況 |
|---|---|
| 公式の投票率（市場） | 1678回を取得済み（締切前に再取得） |
| 試合結果（過去） | 上記の表のとおり。53/54クラブ |
| 順位表 | 取得済み（standings/） |
| 負傷・出場停止 | **プレミア5クラブのみ取得済み**（`injuries/pl_fpl_5clubs_20261206.json`、Fantasy Premier League）。他リーグは未取得。ESPNのロースターは全選手「active」で負傷欄が空のため使えない。無料でリーグ横断の負傷データは見つからず（有料APIはTheStatsAPIなど月額約50ドル） |
| スタメン（先発） | 未取得（締切直前にしか出ない） |
| 試合間の日程（連戦・休養日数） | 結果の日付から計算可能（未計算） |
| xG（期待得点） | 未取得（今の情報源では見つからず） |
| スラヴィアの国内リーグ成績 | **今の情報源では取得不可**（football-data=無料枠外、OpenLigaDB=収録なし、ESPN=試合が出ない。何度も探さない） |

## 8. 注意
- ESPN は非公式の公開データです。数字は必要に応じて確認してください。
- football-data.org のデータを公開する場合、規約上「Football data provided by the Football-Data.org API」の表示が必要です。
- OpenLigaDB の表記は英語・ドイツ語が混ざっています。`teams_overseas.json` の英語名と突き合わせが必要です。
