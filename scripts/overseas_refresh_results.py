#!/usr/bin/env python3
"""海外の試合結果を、最新の状態に取り直す（v1・v2の前に1回ずつ使う）。

取得元: OpenLigaDB（キー不要）、football-data.org（APIキーは環境の設定にあり、プロキシが付ける）、ESPN（キー不要）。
出力: data/overseas/results/ 配下の同名ファイルを上書き（取得し直した最新版）。
"""
import json
import subprocess
import sys

OUT = 'data/overseas/results'


def get(url, compressed=False):
    cmd = ['curl', '-s', '-m', '90']
    if compressed:
        cmd.append('--compressed')
    cmd.append(url)
    r = subprocess.run(cmd, capture_output=True)
    return json.loads(r.stdout.decode('utf-8'))


def corrected(fname, rows):
    fix = {c['matchID']: c for c in json.load(open('data/overseas/results_corrections.json', encoding='utf-8'))['corrections'] if c['file'] == fname}
    for r in rows:
        c = fix.get(r['matchID'])
        if c and (r['home'], r['away']) == (c['home'], c['away']):
            r.update(finished=True, homeGoals=c['homeGoals'], awayGoals=c['awayGoals'])
    return rows


def openliga(code, season, fname, label):
    d = get(f'https://api.openligadb.de/getmatchdata/{code}/{season}')
    rows = []
    for m in d:
        res = [x for x in m.get('matchResults') or [] if x.get('resultTypeKind') == 'After90Minutes']
        fin = bool(m.get('matchIsFinished'))
        hg = ag = None
        if fin and res:
            r = sorted(res, key=lambda x: x.get('resultOrderID', 0))[-1]
            hg, ag = r.get('pointsTeam1'), r.get('pointsTeam2')
        rows.append({'matchID': m['matchID'], 'kickoffUTC': m.get('matchDateTimeUTC'), 'matchday': (m.get('group') or {}).get('groupName'),
                     'home': m['team1']['teamName'], 'away': m['team2']['teamName'], 'finished': fin, 'homeGoals': hg, 'awayGoals': ag})
    corrected(fname, rows)
    doc = {'source': f'https://api.openligadb.de/getmatchdata/{code}/{season}', 'competition': d[0]['leagueName'] if d else label, 'season': season,
           'retrieved_note': 'OpenLigaDB 取得。結果は90分（After90Minutes）の点数。延長・PKは含まない。', 'matches': rows}
    json.dump(doc, open(f'{OUT}/{fname}', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return fname, len(rows), sum(r['finished'] for r in rows)


def footballdata(code, label):
    d = get(f'https://api.football-data.org/v4/competitions/{code}/matches?season=2026')
    rows = []
    for m in d.get('matches', []):
        ft = (m.get('score') or {}).get('fullTime') or {}
        fin = m.get('status') == 'FINISHED'
        rows.append({'matchID': m['id'], 'kickoffUTC': m.get('utcDate'), 'matchday': m.get('matchday'), 'home': m['homeTeam']['name'],
                     'away': m['awayTeam']['name'], 'finished': fin, 'homeGoals': ft.get('home') if fin else None, 'awayGoals': ft.get('away') if fin else None})
    doc = {'source': f'https://api.football-data.org/v4/competitions/{code}/matches?season=2026', 'competition': label, 'season': '2026',
           'retrieved_note': 'football-data.org（APIキー使用）。結果は fullTime の得点。', 'matches': rows}
    fname = f'football-data_{code}_2026.json'
    json.dump(doc, open(f'{OUT}/{fname}', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return fname, len(rows), sum(r['finished'] for r in rows)


def sc(x):
    s = x.get('score')
    return s.get('value') if isinstance(s, dict) else s


def espn(league, tid, name, comp, fname):
    d = get(f'https://site.api.espn.com/apis/site/v2/sports/soccer/{league}/teams/{tid}/schedule', compressed=True)
    rows = []
    for e in d.get('events', []):
        c = e['competitions'][0]
        fin = bool(c.get('status', {}).get('type', {}).get('completed'))
        comps = c.get('competitors', [])
        h = [x for x in comps if x.get('homeAway') == 'home']
        a = [x for x in comps if x.get('homeAway') == 'away']
        hg = sc(h[0]) if fin and h else None
        ag = sc(a[0]) if fin and a else None
        rows.append({'eventID': e.get('id'), 'kickoffUTC': e.get('date'), 'home': h[0]['team']['displayName'], 'away': a[0]['team']['displayName'],
                     'finished': fin, 'homeGoals': int(hg) if hg is not None else None, 'awayGoals': int(ag) if ag is not None else None})
    doc = {'source': f'https://site.api.espn.com/apis/site/v2/sports/soccer/{league}/teams/{tid}/schedule', 'competition': comp, 'team': name,
           'note': 'ESPN公開データ（非公式）。チーム単位の日程。', 'matches': rows}
    json.dump(doc, open(f'{OUT}/{fname}', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return fname, len(rows), sum(r['finished'] for r in rows)


def main():
    out = []
    for code, season, fname, label in [('bl1', '2026', 'bl1_2026.json', 'Bundesliga'), ('pl', '2026', 'pl_2026.json', 'Premier League'),
                                       ('ucl', '2026', 'ucl_2026.json', 'Champions League'), ('ERE', '2026', 'ERE_2026.json', 'Eredivisie')]:
        out.append(openliga(code, season, fname, label))
    for code, label in [('SA', 'Serie A'), ('PD', 'La Liga'), ('FL1', 'Ligue 1'), ('PPL', 'Primeira Liga')]:
        out.append(footballdata(code, label))
    out.append(espn('bel.1', '570', 'Club Brugge', 'Belgian Pro League', 'espn_bel.1_Club_Brugge.json'))
    out.append(espn('nor.1', '510', 'Viking FK', 'Eliteserien', 'espn_nor.1_Viking_FK.json'))
    out.append(espn('uefa.champions', '494', 'Slavia Prague', 'UEFA Champions League', 'espn_uefa.champions_Slavia_Prague_CL.json'))
    for f, n, fin in out:
        print(f'{f:50s} total={n:4d} finished={fin:4d}')


if __name__ == '__main__':
    sys.exit(main())
