#!/usr/bin/env python3
"""totoの公開データを集め、並行記録（研究用）を作り、結果が出たら採点する。標準ライブラリのみ。

使い方: python3 scripts/auto_collect.py [--root data/auto] [--force]
- 追記のみ: 既存のスナップショットは書き換えない。締切後の投票率は保存しない。
- 本番の予想・モデル・市場の重みには触れない。取れない値は推測で埋めず status に残す。
保存先: <root>/snapshots/round_<回>/<UTC>.json, <root>/results/round_<回>.json, <root>/scores.json
"""
import argparse, csv, datetime as dt, glob, html, io, json, math, os, re, subprocess, sys, time, unicodedata

JST = dt.timezone(dt.timedelta(hours=9))
UTC = dt.timezone.utc
RAK = 'https://toto.rakuten.co.jp/toto'
VOTE = ('https://sp.toto-dream.com/dcs/subos/screen/si01/ssin025/PGSSIN02501ForwardVotetotoSP.form'
        '?commodityId={c}&fromId=SSIN026&gameAssortment=1&holdCntId={r}')
ODDS = 'https://football-data.co.uk/'
PRODUCTS = {'toto': ('01', 3), 'mini toto A組': ('06', 3), 'mini toto B組': ('07', 3), 'totoGOAL2': ('05', 4), 'totoGOAL3': ('02', 4)}
EN = {'1. FC Köln': 'FC Koln', '1. FC Union Berlin': 'Union Berlin', '1. FSV Mainz 05': 'Mainz', 'Bayer 04 Leverkusen': 'Leverkusen',
      'Borussia Dortmund': 'Dortmund', 'Borussia Mönchengladbach': "M'gladbach", 'Eintracht Frankfurt': 'Ein Frankfurt', 'FC Augsburg': 'Augsburg',
      'FC Schalke 04': 'Schalke 04', 'Hamburger SV': 'Hamburg', 'SC Freiburg': 'Freiburg', 'SC Paderborn 07': 'Paderborn', 'SV Elversberg': 'Elversberg',
      'TSG Hoffenheim': 'Hoffenheim', 'VfB Stuttgart': 'Stuttgart', 'SV Werder Bremen': 'Werder Bremen', 'AFC Bournemouth': 'Bournemouth', 'Brighton & Hove Albion': 'Brighton',
      'Coventry City': 'Coventry', 'Hull City': 'Hull', 'Ipswich Town': 'Ipswich', 'Leeds United': 'Leeds', 'Manchester City': 'Man City',
      'Manchester United': 'Man United', 'Newcastle United': 'Newcastle', 'Nottingham Forest': "Nott'm Forest", 'Tottenham Hotspur': 'Tottenham'}


def key(s):
    return re.sub(r'\s', '', unicodedata.normalize('NFKC', s))


def get(url):
    """curl をそのまま使う（名乗りは偽装しない）。4xx の拒否は再試行も回避もしない。"""
    err = None
    for i in range(3):
        r = subprocess.run(['curl', '-sS', '-L', '-m', '25', '-w', '\n%{http_code}', url], capture_output=True)
        body, _, code = r.stdout.decode('utf-8-sig', 'replace').rpartition('\n')
        if r.returncode == 0 and code == '200':
            return body
        err = f'HTTP {code} {r.stderr.decode("utf-8", "replace").strip()}'
        if code.startswith('4'):
            break
        time.sleep(2 * (i + 1))
    raise RuntimeError(f'{url}: {err}')


def tokens(page):
    t = re.sub(r'(?s)<!--.*?-->|<(script|style).*?</\1>', '', page)
    t = html.unescape(re.sub(r'<[^>]+>', '\n', t))
    return [re.sub(r'\s+', ' ', x).strip() for x in t.split('\n') if x.strip()]


