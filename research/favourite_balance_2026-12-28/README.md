# 本命への集中を直す配合（2026-12-28）
リポジトリの一番上で `python3 -B research/favourite_balance_2026-12-28/balance.py <JPN.csv> <espn_j1.json> <欧州CSVのフォルダ>`（numpy・scipy が必要、数秒）。
- `JPN.csv`: `https://football-data.co.uk/new/JPN.csv`、`espn_j1.json`: `research/domestic_final_2026-12-27/fetch_espn_j1.py`、欧州: `https://football-data.co.uk/mmz4281/<2122〜2627>/<E0|D1>.csv` を `<シーズン>_<リーグ>.csv` で保存（www を付けると空になるので `curl -L`）。生データは再配布しない。
- 計算（モデル）が無い初期の91試合は、オッズで代用した。J1のオッズは発売時、欧州は締切前の平均。
- 出力は `result.txt`、結論は `docs/improvement-candidates-ranked-2026-12-23.md` の最後の追記。
