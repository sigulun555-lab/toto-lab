#!/usr/bin/env python3
"""本番（Claude）の予想を作る共通スクリプト。配合の決まりはここだけに置く。

配合（12/27・12/28 ユーザー承認）:
  勝敗 = 締切前オッズ + 公式投票率
    80% + 20% … プレミア（第1685回から）、ブンデス（第1688回から）
    70% + 30% … J1のリーグ戦（第1693回以降）
    50% + 50% … FA杯（第1688回から）、J2・J3のリーグ戦（第1693回以降）
  それ以外（上より前の回、CL・国内のカップ戦、オッズが取れない試合） = モデル30% + 公式投票率70%
  GOAL3（12/28 ユーザー承認。割合は GOAL3_WEIGHT）
    プレミア・ブンデスと、第1690・1692回のCL = 締切前オッズから出した得点60% + 公式投票率40%（scripts/odds_goals.py）
    ほかの海外（FA杯、ほかの回のCL）とオッズが取れない海外の試合 = モデル60% + 投票40%、国内 = モデル50% + 投票50%
オッズ: football-data.co.uk の各社平均。無ければ ESPN（1社）。FA杯とJ1は ESPN だけ。
  J2・J3は FootyStats（1社。自動では取れないので、scripts/footystats_odds.py の説明どおりに取ったJSONを --jodds で渡す。渡さなければ従来の配合になり、注意が出る）。
国内の回（全試合がJリーグのクラブ）は自動で見分け、計算は scripts/domestic_model.py（単純ポアソン）を使う。
  保存先は data/domestic/round_<回>/、画面用の対戦表は data/domestic/fixtures/round_<回>.json（無ければ作る）。

使い方: python3 scripts/make_round_forecast.py <回> <v1|v2|v1_update_YYYYMMDD[_2]> [--dry] [--jodds <JSON>[,<JSON>]]
  v1 が保存済みの回を取り直すときは v1_update_YYYYMMDD（v1は書き換えない）
  --dry は保存せず表示だけ。保存は新規のみ（上書きしない）。締切後は作らない。"""
import datetime as dt, json, os, re, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import auto_collect as a, collect_extra as x, domestic_model as dom, footystats_odds as fs, odds_goals

ODDS_FROM = {'Premier League': 1685, 'Bundesliga': 1688, 'FA Cup': 1688, 'J1': 1693, 'J2': 1693, 'J3': 1693}
# ESPNの表記 → 名簿（auto_collect.club_map）の表記。同じものは書かない
ESPN_NAME = {'AFC Bournemouth': 'Bournemouth', 'Brighton & Hove Albion': 'Brighton', 'Coventry City': 'Coventry', 'Hull City': 'Hull', 'Ipswich Town': 'Ipswich', 'Leeds United': 'Leeds',
             'Manchester City': 'Man City', 'Manchester United': 'Man United', 'Newcastle United': 'Newcastle', 'Nottingham Forest': "Nott'm Forest", 'Tottenham Hotspur': 'Tottenham',
             'FC Cologne': 'FC Koln', '1. FC Union Berlin': 'Union Berlin', 'Bayer Leverkusen': 'Leverkusen', 'Borussia Dortmund': 'Dortmund', 'Borussia Mönchengladbach': "M'gladbach",
             'Eintracht Frankfurt': 'Ein Frankfurt', 'FC Augsburg': 'Augsburg', 'Hamburg SV': 'Hamburg', 'SC Freiburg': 'Freiburg', 'SC Paderborn 07': 'Paderborn', 'SV Elversberg': 'Elversberg',
             'TSG Hoffenheim': 'Hoffenheim', 'VfB Stuttgart': 'Stuttgart',
             'Barcelona': 'FC Barcelona', 'Bodo/Glimt': 'Bodø/Glimt', 'Como': 'Como 1907', 'Feyenoord Rotterdam': 'Feyenoord', 'Internazionale': 'Inter Milan', 'LASK Linz': 'LASK', 'Lens': 'RC Lens',
             'Lille': 'LOSC Lille', 'Napoli': 'SSC Napoli', 'Villarreal': 'Villarreal CF'}
ESPN_NAME.update(dom.ESPN)
# オッズの割合（残りが投票）。国内と海外で別々（12/28 ユーザー承認）。数字を変えるのはユーザーの承認後だけ
ODDS_WEIGHT = {'Premier League': .8, 'Bundesliga': .8, 'FA Cup': .5, 'J1': .7, 'J2': .5, 'J3': .5}
GOAL3_WEIGHT = {'海外': .6, '国内': .5}  # GOAL3の「オッズの得点」か「モデル」の割合（残りが投票）
GOAL3_ODDS = {'Premier League': None, 'Bundesliga': None, 'UCL': (1690, 1692)}  # GOAL3にオッズを使う大会と回（None＝全部の回）。CLは2つの回だけ（12/28 ユーザー承認）。J1は上乗せが見えず、入れない
OLD, OUT = 'モデル30%+投票70%', 'data/overseas/predictions'