def open_rounds(page):
    t = tokens(page)
    out = []
    for i, x in enumerate(t):
        m = re.fullmatch(r'第(\d+)回', x)
        if m and '販売中' in t[i + 1:i + 7]:
            nxt = next((j for j in range(i + 1, min(i + 8, len(t))) if re.fullmatch(r'第\d+回', t[j])), i + 8)
            if '販売中' in t[i + 1:nxt]:
                out.append(int(m.group(1)))
    return sorted(set(out))


def parse_schedule(page):
    """商品ごとの締切と対戦カード。ページでは商品タブの並び順に区画が続く。"""
    t = tokens(page)
    starts = [i for i, x in enumerate(t) if x == '販売開始日']
    if not starts:
        return []
    i = starts[0]
    tabs = []
    while i >= 0 and t[i] != '販売予定／払戻日':
        i -= 1
    i -= 1
    while i >= 0 and t[i] in PRODUCTS:
        tabs.insert(0, t[i])
        i -= 1
    out = []
    for n, s in enumerate(starts):
        seg = t[s:starts[n + 1] if n + 1 < len(starts) else len(t)]
        ds = [re.match(r'(\d{4})年(\d+)月(\d+)日', x) for x in seg]
        ds = [d for d in ds if d]
        tm = next((re.search(r'ネット(\d+):(\d+)', x) for x in seg if 'ネット' in x), None)
        dl = dt.datetime(*map(int, ds[1].groups()), *(map(int, tm.groups()) if tm else (0, 0)), tzinfo=JST) if len(ds) > 1 else None
        ms, j = [], next((k + 1 for k, x in enumerate(seg) if x.startswith('指定試合（')), len(seg))
        while j + 2 < len(seg) and re.fullmatch(r'\d+/\d+', seg[j]):
            k = j + 1
            while k < len(seg) and not re.fullmatch(r'\d{1,2}', seg[k]):
                k += 1
            e = k + 1
            while e < len(seg) and not re.fullmatch(r'\d+/\d+', seg[e]) and seg[e] not in PRODUCTS and seg[e] != '最新の販売スケジュール':
                e += 1
            body = seg[k + 1:e]
            if 'VS' not in body:
                break
            v = body.index('VS')
            ms.append({'no': int(seg[k]), 'date': seg[j], 'home': ' '.join(body[:v]), 'away': ' '.join(body[v + 1:])})
            j = e
        out.append({'product': tabs[n] if n < len(tabs) else None, 'deadline': dl, 'deadlineTimeKnown': bool(tm), 'matches': ms})
    return out


def parse_votes(page, width):
    c = [(int(a.replace(',', '')), float(b)) for a, b in re.findall(r'([\d,]+)<br>\s*（([\d.]+)%）', page)]
    m = re.search(r'\((\d{4}年[^)]*(?:\([^)]\))?[^)]*時点)\)', re.sub(r'<[^>]+>', '', page))
    if not c or len(c) % width:
        return None, m and m.group(1), [f'票の数が想定と違う: {len(c)}']
    rows = [[x[0] for x in c[i:i + width]] for i in range(0, len(c), width)]
    pct = [[x[1] for x in c[i:i + width]] for i in range(0, len(c), width)]
    issues = [f'{i + 1}行目の割合の合計が {sum(p):.2f}' for i, p in enumerate(pct) if abs(sum(p) - 100) > .1]
    return [{'votes': v, 'pct': p} for v, p in zip(rows, pct)], m and m.group(1), issues


def club_map(path='data/overseas/teams_overseas.json'):
    d = {}
    for c in json.load(open(path, encoding='utf-8'))['clubs']:
        for a in [c['canonical_jp_as_shown_on_toto']] + c['aliases_jp']:
            d[key(a)] = EN.get(c['canonical_en'], c['canonical_en'])
    return d


