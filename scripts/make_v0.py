#!/usr/bin/env python3
"""発売前の仮予想 v0（Claude）。計算だけの値を保存し、ESPNのオッズがあれば参考として一緒に残す（配合には使わない）。
使い方: python3 scripts/make_v0.py <回> ...　保存は新規のみ（上書きしない）。"""
import datetime as dt, json, os, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import auto_collect as a, make_round_forecast as m

now = dt.datetime.now(dt.timezone.utc)
FX = json.load(open('data/overseas/fixtures_1686_1692.json', encoding='utf-8'))['rounds']
single, bad = m.espn({'Premier League', 'Bundesliga', 'FA Cup', 'UCL'}, now)
clubs = a.club_map()
for rnd in sys.argv[1:]:
    dl = dt.datetime.fromisoformat(FX[rnd]['deadlineJST'])
    assert now < dl, '締切後なので作らない'
    with tempfile.TemporaryDirectory() as t:
        f = os.path.join(t, 'm.json')
        subprocess.run([sys.executable, 'scripts/overseas_predict_round.py', rnd, f], check=True, stdout=subprocess.DEVNULL)
        d = json.load(open(f, encoding='utf-8'))
    n = 0
    for x in d['matches']:
        o = single.get((x['competition'], clubs.get(a.key(x['home_jp'])), clubs.get(a.key(x['away_jp']))))
        x['bookmakerOdds'] = o and {'source': 'ESPN', **o}
        n += bool(o)
    doc = {'round': int(rnd), 'version': 'v0', 'author': 'Claude', 'savedAt': now.isoformat(timespec='seconds'), 'deadlineJST': dl.strftime('%Y-%m-%d %H:%M'),
           'method': '試合結果だけのポアソン計算（投票率・けが・先発は入っていない）。ブックメーカーのオッズは参考の記録だけ', 'oddsStatus': bad or 'ok', 'notes': d['notes'], 'matches': d['matches']}
    json.dump(doc, open(f'data/overseas/predictions/round_{rnd}_Claude_v0.json', 'x', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(rnd, 'オッズあり', n, '/', len(d['matches']))
