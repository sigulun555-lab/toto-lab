#!/usr/bin/env python3
"""海外（1678回 CL）向けの暫定予想モデル。研究用で、本番の予想・重みには使わない。

入力: data/overseas/results/*.json（試合結果）, data/overseas/fixtures_overseas.json,
      data/overseas/market/round_1678_*.json（公式投票率）
出力: data/overseas/predictions/round_1678_*.json

モデル: ポアソン回帰（攻撃力・守備力・ホーム有利、大会ごとの平均得点）。
リーグ間は CL の試合でつながる。リッジ（L2）と時間減衰（古い試合の重みを下げる）を使う。
"""
import glob
import json
import math
import re
import sys
import unicodedata
import datetime as dt
from collections import defaultdict

import numpy as np
from scipy.optimize import minimize

ROOT = 'data/overseas'
HALF_LIFE_DAYS = 480.0  # 時間減衰の半減期（過去のCL試合での確認で長めが良かった）
RIDGE = 2.0             # 強さのばらつきを抑える強さ
MAX_GOALS = 8

# 1678回の対象クラブ（canonical -> 各情報源の表記）
ALIASES = {
    'Brentford': ['Brentford F.C.', 'Brentford FC', 'Brentford'],
    'Bayern Munich': ['FC Bayern München'],
    'Slavia Prague': ['Slavia Prag', 'Slavia Prague'],
    'Aston Villa': ['Aston Villa'],
    'Paris Saint-Germain': ['Paris St. Germain', 'Paris Saint-Germain', 'Paris Saint-Germain FC'],
    'Liverpool': ['FC Liverpool', 'Liverpool'],
    'FC Porto': ['FC Porto'],
    'PSV Eindhoven': ['PSV Eindhoven'],
    'Atlético Madrid': ['Atletico Madrid', 'Club Atlético de Madrid'],
    'VfB Stuttgart': ['VfB Stuttgart'],
    'LOSC Lille': ['Lille OSC'],
    'Viking FK': ['Viking', 'Viking FK'],
    'Feyenoord': ['Feyenoord Rotterdam'],
    'FC Barcelona': ['FC Barcelona'],
    'Manchester City': ['Manchester City'],
    'Arsenal': ['FC Arsenal', 'Arsenal'],
    'Real Madrid': ['Real Madrid', 'Real Madrid CF'],
    'Borussia Dortmund': ['Borussia Dortmund'],
    'Inter Milan': ['Inter Mailand', 'FC Internazionale Milano'],
    'Manchester United': ['Manchester United FC'],
    'RB Leipzig': ['RB Leipzig'],
    'AS Roma': ['AS Rom', 'AS Roma'],
    'Sporting CP': ['Sporting CP', 'Sporting Clube de Portugal'],
    'Real Betis': ['Real Betis', 'Real Betis Balompié'],
    'Como 1907': ['Como 1907'],
    'SSC Napoli': ['SSC Napoli', 'SSC Napoli '],
    'Club Brugge': ['FC Brügge', 'Club Brugge'],
}
ALIAS_MAP = {a.strip(): c for c, al in ALIASES.items() for a in al}
ALIAS_MAP.update({c: c for c in ALIASES})  # 正式名そのものも対応づける


def norm(name):
    n = name.strip()
    if n in ALIAS_MAP:
        return ALIAS_MAP[n]
    s = unicodedata.normalize('NFKD', n).encode('ascii', 'ignore').decode().lower()
    s = re.sub(r'\b(fc|cf|sc|afc|fk|sk|ac|as|ssc|rcd|club|de|1\.|ud|cd|sv|tsg|vfl|vfb|1907|04|05|07)\b', ' ', s)
    return re.sub(r'[^a-z0-9]+', ' ', s).strip() or n