def load_odds(text, now):
    """締切前オッズの平均（AvgH/D/A）だけを使う。開始済みの試合は使わない。football-data.co.uk の時刻は英国時間。"""
    out = {}
    for r in csv.DictReader(io.StringIO(text)):
        try:
            o = [float(r['Avg' + k]) for k in 'HDA']
            d = dt.datetime.strptime(r['Date'] + ' ' + (r.get('Time') or '00:00'), '%d/%m/%Y %H:%M').replace(tzinfo=UTC)
        except (KeyError, ValueError, TypeError):
            continue
        if min(o) <= 1 or d <= now:
            continue
        s = sum(1 / x for x in o)
        out[(r.get('HomeTeam') or r.get('Home'), r.get('AwayTeam') or r.get('Away'))] = {
            'kickoffUK': d.strftime('%Y-%m-%d %H:%M'), 'avgOdds': o, 'prob': [round(1 / x / s, 5) for x in o]}
        try:  # 合計2.5点より多い／少ない（GOAL3の得点の計算に使う）
            ov = [float(r['Avg>2.5']), float(r['Avg<2.5'])]
            if min(ov) > 1:
                out[(r.get('HomeTeam') or r.get('Home'), r.get('AwayTeam') or r.get('Away'))]['total'] = {'line': 2.5, 'odds': ov, 'over': round(1 / ov[0] / (1 / ov[0] + 1 / ov[1]), 5)}
        except (KeyError, ValueError, TypeError):
            pass
    return out


# football-data.co.uk の決まり「自動での取得は週2回まで」を守る（12/28 ユーザー承認）。取りに行くのはこの仕組みだけで、サイトの更新（火・金）のあとの1回ずつ。
def fd_log(root):
    f = f'{root}/football_data_fetches.json'
    return [dt.datetime.fromisoformat(x) for x in json.load(open(f, encoding='utf-8'))['fetchedAtUTC']] if os.path.exists(f) else []


def fd_due(root, now):
    slot = next(s for i in range(8) for s in [(now - dt.timedelta(days=i)).replace(hour=12, minute=0, second=0, microsecond=0)] if s <= now and s.weekday() in (1, 4))
    log = fd_log(root)
    # 更新から24時間を過ぎたらその回は見送る。7日間に2回まで
    return now - slot < dt.timedelta(hours=24) and (not log or max(log) < slot) and sum(now - x < dt.timedelta(days=7) for x in log) < 2


