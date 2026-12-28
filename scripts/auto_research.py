#!/usr/bin/env python3
"""予想精度の研究をGitHub上で自動で進める。標準ライブラリのみ。auto_collect.py の最後に呼ばれる。

1. 過去の配当を少しずつ集める（1回の実行で最大 PER_RUN 回ぶん、間隔をあける。拒否されたら止める）
2. 配当を考えた買い方の検証（mini toto。係数は第1528回までで決めたものを使い、第1529回以降だけで見る）
3. オッズと単純ポアソンの比較、締切前オッズと締切オッズの差（プレミア・ブンデス、週1回）
4. 並行記録の成績とまとめ REPORT.md
本番の予想・モデル・市場の重みには触れない。採用の判定もしない。
保存先: <root>/research/
"""
import collections, csv, datetime as dt, io, itertools, json, math, os, random, re, sys, time
import auto_collect as a

HIST = 'data/history/official_votes_results.jsonl'
PER_RUN, PAUSE, CUT = 25, 2, 1529
ENOUGH = 100  # 配当は公式の投票数から計算できると確認済み（2026-12-27）。照合用はこれで足りるので、それ以上は集めない
SEASONS = ['1920', '2021', '2122', '2223', '2324', '2425', '2526', '2627']
LEAGUES = {'E0': 'プレミア', 'D1': 'ブンデス'}


def yen(s):
    m = re.fullmatch(r'([\d,]+)(円|口)', s)
    return int(m.group(1).replace(',', '')) if m else None


def parse_payouts(page):
    """くじごとの等級別当せん金。並びは parse_results と同じ（ページの上から順）。"""
    t = a.tokens(page)
    out = []
    for h in [i for i, x in enumerate(t) if x == '等級別当せん金']:
        i = t.index('次回への繰越金', h) + 1
        rows = []
        while i + 3 < len(t) and re.fullmatch(r'\d等', t[i]):
            rows.append([t[i], yen(t[i + 1]), yen(t[i + 2]), yen(t[i + 3])])
            i += 4
        out.append(rows)
    return out


def read_jsonl(f):
    return [json.loads(x) for x in open(f, encoding='utf-8') if x.strip()] if os.path.exists(f) else []


def collect_payouts(d, limit=PER_RUN):
    f = f'{d}/payouts.jsonl'
    have = {x['round'] for x in read_jsonl(f)}
    todo = sorted((x['round'] for x in read_jsonl(HIST) if x['round'] not in have), reverse=True)
    n = 0
    for r in todo[:max(0, min(limit, ENOUGH - len(have)))]:
        page = a.get(f'{a.RAK}/result/{r}/')  # 拒否されたら例外でそのまま終わる
        res, pay = a.parse_results(page), parse_payouts(page)
        ok = len(res) == len(pay) and all(p and (len(x) != 5 or len(p) == 1) for x, p in zip(res, pay))  # mini は1等だけ
        prods = [{'results': x, 'payout': p} for x, p in zip(res, pay)] if ok else None
        with open(f, 'a', encoding='utf-8') as o:
            o.write(json.dumps({'round': r, 'ok': ok, 'products': prods}, ensure_ascii=False) + '\n')
        n += 1
        time.sleep(PAUSE)
    return {'collected': len(have) + n, 'remaining': max(0, ENOUGH - len(have) - n)}


def ci(groups, stat, n=2000):
    """groups をまとまり（回・週）ごとに引き直した95%区間。"""
    rng = random.Random(7)
    v = sorted(stat([groups[rng.randrange(len(groups))] for _ in groups]) for _ in range(n))
    return [round(v[int(n * .025)], 4), round(v[int(n * .975)], 4)]


