# CL・FA杯のGOAL3: オッズから出した得点 対 本番の計算（2026-12-28）
リポジトリの一番上で実行（numpy・scipy）。`<W>` は作業フォルダ（生データは置かない）。
1. `mkdir -p <W>/cup <W>/fa/lg <W>/fa/cup`、`python3 research/cup_goal3_2026-12-28/fetch.py <W>/cup`
2. `<W>/fa/lg/<2021|2122|…|2526>_<E0|E1>.csv` に football-data.co.uk のCSVを置く
3. `cl.py <W>`、`fa.py <W>`。結果は `result.txt`
オッズは締切値の各社平均。得点は90分。投票率と混ぜた形は、totoに入ったCL 30枠しか無く、判断できない。