def fd_mark(root, now):
    """取りに行く前に記録する（失敗しても1回と数える）。"""
    log = [x.isoformat(timespec='seconds') for x in fd_log(root)[-9:]] + [now.isoformat(timespec='seconds')]
    os.makedirs(root, exist_ok=True)
    json.dump({'note': 'football-data.co.uk を取りに行った時刻。週2回までの決まりを守るため', 'fetchedAtUTC': log}, open(f'{root}/football_data_fetches.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


def fd_just_fetched(root, now):
    """この実行で取りに行った（同じ回の中で、ほかのファイルも取ってよい）。"""
    log = fd_log(root)
    return bool(log) and dt.timedelta(0) <= now - max(log) < dt.timedelta(hours=1)


def fd_saved_odds(root, now):
    """取りに行かない回は、前に保存したまだ始まっていない試合のオッズを使う。"""
    out, clubs = {}, club_map()
    for f in sorted(glob.glob(f'{root}/snapshots/round_*/*.json'), key=os.path.basename):
        s = json.load(open(f, encoding='utf-8'))
        for m in (m for p in s['products'] for m in p['matches'] if m.get('odds')):
            if dt.datetime.strptime(m['odds']['kickoffUK'], '%Y-%m-%d %H:%M').replace(tzinfo=UTC) > now:
                out[(clubs.get(key(m['home']), m['home']), clubs.get(key(m['away']), m['away']))] = {'asOfUTC': s['capturedAtUTC'], **m['odds']}
    return out


def mix(a, b, w):
    return [round(w * x + (1 - w) * y, 5) for x, y in zip(a, b)]


def shadows(vote_pct, odds, model):
    s = sum(vote_pct)
    v = [x / s for x in vote_pct]
    p = [x ** .9 for x in v]
    out = {'vote': [round(x, 5) for x in v], 'vote_pow090': [round(x / sum(p), 5) for x in p]}
    if model:
        out['current_model30_vote70'] = mix(model, v, .3)
    if odds:
        out.update(odds=odds, odds30_vote70=mix(odds, v, .3), odds50_vote50=mix(odds, v, .5))
    return out


def vote_fix(pct):
    """投票の偏りの補正。係数は第1528回までの投票と結果で決めた固定値（docs/improvement-candidates-ranked-2026-12-23.md の2番）。"""
    z = [max(x, 1e-6) ** .559 * math.exp(b) for x, b in zip(pct, (0, -.135, -.108))]
    return [round(x / sum(z), 5) for x in z]


def claude_model(rnd):
    """保存済みのClaudeモデルのみの確率（v2優先）。mini A/B は通し番号 1-10。"""
    for v in ('v2', 'v1'):
        f = next((x for x in (f'data/overseas/predictions/round_{rnd}_Claude_{v}.json', f'data/domestic/round_{rnd}/round_{rnd}_Claude_{v}.json') if os.path.exists(x)), None)
        if f:
            d = json.load(open(f, encoding='utf-8'))
            o = {(key(m['home_jp']), key(m['away_jp'])): [m['model'][k] for k in ('home', 'draw', 'away')]
                 for m in d.get('matches', []) if isinstance(m.get('model'), dict) and 'home_jp' in m}
            if o:
                return o, os.path.basename(f)
    return {}, None


def parse_results(page):
    t = tokens(page)
    heads = [i for i, x in enumerate(t) if x == 'toto:くじ結果']
    out = []
    for n, h in enumerate(heads):
        goal = '予想チーム' in t[max(0, h - 4):h]
        i, rows = h + 1, []
        while i < len(t) and t[i] == str(len(rows) + 1):
            j = i + 1
            if goal:
                name = []
                while j < len(t) and not re.fullmatch(r'\d+', t[j]):
                    name.append(t[j]); j += 1
                rows.append({'team': ' '.join(name), 'goals': int(t[j])})
                i = j + 2
            else:
                a, b = [], []
                while j < len(t) and not re.fullmatch(r'\d+－\d+', t[j]) and len(a) < 6:
                    a.append(t[j]); j += 1
                if j >= len(t) or not re.fullmatch(r'\d+－\d+', t[j]):
                    break
                g = [int(x) for x in t[j].split('－')]
                j += 1
                while j < len(t) and not re.fullmatch(r'[012]', t[j]):
                    b.append(t[j]); j += 1
                rows.append({'home': ' '.join(a), 'away': ' '.join(b), 'goals': g})
                i = j + 1
        out.append(rows)
    return out


def save_new(path, doc):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'x', encoding='utf-8') as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
    print('saved', path)


def collect(root, now, force):
    problems = []
    rounds = open_rounds(get(f'{RAK}/schedule/'))
    print('open rounds', rounds)
    odds, ostat, due = fd_saved_odds(root, now), {'saved': '週2回までの決まりのため、前に保存した値'}, fd_due(root, now)
    if due:
        fd_mark(root, now); ostat = {}
    for f in ('fixtures.csv', 'new_league_fixtures.csv') if due else ():
        try:
            o = load_odds(get(ODDS + f), now)
            odds.update(o); ostat[f] = f'ok ({len(o)}試合)'
        except RuntimeError as e:
            ostat[f] = f'fetch_failed: {e}'; problems.append(ostat[f])
    clubs = club_map()
    for r in rounds:
        d = f'{root}/snapshots/round_{r}'
        sched = parse_schedule(get(f'{RAK}/schedule/{r}/'))
        if not sched:
            problems.append(f'{r}: 日程を読めない'); continue
        dls = [p['deadline'] for p in sched if p['deadline'] and p['deadlineTimeKnown']]
        near = bool(dls) and min(dls) - now < dt.timedelta(hours=36)
        if not force and not near and glob.glob(f'{d}/{now:%Y%m%d}T*.json'):
            continue
        model, mfile = claude_model(r)
        prods = []
        for p in sched:
            if p['product'] not in PRODUCTS or not p['deadline'] or not p['deadlineTimeKnown']:
                problems.append(f'{r}: 商品か締切時刻が不明 {p["product"]}'); continue
            if dt.datetime.now(UTC) >= p['deadline']:
                continue
            cid, w = PRODUCTS[p['product']]
            q = {'product': p['product'], 'deadline': p['deadline'].isoformat(), 'fetchedAtUTC': dt.datetime.now(UTC).isoformat(timespec='seconds')}
            try:
                rows, at, issues = parse_votes(get(VOTE.format(c=cid, r=r)), w)
            except RuntimeError as e:
                rows, at, issues = None, None, [str(e)]
            if rows and not all(sum(x['pct']) > 0 for x in rows):
                print(f'{r} {p["product"]}: 発売直後で0票の試合あり。保存せず次回に取り直す'); continue
            exp = len(p['matches']) * (1 if w == 3 else 2)
            if rows is not None and len(rows) != exp:
                issues.append(f'行数 {len(rows)}、期待 {exp}'); rows = None
            q.update(status='ok' if rows and not issues else 'problem', pageDisplayAt=at, issues=issues)
            if issues:
                problems.append(f'{r} {p["product"]}: {issues}')
            q['matches'] = p['matches']
            if rows and w == 4:
                q['teams'] = [dict(team=m[s], matchNo=m['no'], **rows[2 * i + k]) for i, m in enumerate(p['matches']) for k, s in enumerate(('home', 'away'))]
            elif rows:
                for m, x in zip(q['matches'], rows):
                    h, a = clubs.get(key(m['home']), m['home']), clubs.get(key(m['away']), m['away'])
                    o = odds.get((h, a))
                    m.update(x, odds=o, shadows=shadows(x['pct'], o and o['prob'], model.get((key(m['home']), key(m['away'])))))
            prods.append(q)
        if prods:
            save_new(f'{d}/{now:%Y%m%dT%H%M%SZ}.json', {'round': r, 'kind': '研究用の並行記録（本番・買い目には使わない）', 'capturedAtUTC': now.isoformat(timespec='seconds'),
                     'oddsSource': ODDS, 'oddsStatus': ostat, 'modelFile': mfile, 'products': prods})
    return problems


def results(root):
    for d in sorted(glob.glob(f'{root}/snapshots/round_*')):
        r = int(d.rsplit('_', 1)[1]); out = f'{root}/results/round_{r}.json'
        if os.path.exists(out):
            continue
        rows = [x for x in parse_results(get(f'{RAK}/result/{r}/')) if x]
        if rows:
            save_new(out, {'round': r, 'source': f'{RAK}/result/{r}/', 'note': '90分の得点。楽天totoの単一ソース。', 'products': rows})


def team_records(root):
    """J1の全結果からホーム/アウェイ成績を作り直す（候補データ。本番の画面には自動で反映しない）。"""
    if not fd_just_fetched(root, dt.datetime.now(UTC)):
        return
    import refresh_j1_team_records as r
    ms = r.load(get(ODDS + 'new/JPN.csv'))
    if not ms:
        raise RuntimeError('J1の結果が0件（シーズン表記の変更の可能性）')
    f = f'{root}/team_records/j1_{ms[-1][0]:%Y%m%d}_{len(ms)}.json'
    if not os.path.exists(f):
        save_new(f, {'source': ODDS + 'new/JPN.csv', 'lastMatchDate': str(ms[-1][0]), 'matches': len(ms), 'note': 'J1リーグ戦のみ・90分。recentFormは新しい順、勝ち=1。', 'teams': r.records(ms)})


def score(root):
    det = []
    for f in sorted(glob.glob(f'{root}/results/round_*.json')):
        res = json.load(open(f, encoding='utf-8')); r = res['round']
        g = {(key(m['home']), key(m['away'])): m['goals'] for p in res['products'] for m in p if 'home' in m}
        last = {}
        for s in sorted(glob.glob(f'{root}/snapshots/round_{r}/*.json')):
            for p in json.load(open(s, encoding='utf-8'))['products']:
                if p['status'] == 'ok' and dt.datetime.fromisoformat(p['fetchedAtUTC']) < dt.datetime.fromisoformat(p['deadline']):
                    for m in p['matches']:
                        if 'shadows' in m:
                            m['shadows']['vote_fix'] = vote_fix(m['shadows']['vote'])
                            last[(key(m['home']), key(m['away']))] = (m, s)
        for k, (m, s) in last.items():
            if k in g:
                y = 0 if g[k][0] > g[k][1] else 1 if g[k][0] == g[k][1] else 2
                det.append({'round': r, 'home': m['home'], 'away': m['away'], 'outcome': 'HDA'[y], 'snapshot': os.path.basename(s),
                            'logloss': {n: round(-math.log(max(p[y], 1e-9)), 5) for n, p in m['shadows'].items()},
                            'hit': {n: int(max(range(3), key=p.__getitem__) == y) for n, p in m['shadows'].items()}})
    summ = {}
    for n in ('vote', 'vote_pow090', 'vote_fix', 'current_model30_vote70', 'odds', 'odds30_vote70', 'odds50_vote50'):
        x = [d for d in det if n in d['logloss']]
        if x:
            summ[n] = {'n': len(x), 'logloss': round(sum(d['logloss'][n] for d in x) / len(x), 4), 'hits': sum(d['hit'][n] for d in x)}
    same = [d for d in det if {'current_model30_vote70', 'odds30_vote70'} <= set(d['logloss'])]
    pair = {'n': len(same), 'rounds': len({d['round'] for d in same}),
            'gain_odds30_over_current': round(sum(d['logloss']['current_model30_vote70'] - d['logloss']['odds30_vote70'] for d in same) / len(same), 4) if same else None}
    doc = {'note': '締切前の最後の記録だけで採点。小さいほど良い。採用の判定はここでは行わない。母集団が方式ごとに違う場合があるので、比較は samePairs を見る。',
           'summary': summ, 'samePairs': pair, 'matches': det}
    new = json.dumps(doc, ensure_ascii=False, indent=1)
    f = f'{root}/scores.json'
    if det and (not os.path.exists(f) or open(f, encoding='utf-8').read() != new):
        open(f, 'w', encoding='utf-8').write(new); print('scored', len(det))


if __name__ == '__main__':
    a = argparse.ArgumentParser(); a.add_argument('--root', default='data/auto'); a.add_argument('--force', action='store_true'); a = a.parse_args()
    bad = []
    for step in (lambda: bad.extend(collect(a.root, dt.datetime.now(UTC), a.force)), lambda: results(a.root), lambda: team_records(a.root), lambda: score(a.root)):
        try:
            step()
        except RuntimeError as e:
            bad.append(str(e))
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    try:
        import auto_research
        for b in auto_research.run(a.root):  # 研究の失敗は知らせるだけ。収集は成功のまま
            print('RESEARCH', b)
    except Exception as e:
        print('RESEARCH', type(e).__name__, e)
    try:
        import collect_extra
        collect_extra.run(a.root)  # 追加データ。失敗は知らせるだけ
    except Exception as e:
        print('EXTRA PROBLEM', type(e).__name__, e)
    try:
        import shadow_compare
        print('SHADOW', len(shadow_compare.run(a.root)['matches']), '試合')  # 本番と別の方式の比較。失敗は知らせるだけ
    except Exception as e:
        print('SHADOW PROBLEM', type(e).__name__, e)
    try:
        import build_screen_rounds
        for b in build_screen_rounds.run()['problems']:  # 画面のデータ。使えない予想ファイルは知らせるだけ
            print('SCREEN PROBLEM', b)
    except Exception as e:
        print('SCREEN PROBLEM', type(e).__name__, e)
    for b in bad:
        print('PROBLEM', b)
    sys.exit(1 if bad else 0)
