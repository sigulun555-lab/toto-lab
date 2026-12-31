# Round 1668 toto13 official result source audit

- Product: **toto13 only** (13 fixtures, match numbers 1–13)
- Round: 1668
- Retrieved checkpoint: 2026-12-03T00:36:16+09:00
- Source card: https://store.toto-dream.com/dcs/subos/screen/pi09/spin003/PGSPIN00301InitVoteRate.form?commodityId=01&holdCntId=1668
- New result file: `results/round_1668_toto13.jsonl`
- Existing `results/round_1668.jsonl` is preserved unchanged.

## Product separation finding

The existing three rows in `results/round_1668.jsonl` are:
1. Fagiano Okayama–FC Tokyo
2. Vissel Kobe–Nagoya Grampus
3. Kashiwa Reysol–Urawa Reds

Those are the three **totoGOAL3** match numbers 1–3 (the corresponding toto13 card positions are 1, 3, and 5). They are not toto13 match numbers 1–3. The separate GOAL3 prediction log has 42 team-side rows for its three matches. Do not use the old three-row file as a toto13 result set.

The 13-match toto13 prediction file `predictions/round_1668_ChatGPT_shared_score_v1.jsonl` contains 13 rows. No separate toto13 result file was present in main; `results/pending_single_source` contained only rounds 1658, 1660, and 1661.

## Verified toto13 final scores

| toto13 match | Fixture | Final | Official source |
|---:|---|---:|---|
| 1 | ファジアーノ岡山 vs ＦＣ東京 | 0-4 | [J.League](https://www.jleague.jp/match/j1/2026/103109/lineup/) |
| 2 | 水戸ホーリーホック vs サンフレッチェ広島 | 0-3 | [J.League](https://www.jleague.jp/match/j1/2026/103107/) |
| 3 | ヴィッセル神戸 vs 名古屋グランパス | 3-1 | [J.League](https://www.jleague.jp/match/j1/2026/103113/) |
| 4 | 鹿島アントラーズ vs セレッソ大阪 | 4-1 | [J.League](https://www.jleague.jp/match/j1/2026/103110/) |
| 5 | 柏レイソル vs 浦和レッズ | 4-0 | [J.League](https://www.jleague.jp/match/j1/2026/103111/) |
| 6 | 京都サンガF.C. vs 清水エスパルス | 2-0 | [J.League](https://www.jleague.jp/match/j1/2026/103112/) |
| 7 | ジェフユナイテッド千葉 vs アビスパ福岡 | 3-0 | [J.League](https://www.jleague.jp/match/j1/2026/110102/) |
| 8 | Ｖ・ファーレン長崎 vs 東京ヴェルディ | 1-2 | [J.League](https://www.jleague.jp/match/j1/2026/110103/) |
| 9 | ＦＣ町田ゼルビア vs ガンバ大阪 | 0-0 | [J.League](https://www.jleague.jp/match/j1/2026/110109/) |
| 10 | 横浜Ｆ・マリノス vs 川崎フロンターレ | 4-2 | [J.League](https://www.jleague.jp/match/j1/2026/110101/) |
| 11 | ベガルタ仙台 vs ＲＢ大宮アルディージャ | 1-2 | [J.League](https://www.jleague.jp/match/j2/2026/103116/) |
| 12 | アルビレックス新潟 vs カターレ富山 | 2-3 | [J.League](https://www.jleague.jp/match/j2/2026/103119/) |
| 13 | テゲバジャーロ宮崎 vs 大分トリニータ | 2-0 | [J.League](https://www.jleague.jp/match/j2/2026/103122/) |

All 13 records include the official match URL and retrieval checkpoint. The official pages do not expose a publication timestamp or exact final-whistle time, so `sourcePublishedAt` and `finishedAt` remain null. No historical prediction timestamp was changed and no prediction was regenerated.

## Validation

- 13 rows; match numbers exactly 1–13; unique match numbers.
- Every row has `product=toto13`, `round=1668`, an official `jleague.jp` source URL, and a final score.
- `totoOutcome` is derived deterministically from the final score (home win `1`, draw `0`, away win `2`).
- The existing GOAL3 result file and all prediction logs are unchanged.
- No main write, merge, market-weight change, or shadow-artifact change is included.