def payout_study(d):
    """第1529回以降の mini toto。1口100円。各組の票の割合 q と、補正した確率 p から買い目を選び、実際の配当で回収率を出す。"""
    votes = {x['round']: x['votes'] for x in read_jsonl(HIST)}
    games = []
    for x in read_jsonl(f'{d}/payouts.jsonl'):
        if x['round'] < CUT or not x['ok']:
            continue
        minis = [p for p in x['products'] if len(p['results']) == 5 and 'home' in p['results'][0]]
        names = [k for k in ('mini toto A組', 'mini toto B組') if len(votes[x['round']].get(k, {}).get('counts', [])) == 5]
        if len(minis) != 2 or len(names) != 2:
            continue
        for name, p in zip(names, minis):
            g = [m['goals'] for m in p['results']]
            if p['payout'][0][1] is None or any(not isinstance(z, list) for z in g):
                continue
            y = tuple(0 if h > w else 1 if h == w else 2 for h, w in g)
            c = votes[x['round']][name]['counts']
            if any(min(v) <= 0 for v in c):
                continue
            q = [[z / sum(v) for z in v] for v in c]
            games.append((x['round'], q, [a.vote_fix(v) for v in q], y, p['payout'][0][1]))
    if len({g[0] for g in games}) < 30:
        return {'status': 'データ集め中', 'games': len(games)}
    combos = list(itertools.product(range(3), repeat=5))
    prod = lambda P, c: math.prod(P[i][k] for i, k in enumerate(c))
    rules = collections.defaultdict(lambda: collections.defaultdict(lambda: [0, 0, 0]))
    for r, q, p, y, pay in games:
        T = [(prod(q, c), prod(p, c), c) for c in combos]
        pick = {'票の上位': sorted(T, key=lambda z: -z[0]), '補正した確率の上位': sorted(T, key=lambda z: -z[1])}
        # 割安＝補正した確率÷票の割合。確率1%以上の組だけ
        pick['割安の上位(確率1%以上)'] = sorted((z for z in T if z[1] >= .01), key=lambda z: -z[1] / z[0])
        for nm, z in pick.items():
            for k in (4, 8):
                b = rules[f'{nm} {k}口'][r]
                s = z[:k]
                hit = any(x[2] == y for x in s)
                b[0] += 100 * len(s); b[1] += pay * hit; b[2] += hit
    rec = lambda g: sum(x[1] for x in g) / max(1, sum(x[0] for x in g))
    out = {}
    for nm, b in rules.items():
        g = list(b.values())
        out[nm] = {'recovery': round(rec(g), 4), 'ci95': ci(g, rec), 'hits': sum(x[2] for x in g), 'cost': sum(x[0] for x in g)}
    return {'status': 'ok', 'games': len(games), 'rounds': len({g[0] for g in games}), 'range': [min(g[0] for g in games), max(g[0] for g in games)], 'rules': out}


def read_matches(text):
    out = []
    for r in csv.DictReader(io.StringIO(text)):
        try:
            day = dt.datetime.strptime(r['Date'], '%d/%m/%Y' if len(r['Date']) == 10 else '%d/%m/%y').date()
            o = [[1 / float(r[c + k]) for k in 'HDA'] for c in ('Avg', 'AvgC')]
            out.append((day, r['HomeTeam'], r['AwayTeam'], int(r['FTHG']), int(r['FTAG']), [[x / sum(z) for x in z] for z in o]))
        except (KeyError, ValueError, TypeError, ZeroDivisionError):
            continue
    return out


def fit(tr, day, hl=480, k=6):
    """攻撃力・守備力の単純ポアソン。平均に k 得点ぶん引き寄せる。"""
    w = [(.5 ** ((day - m[0]).days / hl), m) for m in tr]
    A = collections.defaultdict(lambda: 1.); D = collections.defaultdict(lambda: 1.)
    sw = sum(x for x, _ in w)
    mh, ma = sum(x * m[3] for x, m in w) / sw, sum(x * m[4] for x, m in w) / sw
    for _ in range(12):
        for P, other, sc, i in ((A, D, 0, 1), (D, A, 1, 1)):
            num = collections.defaultdict(lambda: float(k)); den = collections.defaultdict(lambda: float(k))
            for x, (_, h, v, g, c, _) in w:
                gh, gv = (g, c) if sc == 0 else (c, g)
                eh, ev = (mh, ma) if sc == 0 else (ma, mh)
                num[h] += x * gh; den[h] += x * eh * other[v]
                num[v] += x * gv; den[v] += x * ev * other[h]
            for t in num:
                P[t] = num[t] / den[t]
    return A, D, mh, ma


def outcome(lh, la, n=11):
    ph = [math.exp(-lh) * lh ** i / math.factorial(i) for i in range(n)]
    pa = [math.exp(-la) * la ** i / math.factorial(i) for i in range(n)]
    o = [0., 0., 0.]
    for i in range(n):
        for j in range(n):
            o[0 if i > j else 1 if i == j else 2] += ph[i] * pa[j]
    return [x / sum(o) for x in o]


