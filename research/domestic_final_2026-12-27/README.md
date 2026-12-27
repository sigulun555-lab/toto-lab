# 国内（J1〜J3）の勝敗の作り方を比べる（2026-12-27）
リポジトリの一番上で実行。numpy・scipy が必要。生データ（オッズ）は再配布しないので、ここには置かない。
1. `https://football-data.co.uk/new/JPN.csv` を `<JPN.csv>` に保存
2. `fetch_espn_j1.py <espn.json>`（J1の発売時・締切オッズ。PK戦になった試合も含める。除くと引き分けが抜けて結果がゆがむ）
3. `j1_odds.py <JPN.csv> <espn.json>`（J1のオッズ×投票。主な結果）、`combos.py <JPN.csv>`（J1〜J3の計算×補正した票）、`goals_level.py <JPN.csv>`（得点水準）