def production_mix(rnd, competition, model, market, odds):
    """(確率, 使った配合, 注意) を返す。odds は勝・分・負の確率か None。"""
    target = int(rnd) >= ODDS_FROM.get(competition, 10 ** 9)
    if target and odds:
        w = ODDS_WEIGHT[competition]
        p, how, note = [w * o + (1 - w) * v for o, v in zip(odds, market)], f'オッズ{w:.0%}+投票{1 - w:.0%}', None
    else:
        p, how, note = [.3 * m + .7 * v for m, v in zip(model, market)], OLD, 'オッズが取れず従来の配合' if target else None
    return [round(x / sum(p), 4) for x in p], how, note


def uses_goal3_odds(rnd, competition):
    return competition in GOAL3_ODDS and (GOAL3_ODDS[competition] is None or int(rnd) in GOAL3_ODDS[competition])


def goal3_odds(rnd, competition, o):
    """オッズから出した各チームの得点（0/1/2/3点以上）。使えないときは None。1X2と合計点は同じ情報源のものを使う。"""
    for s in (o, (o or {}).get('latestESPN_recordOnly')) if uses_goal3_odds(rnd, competition) else ():
        t = (s or {}).get('total')
        if t:
            l = odds_goals.goals(s['prob'], t['over'], t['line'])
            return {'source': s.get('provider') or s.get('source') or 'ESPN', 'total': t, 'lambda': [round(z, 3) for z in l], 'home': dom.buckets(l[0]), 'away': dom.buckets(l[1])}


def espn_total(r):
    """ESPNの合計点のオッズ。両側そろわない・2.25のような線は使わない。"""
    try:
        v = [x.dec(r['total'][k]) for k in ('over', 'under')]; line = float(r['overUnder'])
        assert line * 2 == int(line * 2)
    except (KeyError, TypeError, ValueError, AssertionError):
        return None
    return {'line': line, 'odds': v, 'over': round(1 / v[0] / (1 / v[0] + 1 / v[1]), 5)}


def fill_from_detail(doc, league, now, days=10):
    """一覧にオッズが無いこれからの試合は、試合ごとのページから補う（試合中の値は使わない）。"""
    for e in doc.get('events', []):
        ko, c = dt.datetime.fromisoformat(e['date'].replace('Z', '+00:00')), e['competitions'][0]
        if now < ko < now + dt.timedelta(days=days) and not any(c.get('odds') or []):
            d = json.loads(a.get(x.ESPN.split('scoreboard')[0].format(l=league) + f"summary?event={e['id']}"))
            c['odds'] = [o for o in (d.get('odds') or []) + (d.get('pickcenter') or []) if str((o.get('provider') or {}).get('id')) == '100']
    return doc


def espn(comps, now):
    """{(大会, ホーム, アウェイ): オッズ}。取れない大会は飛ばし、状態に書く。"""
    out, bad = {}, []
    for l, c in x.LEAGUES.items():
        if c not in comps:
            continue
        try:
            for y, m in x.months(now, now + dt.timedelta(days=10)):
                doc = json.loads(a.get(x.ESPN.format(l=l, m=f'{y}{m:02}')))
                for r in x.espn_odds(fill_from_detail(doc, l, now) if c == 'J1' else doc, c, now):
                    out[(c, *(ESPN_NAME.get(r[k], r[k]) for k in ('home', 'away')))] = {'kickoffUTC': r['kickoffUTC'], 'provider': r['provider'], 'odds': r['odds'], 'prob': r['prob'], 'total': espn_total(r)}
        except (RuntimeError, ValueError, KeyError) as e:
            bad.append(f'{c} 取得失敗: {e}')
    return out, bad


def pick_odds(competition, pair, avg, single):
    """各社平均を優先し、無ければESPN。各社平均の表に無いFA杯は、同じ組み合わせのリーグ戦と取り違えないようESPNだけを見る。"""
    o = single.get((competition, *pair))
    if competition in ('Premier League', 'Bundesliga') and pair in avg:
        return {'source': 'football-data', **avg[pair], 'latestESPN_recordOnly': o}  # ESPNは取得時点の値。直前のけがなどの反映が早いかを比べるために残す
    return o and {'source': 'ESPN', **o}  # FootyStats の値は自分の source を持つ


