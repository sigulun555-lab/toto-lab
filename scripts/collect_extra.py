#!/usr/bin/env python3
"""追加データの自動収集（標準ライブラリのみ）。auto_collect.py の最後に呼ばれる。集めるだけで、本番の予想は変えない。
  odds/espn_<年月>.jsonl   CL・FA杯・プレミア・ブンデス・J1の締切前オッズ（ESPN公開データ、DraftKings 1社）。値が変わったときだけ1行追記
  jleague/<j1|j2|j3>_<年月>.json   Jリーグ公式サイトの日程・結果（90分の得点）
  injuries/pl_<日付>.json   プレミアのけが・出場停止（FPL公式）。前回と同じなら保存しない
使い方: python3 scripts/collect_extra.py [保存先=data/auto] [--backfill 2024-02 2024-12]（Jリーグの過去分だけを取る）"""
import datetime as dt, glob, json, os, re, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import auto_collect as a
UTC = dt.timezone.utc
ESPN = 'https://site.api.espn.com/apis/site/v2/sports/soccer/{l}/scoreboard?dates={m}&limit=500'
LEAGUES = {'uefa.champions': 'UCL', 'eng.fa': 'FA Cup', 'eng.1': 'Premier League', 'ger.1': 'Bundesliga', 'jpn.1': 'J1'}
FPL = 'https://fantasy.premierleague.com/api/bootstrap-static/'
JL = 'https://www.jleague.jp/{j}/match/search-list/?category={j}&startdate={s}&enddate={e}&period=custom'


def months(first, last):
    y, m = first.year, first.month
    while (y, m) <= (last.year, last.month):
        yield y, m
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)


def dec(us):
    """米国式オッズ（+230、-110、EVEN）を小数式に直す。"""
    x = 100 if str(us).upper() in ('EVEN', 'EV') else float(us)
    assert abs(x) >= 100
    return round(1 + (x / 100 if x > 0 else 100 / -x), 4)


def espn_odds(doc, comp, now):
    """これから始まる試合だけ。勝・分・負がそろわない試合は使わない。"""
    out = []
    for e in doc.get('events', []):
        c = e['competitions'][0]
        ko = dt.datetime.fromisoformat(e['date'].replace('Z', '+00:00'))
        if ko <= now or e['status']['type']['state'] != 'pre':
            continue
        for o in c.get('odds') or []:
            try:
                d = [dec(((o['moneyline'][s].get('close') or o['moneyline'][s]['open'])['odds'])) for s in ('home', 'draw', 'away')]
            except (KeyError, TypeError, ValueError, AssertionError):
                continue
            t = {x['homeAway']: x['team']['displayName'] for x in c['competitors']}
            s = sum(1 / x for x in d)
            if not 1 < s < 1.25:
                continue
            out.append({'id': e['id'], 'competition': comp, 'kickoffUTC': ko.isoformat(), 'home': t['home'], 'away': t['away'], 'provider': o.get('provider', {}).get('name'),
                        'odds': d, 'prob': [round(1 / x / s, 5) for x in d], 'overUnder': o.get('overUnder'),
                        'total': {k: (((o.get('total') or {}).get(k) or {}).get('close') or {}).get('odds') for k in ('over', 'under')}})
            break
    return out


def odds(root, now):
    os.makedirs(f'{root}/odds', exist_ok=True)
    last = {}
    for f in sorted(glob.glob(f'{root}/odds/espn_*.jsonl')):
        for l in open(f, encoding='utf-8'):
            r = json.loads(l); last[r['id']] = r
    n = {}
    for l, comp in LEAGUES.items():
        n[comp] = 0
        for y, m in months(now, now + dt.timedelta(days=25)):
            for r in espn_odds(json.loads(a.get(ESPN.format(l=l, m=f'{y}{m:02}'))), comp, now):
                q = last.get(r['id'])
                if q and all(q[k] == r[k] for k in ('odds', 'overUnder', 'total', 'kickoffUTC')):
                    continue
                with open(f'{root}/odds/espn_{now:%Y%m}.jsonl', 'a', encoding='utf-8') as f:
                    f.write(json.dumps({'fetchedAtUTC': now.isoformat(timespec='seconds'), **r}, ensure_ascii=False) + '\n')
                last[r['id']] = r; n[comp] += 1
    return n