def load_matches():
    rows = []
    for f in sorted(glob.glob(f'{ROOT}/results/*.json')):
        d = json.load(open(f, encoding='utf-8'))
        comp = f.split('/')[-1].split('_')[0]  # ファイル名の先頭を大会キーにする
        for m in d['matches']:
            if not m.get('finished') or m.get('homeGoals') is None:
                continue
            t = m.get('kickoffUTC')
            if not t:
                continue
            ts = dt.datetime.fromisoformat(t.replace('Z', '+00:00'))
            if ts.tzinfo is None:
                ts = ts.replace(tzinfo=dt.timezone.utc)
            key = (ts.isoformat(), m['home'], m['away'])
            rows.append((key, ts, comp_key(f), norm(m['home']), norm(m['away']), m['homeGoals'], m['awayGoals']))
    # 同じ試合が2つのファイルに入っている場合の重複除去（日付・ホーム・アウェイが同じ）
    seen = {}
    for r in rows:
        k = (r[1].date().isoformat(), r[3], r[4])
        seen[k] = r
    return list(seen.values())


def comp_key(path):
    b = path.split('/')[-1]
    if b.startswith('ucl'):
        return 'UCL'
    if b.startswith('espn_uefa'):
        return 'UCL'
    return b.replace('.json', '')


def fit(rows, now, half_life=HALF_LIFE_DAYS, ridge=RIDGE):
    teams = sorted({r[3] for r in rows} | {r[4] for r in rows})
    comps = sorted({r[2] for r in rows})
    ti = {t: i for i, t in enumerate(teams)}
    ci = {c: i for i, c in enumerate(comps)}
    n_t, n_c = len(teams), len(comps)
    H = np.array([ti[r[3]] for r in rows]); A = np.array([ti[r[4]] for r in rows])
    C = np.array([ci[r[2]] for r in rows])
    hg = np.array([r[5] for r in rows], float); ag = np.array([r[6] for r in rows], float)
    age = np.array([(now - r[1]).total_seconds() / 86400 for r in rows])
    w = 0.5 ** (np.clip(age, 0, None) / half_life)
    # パラメータ: att[n_t], dfn[n_t], mu[n_c], home(1)
    def unpack(x):
        return x[:n_t], x[n_t:2 * n_t], x[2 * n_t:2 * n_t + n_c], x[-1]

    def f(x):
        att, dfn, mu, home = unpack(x)
        eh = mu[C] + home + att[H] - dfn[A]
        ea = mu[C] + att[A] - dfn[H]
        ll = (w * (hg * eh - np.exp(eh))).sum() + (w * (ag * ea - np.exp(ea))).sum()
        reg = ridge * ((att ** 2).sum() + (dfn ** 2).sum())
        # 識別のための攻撃力の平均0制約（弱い）
        reg += 10.0 * att.sum() ** 2 / n_t
        g_att = np.zeros(n_t); g_dfn = np.zeros(n_t); g_mu = np.zeros(n_c)
        rh = w * (hg - np.exp(eh)); ra = w * (ag - np.exp(ea))
        np.add.at(g_att, H, rh); np.add.at(g_dfn, A, -rh)
        np.add.at(g_att, A, ra); np.add.at(g_dfn, H, -ra)
        np.add.at(g_mu, C, rh + ra)
        g_home = rh.sum()
        g = np.concatenate([g_att, g_dfn, g_mu, [g_home]])
        # 正則化の勾配
        g[:n_t] -= 2 * ridge * att + 20.0 * att.sum() / n_t
        g[n_t:2 * n_t] -= 2 * ridge * dfn
        return -(ll - reg), -g

    x0 = np.zeros(2 * n_t + n_c + 1)
    x0[2 * n_t:2 * n_t + n_c] = math.log(1.3)
    res = minimize(f, x0, jac=True, method='L-BFGS-B', options={'maxiter': 2000})
    att, dfn, mu, home = unpack(res.x)
    return {'teams': ti, 'comps': ci, 'att': att, 'dfn': dfn, 'mu': mu, 'home': home}