def odds_study(get=a.get):
    out = {}
    for lg, name in LEAGUES.items():
        M = []
        for s in SEASONS:
            M += [(*m, s) for m in read_matches(get(f'https://www.football-data.co.uk/mmz4281/{s}/{lg}.csv'))]
            time.sleep(1)
        M.sort(key=lambda m: m[0])
        weeks = collections.defaultdict(list)
        for m in M:
            if m[6] != SEASONS[0]:
                weeks[m[0] - dt.timedelta(m[0].weekday())].append(m)
        W, by = [], collections.defaultdict(list)
        for day, te in sorted(weeks.items()):
            tr = [m[:6] for m in M if m[0] < day and (day - m[0]).days < 1100]
            A, D, mh, ma = fit(tr, day)
            g = []
            for d, h, v, x, y, o, s in te:
                p = outcome(mh * A[h] * D[v], ma * A[v] * D[h])
                k = 0 if x > y else 1 if x == y else 2
                L = [-math.log(max(z, 1e-9)) for z in (p[k], o[0][k], o[1][k])]
                g.append(L); by[s].append(L)
            W.append(g)
        mean = lambda i, j: lambda g: sum(z[i] - z[j] for x in g for z in x) / sum(len(x) for x in g)
        al = [z for g in W for z in g]
        out[name] = {'n': len(al), 'logloss': {k: round(sum(z[i] for z in al) / len(al), 4) for i, k in enumerate(('model', 'odds_before', 'odds_closing'))},
                     'gain_odds_before_over_model': [round(mean(0, 1)(W), 4), ci(W, mean(0, 1))],
                     'gain_closing_over_before': [round(mean(1, 2)(W), 4), ci(W, mean(1, 2))],
                     'by_season_gain_odds_before': {s: [len(z), round(sum(x[0] - x[1] for x in z) / len(z), 4)] for s, z in sorted(by.items())}}
    return out


def report(d, st, root):
    L = ['# 自動研究のまとめ', '', f'更新: {dt.datetime.now(a.JST):%Y-%m-%d %H:%M}（日本時間）。GitHubが自動で作成。',
         '本番の予想は変えていない。採用はユーザーが決める。対数損失は小さいほど良い。[ ] は95%区間。', '', '## 1. オッズは自前の計算より良いか']
    for k, v in (st.get('odds') or {}).items():
        g, c = v['gain_odds_before_over_model'], v['gain_closing_over_before']
        L.append(f'- {k} {v["n"]}試合: 計算 {v["logloss"]["model"]} → 締切前オッズ {v["logloss"]["odds_before"]}。改善 {g[0]:+} {g[1]}。締切オッズはさらに {c[0]:+} {c[1]}')
        L.append('  - 年ごとの改善: ' + '、'.join(f'{s[:2]}/{s[2:]} {x[1]:+}（{x[0]}試合）' for s, x in v['by_season_gain_odds_before'].items()))
    p = st.get('payout_study') or {}
    L += ['', '## 2. 配当を考えた買い方（mini toto・実際の配当）', f'- 配当の収集: {st.get("payouts")}']
    if p.get('status') == 'ok':
        L.append(f'- 第{p["range"][0]}〜{p["range"][1]}回、{p["games"]}くじ。回収率1.0で元が取れる')
        L += [f'- {k}: 回収率 {v["recovery"]} {v["ci95"]}、的中 {v["hits"]}回' for k, v in p['rules'].items()]
    else:
        L.append(f'- 検証: {p}')
    L += ['', '## 3. 今の回の並行記録（締切前の最後の値で採点）']
    f = f'{root}/scores.json'
    s = json.load(open(f, encoding='utf-8')) if os.path.exists(f) else {}
    L += [f'- {k}: {v["n"]}試合、対数損失 {v["logloss"]}、的中 {v["hits"]}' for k, v in s.get('summary', {}).items()] or ['- まだ採点できる回がない（1684回の結果から始まる）']
    open(f'{d}/REPORT.md', 'w', encoding='utf-8').write('\n'.join(L) + '\n')


def run(root, now=None, limit=PER_RUN):
    d = f'{root}/research'; os.makedirs(d, exist_ok=True)
    now = now or dt.datetime.now(a.UTC)
    f = f'{d}/status.json'
    st = json.load(open(f, encoding='utf-8')) if os.path.exists(f) else {}
    old = json.dumps(st, sort_keys=True)
    bad = []

    def step(name, fn):
        try:
            st[name] = fn()
        except Exception as e:  # 研究の失敗で、データ収集を止めない
            bad.append(f'research {name}: {type(e).__name__} {e}')
    step('payouts', lambda: collect_payouts(d, limit))
    step('payout_study', lambda: payout_study(d))
    last = st.get('oddsRunAt')
    # football-data は週2回までの決まり。自動収集が取りに行った回にだけ、4週に1度
    if a.fd_just_fetched(root, now) and (not last or now - dt.datetime.fromisoformat(last) > dt.timedelta(days=28)):
        n = len(bad); step('odds', odds_study)
        if len(bad) == n:
            st['oddsRunAt'] = now.isoformat(timespec='seconds')
    sf = f'{root}/scores.json'
    st['scored'] = len(json.load(open(sf, encoding='utf-8'))['matches']) if os.path.exists(sf) else 0
    if json.dumps(st, sort_keys=True) != old:
        json.dump(st, open(f, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        report(d, st, root)
    return bad


if __name__ == '__main__':
    for b in run(sys.argv[1] if len(sys.argv) > 1 else 'data/auto'):
        print('PROBLEM', b)
