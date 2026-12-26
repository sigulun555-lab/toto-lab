#!/usr/bin/env python3
"""カップ戦（リーグ杯8〜12月、FA杯1〜3月）で、1部・2部のチームの計算のズレを測る。
Usage: cup_ties.py <dir>   dir/lg=football-data.co.uk の E0/E1、dir/cup=ESPN の月別スコアボード
各試合の日より前の成績だけで、本番と同じ m.fit/m.predict を使って予想する。延長・PKに入った試合は90分引き分けとして勝敗だけに使う。"""
import csv, datetime as dt, glob, json, os, sys, pickle
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from scipy.optimize import minimize
sys.path.insert(0, 'scripts'); import overseas_poisson_1678 as m
D = sys.argv[1]; U = dt.timezone.utc
FD = {'Birmingham City': 'Birmingham', 'Blackburn Rovers': 'Blackburn', 'Bolton Wanderers': 'Bolton', 'AFC Bournemouth': 'Bournemouth', 'Brighton & Hove Albion': 'Brighton', 'Burton Albion': 'Burton', 'Cardiff City': 'Cardiff', 'Charlton Athletic': 'Charlton', 'Coventry City': 'Coventry', 'Derby County': 'Derby', 'Huddersfield Town': 'Huddersfield', 'Hull City': 'Hull', 'Ipswich Town': 'Ipswich', 'Leeds United': 'Leeds', 'Leicester City': 'Leicester', 'Lincoln City': 'Lincoln', 'Luton Town': 'Luton', 'Manchester City': 'Man City', 'Manchester United': 'Man United', 'Newcastle United': 'Newcastle', 'Norwich City': 'Norwich', 'Nottingham Forest': "Nott'm Forest", 'Oxford United': 'Oxford', 'Peterborough United': 'Peterboro', 'Plymouth Argyle': 'Plymouth', 'Preston North End': 'Preston', 'Queens Park Rangers': 'QPR', 'Rotherham United': 'Rotherham', 'Sheffield Wednesday': 'Sheffield Weds', 'Stoke City': 'Stoke', 'Swansea City': 'Swansea', 'Tottenham Hotspur': 'Tottenham', 'West Bromwich Albion': 'West Brom', 'West Ham United': 'West Ham', 'Wigan Athletic': 'Wigan', 'Wolverhampton Wanderers': 'Wolves', 'Wycombe Wanderers': 'Wycombe'}
TIER = {}; LG = []
for f in glob.glob(D + '/lg/*.csv'):
    s, l = os.path.basename(f)[:-4].split('_'); y = int(s[:2])
    for r in csv.DictReader(open(f, encoding='latin-1')):
        if not r.get('FTHG'): continue
        d = dt.datetime.strptime(r['Date'], '%d/%m/%Y' if len(r['Date']) == 10 else '%d/%m/%y').replace(hour=15, tzinfo=U)
        TIER[y, r['HomeTeam']] = TIER[y, r['AwayTeam']] = 1 if l == 'E0' else 2
        LG.append((None, d, f'{l}_{y}', r['HomeTeam'], r['AwayTeam'], int(r['FTHG']), int(r['FTAG'])))
CUP = []
for f in glob.glob(D + '/cup/*.json'):
    c, y, _ = os.path.basename(f)[:-5].split('_'); y = int(y)
    for e in json.load(open(f)).get('events', []):
        t = {x['homeAway']: (FD.get(x['team']['displayName'], x['team']['displayName']), int(x['score'])) for x in e['competitions'][0]['competitors']}
        st = e['status']['type']['name']; a, b = t['home'], t['away']; q = TIER.get((y, a[0])), TIER.get((y, b[0]))
        if None in q or st not in ('STATUS_FULL_TIME', 'STATUS_FINAL_PEN', 'STATUS_FINAL_AET', 'STATUS_FINAL_AGT'): continue
        d = dt.datetime.fromisoformat(e['date'].replace('Z', '+00:00')); ft = st == 'STATUS_FULL_TIME'
        CUP.append(dict(cup=c, y=y, d=d, h=a[0], a=b[0], tier=q, res=(0 if a[1] > b[1] else 1 if a[1] == b[1] else 2) if ft else 1, g=(a[1], b[1]) if ft else None))