def poisson_probs(lh, la):
    ph = [math.exp(-lh) * lh ** k / math.factorial(k) for k in range(MAX_GOALS + 1)]
    pa = [math.exp(-la) * la ** k / math.factorial(k) for k in range(MAX_GOALS + 1)]
    H = D = A = 0.0
    for i, a in enumerate(ph):
        for j, b in enumerate(pa):
            p = a * b
            if i > j: H += p
            elif i == j: D += p
            else: A += p
    s = H + D + A
    return H / s, D / s, A / s


def predict(model, home, away, comp='UCL'):
    ti = model['teams']
    if home not in ti or away not in ti:
        return None
    mu = model['mu'][model['comps'][comp]] if comp in model['comps'] else float(np.mean(model['mu']))
    lh = math.exp(mu + model['home'] + model['att'][ti[home]] - model['dfn'][ti[away]])
    la = math.exp(mu + model['att'][ti[away]] - model['dfn'][ti[home]])
    return poisson_probs(lh, la), (lh, la)


def main():
    label = sys.argv[3] if len(sys.argv) > 3 else 'provisional'
    now = dt.datetime.now(dt.timezone.utc)
    rows = load_matches()
    model = fit(rows, now)
    fx = json.load(open(f'{ROOT}/fixtures_overseas.json', encoding='utf-8'))['fixtures']
    fx = [x for x in fx if x['round'] == 1678]
    mk_file = sys.argv[2] if len(sys.argv) > 2 else sorted(glob.glob(f'{ROOT}/market/round_1678_*.json'))[-1]
    mk = json.load(open(mk_file, encoding='utf-8'))
    mk_by = {m['matchNumber']: m for m in mk['matches']}
    out = []
    for x in fx:
        h, a = norm(x['home_en']), norm(x['away_en'])
        r = predict(model, h, a)
        m = mk_by[x['matchNumber']]
        market = (m['homePct'] / 100, m['drawPct'] / 100, m['awayPct'] / 100)
        if r is None:
            out.append({'matchNumber': x['matchNumber'], 'home': x['home_en'], 'away': x['away_en'], 'error': 'team not in model'})
            continue
        (ph, pd, pa), (lh, la) = r
        blend = [0.3 * a_ + 0.7 * b_ for a_, b_ in zip((ph, pd, pa), market)]
        out.append({
            'matchNumber': x['matchNumber'], 'home': x['home_en'], 'away': x['away_en'],
            'expectedGoals': {'home': round(lh, 2), 'away': round(la, 2)},
            'model': {'home': round(ph, 4), 'draw': round(pd, 4), 'away': round(pa, 4)},
            'market': {'home': market[0], 'draw': market[1], 'away': market[2]},
            'blend_30model_70market': {'home': round(blend[0], 4), 'draw': round(blend[1], 4), 'away': round(blend[2], 4)},
        })
    doc = {
        'round': 1678, 'status': label, 'kind': 'research (not official prediction)',
        'generatedAtUTC': now.isoformat(timespec='seconds'),
        'marketSnapshot': {'file': mk_file.split('/')[-1], 'pageDisplayAt': mk['pageDisplayAt']},
        'modelParams': {'halfLifeDays': HALF_LIFE_DAYS, 'ridge': RIDGE, 'homeAdvantage_logRate': round(float(model['home']), 3),
                        'matchesUsed': len(rows), 'teams': len(model['teams'])},
        'notes': ['負傷・出場停止・先発は未反映', 'xGは未使用', 'スラヴィアは国内リーグ未取得（CLのみ）',
                  '市場は取得時点の値。v1/v2の時刻に取り直して差し替える'],
        'matches': out,
    }
    path = sys.argv[1] if len(sys.argv) > 1 else f'{ROOT}/predictions/round_1678_provisional_claude.json'
    import os
    os.makedirs(os.path.dirname(path), exist_ok=True)
    json.dump(doc, open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(path)
    for o in out:
        if 'error' in o:
            print(o['matchNumber'], 'ERROR', o['home'], o['away']); continue
        print(o['matchNumber'], o['home'], '-', o['away'], 'model', o['model'], 'blend', o['blend_30model_70market'])


if __name__ == '__main__':
    main()
