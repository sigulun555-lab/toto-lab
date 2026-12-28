#!/usr/bin/env python3
"""シャドー比較: 締切前に保存した本番の予想（第1685回〜）を、同じ試合・同じ時点の別の方式と並べて採点する。標準ライブラリのみ。
本番・買い目は変えない。auto_collect.py の最後に呼ばれ、結果が出た回だけを毎回計算し直す。
使い方: python3 scripts/shadow_compare.py [保存先=data/auto]   出力: <保存先>/research/SHADOW.md と shadow.json"""
import datetime as dt, glob, json, math, os, random, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import auto_collect as a
FIRST, PRED = 1685, 'data/overseas/predictions'
NAMES = {'production': '本番（プレミア・ブンデスはオッズ8＋票2、J1は7＋3、FA杯・J2・J3は5＋5）', 'old': '従来（計算3＋票7）', 'odds50_vote50': 'オッズ5＋票5', 'odds50_votefix50': 'オッズ5＋補正した票5', 'odds70_vote30': 'オッズ7＋票3', 'odds80_vote20': 'オッズ8＋票2', 'odds': 'オッズだけ', 'vote': '投票だけ', 'model': '計算だけ', 'model30_votefix70': '計算3＋補正した票7', 'espn50_vote50': '直前のESPNオッズ5＋票5'}


def methods(m):
    k, mo = m['market'], [m['model'][z] for z in ('home', 'draw', 'away')]
    out = {'production': m['claude'], 'old': m['previousMix_recordOnly'], 'vote': k, 'model': mo, 'model30_votefix70': a.mix(mo, a.vote_fix(k), .3)}
    o = m.get('bookmakerOdds')
    if o:
        out.update(odds=o['prob'], odds50_vote50=a.mix(o['prob'], k, .5), odds50_votefix50=a.mix(o['prob'], a.vote_fix(k), .5), odds70_vote30=a.mix(o['prob'], k, .7), odds80_vote20=a.mix(o['prob'], k, .8))
        e = o if o['source'] == 'ESPN' else o.get('latestESPN_recordOnly')
        if e:
            out['espn50_vote50'] = a.mix(e['prob'], k, .5)
    return out


def latest(rnd, pred=PRED, dom='data/domestic'):
    """締切前に保存した最後の版（v2 → v1の取り直し → v1）。投票率込みの新しい形式だけ。"""
    c = []
    for f in glob.glob(f'{pred}/round_{rnd}_Claude_v*.json') + glob.glob(f'{dom}/round_{rnd}/round_{rnd}_Claude_v*.json'):
        v = re.fullmatch(rf'round_{rnd}_Claude_(v[12](?:_update_\d{{8}}(?:_\d)?)?)\.json', os.path.basename(f))
        if not v:
            continue
        d = json.load(open(f, encoding='utf-8'))
        if not (d.get('matches') and 'previousMix_recordOnly' in d['matches'][0] and d.get('deadlineJST')):
            continue
        dl = dt.datetime.strptime(d['deadlineJST'], '%Y-%m-%d %H:%M').replace(tzinfo=a.JST)
        if dt.datetime.fromisoformat(d['savedAt']) < dl:
            c.append((d['savedAt'], v[1], d))
    return max(c, key=lambda z: z[0])[1:] if c else None


def compare(rows, x, y):
    """yに対するxの改善（対数損失の差、プラスが改善）。両方ある試合だけ。区間は試合ごとの再抽出。"""
    d = [r['ll'][y] - r['ll'][x] for r in rows if x in r['ll'] and y in r['ll']]
    if not d:
        return None
    g = random.Random(5); b = sorted(sum(g.choices(d, k=len(d))) / len(d) for _ in range(2000))
    return {'n': len(d), 'gain': round(sum(d) / len(d), 4), 'ci95': [round(b[50], 4), round(b[1949], 4)]}


def run(root='data/auto', pred=PRED, dom='data/domestic'):
    rows = []
    for f in sorted(glob.glob(f'{root}/results/round_*.json')):
        res = json.load(open(f, encoding='utf-8')); rnd = res['round']; got = latest(rnd, pred, dom) if rnd >= FIRST else None
        if not got:
            continue
        goals = {(a.key(m['home']), a.key(m['away'])): m['goals'] for p in res['products'] for m in p if 'home' in m}; seen = set()
        for m in got[1]['matches']:
            k = (a.key(m['home_jp']), a.key(m['away_jp']))
            if k in seen or k not in goals:
                continue
            seen.add(k); h, w = goals[k]; y = 0 if h > w else 1 if h == w else 2; P = methods(m)
            rows.append({'round': rnd, 'version': got[0], 'competition': m['competition'], 'home': m['home_jp'], 'away': m['away_jp'], 'outcome': 'HDA'[y],
                         'll': {n: round(-math.log(max(p[y], 1e-9)), 5) for n, p in P.items()}, 'hit': {n: int(max(range(3), key=p.__getitem__) == y) for n, p in P.items()}})
    L = ['# シャドー比較（本番と別の方式を、同じ試合で採点）', '', '自動で作成。締切前に保存した予想だけを使う。本番は変えない。採用はユーザーが決める。', '対数損失は小さいほど良い。改善はプラスが良い。[ ] は95%区間。',
         '**見方**: 過去の検証の大きさ（+0.013）の改善を確かめるには、160〜300試合ほど必要。それより少ないうちは参考。', '']
    groups = {'プレミア・ブンデス・FA杯': {'Premier League', 'Bundesliga', 'FA Cup'}, 'CL': {'UCL'}, 'J1': {'J1'}, 'J2・J3': {'J2', 'J3'}}
    out = {'matches': rows, 'groups': {}}
    for g, comps in groups.items():
        z = [r for r in rows if r['competition'] in comps]; L.append(f'## {g}（{len(z)}試合）')
        if not z:
            L += ['まだ採点できる試合がない。', '']; continue
        out['groups'][g] = {}
        L += ['| 方式 | 試合 | 対数損失 | 本命の的中 | 従来と比べた改善 |', '|---|---|---|---|---|']
        for n, jp in NAMES.items():
            q = [r for r in z if n in r['ll']]
            if not q:
                continue
            c = compare(z, n, 'old'); s = {'n': len(q), 'logloss': round(sum(r['ll'][n] for r in q) / len(q), 4), 'hits': sum(r['hit'][n] for r in q), 'vsOld': c}; out['groups'][g][n] = s
            L.append(f"| {jp} | {s['n']} | {s['logloss']} | {s['hits']} | {'―' if n == 'old' else '%+.4f [%+.4f, %+.4f]' % (c['gain'], *c['ci95'])} |")
        L.append('')
    os.makedirs(f'{root}/research', exist_ok=True)
    for n, t in (('SHADOW.md', '\n'.join(L).rstrip() + '\n'), ('shadow.json', json.dumps(out, ensure_ascii=False, indent=1))):
        open(f'{root}/research/{n}', 'w', encoding='utf-8').write(t)
    return out


if __name__ == '__main__':
    print('SHADOW', len(run(*sys.argv[1:2])['matches']), '試合')