def parse_jleague(html):
    s = ''.join(json.loads('"' + x + '"') for x in re.findall(r'self\.__next_f\.push\(\[1,"(.*?)"\]\)</script>', html, flags=re.S))
    J, out, i = json.JSONDecoder(), {}, s.find('"scheduleList":[')
    if i < 0:
        return None
    for g in J.raw_decode(s, i + len('"scheduleList":'))[0]:
        for d in g['schedules']:
            for m in d['matches']:
                h, w = m['homeTeam'], m['awayTeam']
                out[m['id']] = {'id': m['id'], 'league': d['leagueName'], 'leagueName': d['leagueDisplayName'], 'date': d['matchDate'].replace('$D', '')[:10], 'time': m.get('time'), 'section': d['seasonText'],
                                'home': h['fullName'], 'away': w['fullName'], 'state': m['state'], 'score': [h.get('score'), w.get('score')], 'stadium': m.get('stadiumName')}
    return sorted(out.values(), key=lambda x: (x['date'], x['id']))


def jleague(root, now, first=None, last=None):
    os.makedirs(f'{root}/jleague', exist_ok=True)
    n = {}
    for y, m in months(first or now - dt.timedelta(days=5), last or now + dt.timedelta(days=60)):
        e = (dt.date(y + (m == 12), m % 12 + 1, 1) - dt.timedelta(days=1))
        for j in ('j1', 'j2', 'j3'):
            f = f'{root}/jleague/{j}_{y}-{m:02}.json'
            ms = parse_jleague(a.get(JL.format(j=j, s=f'{y}-{m:02}-01', e=e))); time.sleep(1)
            if ms is None:
                raise RuntimeError(f'Jリーグのページの形が変わった可能性 {j} {y}-{m:02}')
            ms = [x for x in ms if x['date'][:7] == f'{y}-{m:02}']
            old = json.load(open(f, encoding='utf-8'))['matches'] if os.path.exists(f) else None
            if not ms or ms == old:
                continue
            if old and len(ms) < len(old) / 2:
                raise RuntimeError(f'試合数が急に減った {j} {y}-{m:02} {len(old)}→{len(ms)}')
            json.dump({'source': 'https://www.jleague.jp/', 'fetchedAtUTC': now.isoformat(timespec='seconds'), 'matches': ms}, open(f, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
            n[f'{j}_{y}-{m:02}'] = len(ms)
    return n


def injuries(root, now):
    os.makedirs(f'{root}/injuries', exist_ok=True)
    d = json.loads(a.get(FPL)); t = {x['id']: x['name'] for x in d['teams']}
    p = [{'team': t[e['team']], 'player': e['web_name'], 'status': e['status'], 'chance_next_round': e['chance_of_playing_next_round'], 'news': e['news'], 'minutes': e['minutes']}
         for e in d['elements'] if e['minutes'] >= 450 and e['status'] in 'dis']
    fs = sorted(glob.glob(f'{root}/injuries/pl_*.json'))
    if fs and json.load(open(fs[-1], encoding='utf-8'))['players'] == p:
        return 0
    json.dump({'source': FPL, 'fetchedAtUTC': now.isoformat(timespec='seconds'), 'scope': '今季450分以上出場した選手。d=出場微妙 i=けが s=出場停止', 'players': p},
              open(f'{root}/injuries/pl_{now:%Y%m%d}.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    return len(p)


def run(root, now=None):
    now = now or dt.datetime.now(UTC)
    for name, f in (('odds', odds), ('jleague', jleague), ('injuries', injuries)):
        try:
            print('EXTRA', name, f(root, now))
        except Exception as e:  # 1つ失敗しても、ほかの収集は続ける
            print('EXTRA PROBLEM', name, type(e).__name__, e)


if __name__ == '__main__':
    v = sys.argv[1:]; b = v.index('--backfill') if '--backfill' in v else None
    root = v[0] if v and not v[0].startswith('--') else 'data/auto'
    if b is None:
        run(root)
    else:
        print(jleague(root, dt.datetime.now(UTC), *(dt.datetime.strptime(x, '%Y-%m') for x in v[b + 1:b + 3])))
