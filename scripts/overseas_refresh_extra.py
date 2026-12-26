#!/usr/bin/env python3
"""第1686回以降で追加したチーム用の結果を取り直す（results_1686plus/ に保存）。

results/ とは別の場所に置き、1685回までの計算には入らない。overseas_predict_round.py が1686回以降だけ読む。
取得元: football-data.org（2部。キーはプロキシが付ける）、ESPN（カップ戦・オーストリア・ノルウェー。月ごとに取得）。
90分の得点だけを使う。延長・PKに入った試合は、90分の得点が分からないので入れない（football-data は regularTime があれば使う）。
"""
import json
import os
import shutil
import sys
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from overseas_refresh_results import get  # noqa: E402

OUT = 'data/overseas/results_1686plus'
ESPN = 'https://site.api.espn.com/apis/site/v2/sports/soccer'


def months(a, b):
    y, m = divmod(a, 100)
    while y * 100 + m <= b:
        yield y * 100 + m
        y, m = (y, m + 1) if m < 12 else (y + 1, 1)


def save(fname, source, comp, rows):
    if not any(r['finished'] for r in rows):
        raise SystemExit(f'{fname}: 結果が0件。前の保存分を残して止める')
    json.dump({'source': source, 'competition': comp, 'note': '90分の得点。延長・PKの試合は得点なし(null)にして計算に使わない。', 'matches': rows},
              open(f'{OUT}/{fname}', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return fname, len(rows), sum(r['finished'] for r in rows)


def elc(season):
    u = f'https://api.football-data.org/v4/competitions/ELC/matches?season={season}'
    rows = []
    for m in get(u)['matches']:
        s = m.get('score') or {}
        ft = s.get('regularTime') or (s.get('fullTime') if s.get('duration') == 'REGULAR' else None) or {}
        ok = m['status'] == 'FINISHED' and ft.get('home') is not None
        rows.append({'matchID': m['id'], 'kickoffUTC': m['utcDate'], 'home': (m['homeTeam'] or {}).get('name') or '未定', 'away': (m['awayTeam'] or {}).get('name') or '未定',
                     'finished': ok, 'homeGoals': ft.get('home') if ok else None, 'awayGoals': ft.get('away') if ok else None})
    return save(f'ELC_{season}.json', u, 'Championship', rows)


def espn(league, a, b, fname, comp):
    with ThreadPoolExecutor(4) as ex:
        pages = list(ex.map(lambda q: get(f'{ESPN}/{league}/scoreboard?dates={q}&limit=500', compressed=True), months(a, b)))
    rows = {}
    for p in pages:
        for e in p.get('events', []):
            c = e['competitions'][0]
            t = {x['homeAway']: x for x in c['competitors']}
            st = e['status']['type']['name']
            # 延長に入った試合は除く。リーグ杯は12月まで延長が無く、90分で同点ならすぐPK。その得点は90分の引き分けとして使える
            ok = st == 'STATUS_FULL_TIME' or (league == 'eng.league_cup' and st == 'STATUS_FINAL_PEN' and int(e['date'][5:7]) >= 7
                                              and t['home']['score'] == t['away']['score'])
            rows[e['id']] = {'eventID': e['id'], 'kickoffUTC': e['date'], 'status': e['status']['type']['name'], 'home': t['home']['team']['displayName'], 'away': t['away']['team']['displayName'],
                             'finished': ok, 'homeGoals': int(t['home']['score']) if ok else None, 'awayGoals': int(t['away']['score']) if ok else None}
    return save(fname, f'{ESPN}/{league}/scoreboard?dates={a}-{b}', comp, sorted(rows.values(), key=lambda r: r['kickoffUTC']))


def main(past):
    os.makedirs(OUT, exist_ok=True)
    jobs = [lambda: elc(2026), lambda: espn('eng.league_cup', 202608, 202703, 'espn_eng.league_cup_2026.json', 'League Cup'),
            lambda: espn('eng.fa', 202701, 202705, 'espn_eng.fa_2026.json', 'FA Cup') if past == 'fa' else None,
            lambda: espn('aut.1', 202607, 202705, 'espn_aut.1_2026.json', 'Austrian Bundesliga'),
            lambda: espn('uefa.champions_qual', 202607, 202608, 'espn_uefa.champions_qual_2026.json', 'CL予選'),
            lambda: espn('nor.1', 202603, 202612, 'espn_nor.1_2026.json', 'Eliteserien')]
    if past == 'all':  # 昨季分は変わらないので最初の1回だけ
        jobs += [lambda: elc(2025), lambda: espn('eng.league_cup', 202508, 202603, 'espn_eng.league_cup_2025.json', 'League Cup'),
                 lambda: espn('eng.fa', 202601, 202605, 'espn_eng.fa_2025.json', 'FA Cup')]
        shutil.copy('data/overseas/results_past/pl_2025.json', f'{OUT}/pl_2025.json')
    for j in jobs:
        r = j()
        if r:
            print(f'{r[0]:40s} total={r[1]:4d} finished={r[2]:4d}')


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else '')  # 引数: all=昨季も取る / fa=今季FA杯の結果も取る（1/9以降）
