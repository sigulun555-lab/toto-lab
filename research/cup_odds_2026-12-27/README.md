# CL・FA杯で、オッズと本番の計算を比べる（2026-12-27）
リポジトリの一番上で実行する。`<W>` は作業フォルダ（生データは再配布しないので、ここには置かない）。numpy・scipy が必要。
1. `python3 research/cup_odds_2026-12-27/fetch_cup.py <W>/cup`（ESPN公開データ。先に `<W>/cup` を作る）
2. `python3 research/cup_odds_2026-12-27/fetch_draftkings.py <W>`（発売時と締切のオッズ）
3. `<W>/fa/lg/<2021〜2526>_<E0|E1>.csv` に football-data.co.uk のCSVを置き、空の `<W>/fa/cup/` を作る
4. `cl_test.py <W>/cup [ext]`（CL）、`vote_test.py <W>`（totoに入ったCL47試合）、`fa_test.py <W>`（FA杯）

注意: ESPNの「Bet 365」（ID 2000）と「Live Odds」は試合中・終了後の値。混ぜると答えを見た計算になるので除く。延長・PKの試合は90分の得点で採点。