def fixture_table(sched, dl):
    """画面・他のAIが使う対戦表。toto13（無ければ mini A＋B）の番号でそろえ、外にあるGOAL3の試合は後ろに足す。"""
    P = {p['product']: p['matches'] for p in sched}; pk = lambda m: (m['home'], m['away'])
    L = list(P.get('toto') or P.get('mini toto A組', []) + P.get('mini toto B組', [])); n = len(L)
    L += [m for m in P.get('totoGOAL3', []) if pk(m) not in {pk(x) for x in L}]
    at = lambda k, lo=0: [next(i for i, x in enumerate(L) if i >= lo and pk(x) == pk(m)) + 1 for m in P.get(k, [])]
    return {'deadlineJST': dl.astimezone(a.JST).isoformat(), 'products': list(P), 'miniA': at('mini toto A組'), 'miniB': at('mini toto B組', 0 if 'toto' in P else len(P.get('mini toto A組', []))), 'goal3': at('totoGOAL3'),
            'matches': [{'matchNumber': i + 1, 'date': m['date'], 'home_jp': m['home'], 'away_jp': m['away'], **({'goal3Only': True} if i >= n else {})} for i, m in enumerate(L)]}


def main():
    rnd, ver, dry = sys.argv[1], sys.argv[2], '--dry' in sys.argv
    assert re.fullmatch(r'v[12](_update_\d{8}(_\d)?)?', ver), ver
    now = dt.datetime.now(dt.timezone.utc)
    sched = [p for p in a.parse_schedule(a.get(f'{a.RAK}/schedule/{rnd}/')) if p['product'] in a.PRODUCTS]
    assert sched and all(p['deadline'] and p['deadlineTimeKnown'] for p in sched), '日程か締切を読めない'
    dl = min(p['deadline'] for p in sched)
    assert now < dl, f'締切後（{dl}）なので作らない'
    M, warn = dom.predict_round([(m['home'], m['away'], m['date']) for p in sched for m in p['matches']], now.astimezone(a.JST).date())
    domestic = M is not None
    gw = GOAL3_WEIGHT['国内' if domestic else '海外']; gmix = f'モデル{gw:.0%}+投票{1 - gw:.0%}'
    if not domestic:
        with tempfile.TemporaryDirectory() as t:
            f = os.path.join(t, 'm.json')
            subprocess.run([sys.executable, 'scripts/overseas_predict_round.py', rnd, f], check=True, stdout=subprocess.DEVNULL)
            M = {(a.key(m['home_jp']), a.key(m['away_jp'])): m for m in json.load(open(f, encoding='utf-8'))['matches']}
    odds, ostat = {}, 'ok'
    try:
        odds = a.load_odds(a.get(a.ODDS + 'fixtures.csv').lstrip('\ufeff'), now)
    except RuntimeError as e:
        ostat = f'取得失敗: {e}'
    single, bad = espn({'J1'} if domestic else {c for c, r0 in ODDS_FROM.items() if int(rnd) >= r0 and c not in ('J1', 'J2', 'J3')} | {'UCL'}, now)  # CLは記録だけで、配合には使わない
    if '--jodds' in sys.argv:
        for f in sys.argv[sys.argv.index('--jodds') + 1].split(','):
            o, w = fs.parse(json.load(open(f, encoding='utf-8')), now.astimezone(a.JST).date())
            single.update(o); warn += w
    clubs, prods, raw = a.club_map(), {}, {}
    for p in sched:
        c, w = a.PRODUCTS[p['product']]
        rows, at, issues = a.parse_votes(a.get(a.VOTE.format(c=c, r=rnd)), w)
        assert rows and not issues and len(rows) == len(p['matches']) * (1 if w == 3 else 2), (p['product'], '投票率を読めない', issues)
        assert all(sum(x['votes']) > 0 for x in rows), (p['product'], '0票の試合がある')
        raw[p['product']] = {'displayed': at, 'votes': [x['votes'] for x in rows]}
        out = []
        for i, m in enumerate(p['matches']):
            k = (a.key(m['home']), a.key(m['away'])); q = M[k]
            r = {'no': m['no'], 'home_jp': m['home'], 'away_jp': m['away'], 'competition': q.get('competition') or ('Premier League' if int(rnd) == 1685 else None)}  # 1685回の対戦表には大会名が無い（全部プレミア）
            if w == 4:
                o = pick_odds(r['competition'], (clubs.get(k[0]), clubs.get(k[1])), odds, single) if not domestic else None
                og = goal3_odds(rnd, r['competition'], o)
                r.update(oddsGoals=og, mix=gmix.replace('モデル', 'オッズの得点') if og else gmix)
                if uses_goal3_odds(rnd, r['competition']) and not og:
                    warn.append(f"GOAL3 {m['no']} {m['home']}: オッズの得点が作れず、モデルを使用")
                for j, s in enumerate(('home', 'away')):
                    v = rows[2 * i + j]['votes']; mk = [x / sum(v) for x in v]; b = [gw * x + (1 - gw) * y for x, y in zip((og or q['goal3'])[s], mk)]
                    r[s] = {'model': q['goal3'][s], 'votes': v, 'market': [round(x, 4) for x in mk], 'claude': [round(x / sum(b), 4) for x in b]}
            else:
                v = rows[i]['votes']; mk = [x / sum(v) for x in v]; mo = [q['model'][z] for z in ('home', 'draw', 'away')]
                o = pick_odds(r['competition'], q['clubs'] if domestic else (clubs.get(k[0]), clubs.get(k[1])), odds, single)
                pr, how, note = production_mix(rnd, r['competition'], mo, mk, o and o['prob'])
                r.update(model=dict(zip(('home', 'draw', 'away'), mo)), votes=v, market=[round(x, 4) for x in mk], bookmakerOdds=o, claude=pr, mix=how)
                r['previousMix_recordOnly'] = production_mix(0, None, mo, mk, None)[0]
                if note:
                    r['note'] = note; warn.append(f"{p['product']} {m['no']} {m['home']}: {note}")
            out.append(r)
        prods[p['product']] = out
    main_p = prods.get('toto') or [dict(x) for n in ('mini toto A組', 'mini toto B組') for x in prods.get(n, [])]
    doc = {'round': int(rnd), 'version': ver, 'deadlineJST': dl.astimezone(a.JST).strftime('%Y-%m-%d %H:%M'), 'author': 'Claude',
           'savedAt': now.isoformat(timespec='seconds'), 'marketDisplayed': {k: v['displayed'] for k, v in raw.items()}, 'oddsSource': [a.ODDS, 'site.api.espn.com', 'footystats.org（J2・J3）'], 'oddsStatus': {'football-data': ostat, 'ESPN': bad or 'ok'},
           'method': f'勝敗は、プレミア（1685回〜）・ブンデスとFA杯（1688回〜）がオッズ＋投票（割合は mix）、それ以外は{OLD}。GOAL3は、プレミア・ブンデス（とCLの第1690・1692回）がオッズから出した得点{gw:.0%}＋投票{1 - gw:.0%}、ほかは{gmix}。試合ごとの配合は mix' if not domestic else f'国内。勝敗は、J1〜J3のリーグ戦がオッズ＋投票（割合は mix）、カップ戦・オッズの無い試合は{OLD}。GOAL3は{gmix}。モデルはJリーグ公式の結果からの単純ポアソン。試合ごとの配合は mix', 'warnings': warn,
           'matches': [{'matchNumber': i + 1, **x} for i, x in enumerate(main_p)], 'products': prods}
    for n, ms in prods.items():
        print('##', n)
        for m in ms:
            print(m['no'], m['home_jp'], m['away_jp'], *([m['claude'], m['mix'], (m['bookmakerOdds'] or {}).get('source', 'オッズなし'), '従来なら', m['previousMix_recordOnly'], m.get('note', '')] if 'claude' in m else [m['home']['claude'], m['away']['claude'], m['mix']]))
    print('注意', warn or 'なし')
    if not dry:
        out, mk = (f'data/domestic/round_{rnd}',) * 2 if domestic else (OUT, 'data/overseas/market')
        os.makedirs(out, exist_ok=True)
        if domestic and not os.path.exists(f'data/domestic/fixtures/round_{rnd}.json'):
            os.makedirs('data/domestic/fixtures', exist_ok=True); t = fixture_table(sched, dl)
            for m in t['matches']:
                m['competition'] = M[a.key(m['home_jp']), a.key(m['away_jp'])]['competition']
            json.dump(t, open(f'data/domestic/fixtures/round_{rnd}.json', 'x', encoding='utf-8'), ensure_ascii=False, indent=1)
        json.dump({'round': int(rnd), 'fetchedAtUTC': doc['savedAt'], 'products': raw}, open(f'{mk}/round_{rnd}_{"market_" if domestic else ""}{ver}_{now:%Y%m%dT%H%MZ}.json', 'x', encoding='utf-8'), ensure_ascii=False, indent=1)
        json.dump(doc, open(f'{out}/round_{rnd}_Claude_{ver}.json', 'x', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('保存', f'{out}/round_{rnd}_Claude_{ver}.json')


if __name__ == '__main__':
    main()
