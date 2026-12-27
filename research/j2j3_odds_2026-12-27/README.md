# J2・J3のオッズと、投票の偏りの補正（2026-12-27）
1. FootyStats の `https://footystats.org/japan/j2-league/odds` と `.../j3-league/odds`（今季の全試合の1X2、無料公開）を web_fetch の `full_content` で取る。この環境の curl からは接続不可（ネットワーク設定）。
2. `python3 -I parse_footystats.py <保存されたJSON> <odds.json>` で一覧にする。3. `python3 check.py <odds.json>`（リポジトリの一番上で）。
生データは再配布しないので、ここには置かない。オッズが何時点の値か（締切前か直前か）はページに書かれておらず、未確認。結果は候補一覧の最後の追記。