CUP.sort(key=lambda x: x['d'])
def job(day):
    te = [x for x in CUP if x['d'].date() == day]; now = dt.datetime.combine(day, dt.time(), U); y = te[0]['y']
    rows = [r for r in LG if r[1] < now and int(r[2][3:]) >= y - 1] + [(None, x['d'], x['cup'] + str(x['y']), x['h'], x['a'], *x['g']) for x in CUP if x['d'] < now and x['y'] >= y - 1 and x['g']]
    M = m.fit(rows, now); out = []
    for x in te:
        r = m.predict(M, x['h'], x['a'], f'E0_{y}')
        if r: out.append({**x, 'lam': r[1]})
    return out
if __name__ == '__main__':
    pk = D + '/pred.pkl'
    if not os.path.exists(pk):
        with ProcessPoolExecutor(4) as ex: pickle.dump([z for r in ex.map(job, sorted({x['d'].date() for x in CUP})) for z in r], open(pk, 'wb'))
    Z = pickle.load(open(pk, 'rb')); rng = np.random.default_rng(5)
    P = lambda z, b=0, h=0: np.array([m.poisson_probs(x['lam'][0] * np.exp(s * b + h), x['lam'][1] * np.exp(-s * b - h)) for x in z for s in [x['tier'][1] - x['tier'][0]]])
    Y = lambda z: np.array([x['res'] for x in z]); LL = lambda p, y: -np.log(np.clip(p[np.arange(len(y)), y], 1e-9, 1))
    G = {'1部対2部': lambda x: x['tier'][0] != x['tier'][1], '1部同士': lambda x: x['tier'] == (1, 1), '2部同士': lambda x: x['tier'] == (2, 2)}
    print('全', len(Z))
    for nm, f in G.items():
        for cup in ('fa', 'lc'):
            z = [x for x in Z if f(x) and x['cup'] == cup]
            if not z: continue
            p, y = P(z), Y(z)
            if nm == '1部対2部':
                up = np.array([0 if x['tier'][0] == 1 else 2 for x in z]); i = np.arange(len(z)); print(nm, cup, len(z), '1部勝 計算', p[i, up].mean().round(3), '実際', (y == up).mean().round(3), '| 引分', p[:, 1].mean().round(3), (y == 1).mean().round(3), '| 2部勝', p[i, 2 - up].mean().round(3), (y == 2 - up).mean().round(3))
                for w, s in (('1部がホーム', 0), ('1部がアウェイ', 2)): k = up == s; print('   ', w, k.sum(), '計算', p[k, s].mean().round(3), '実際', (y[k] == s).mean().round(3))
            else: print(nm, cup, len(z), 'H/D/A 計算', p.mean(0).round(3), '実際', (np.bincount(y, minlength=3) / len(y)).round(3), 'LL', LL(p, y).mean().round(4))
    z = [x for x in Z if x['tier'][0] != x['tier'][1]]; fitb = lambda t: minimize(lambda v: LL(P(t, v[0]), Y(t)).sum(), [.2], method='Nelder-Mead').x[0]
    print('補正 b（全期間）', round(fitb(z), 3), 'FA杯だけ', round(fitb([x for x in z if x['cup'] == 'fa']), 3), 'リーグ杯だけ', round(fitb([x for x in z if x['cup'] == 'lc']), 3))
    g = []; w = []
    for y in range(18, 27):
        tr = [x for x in z if x['y'] < y]; te = [x for x in z if x['y'] == y]
        if te: b = fitb(tr); d = LL(P(te), Y(te)) - LL(P(te, b), Y(te)); g += list(zip(d, [x['cup'] for x in te], [x['y'] for x in te])); w.append((y, round(b, 3), len(te), round(d.mean(), 4)))
    print('前の年までで決めたbを次の年に使う (年,b,n,改善)', w)
    for nm in ('all', 'fa', 'lc'):
        d = np.array([q[0] for q in g if nm in ('all', q[1])]); B = d[rng.integers(0, len(d), (5000, len(d)))].mean(1); print('改善', nm, len(d), d.mean().round(4), np.percentile(B, [2.5, 97.5]).round(4))
