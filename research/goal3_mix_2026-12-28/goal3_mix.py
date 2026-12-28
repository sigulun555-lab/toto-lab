#!/usr/bin/env python3
"""GOAL3の「計算」と「投票」の割合を、過去の公式投票と結果で比べる（記録用。本番は変えない）。
国内は本番の国内計算（締切日より前の試合だけで学習）。海外はプレミアとブンデスだけ（football-data.co.uk、同じ単純ポアソン。本番の海外計算とは細部が違う）。
使い方: python3 research/goal3_mix_2026-12-28/goal3_mix.py  （要 numpy）"""
import datetime as dt, json, math, os, re, sys
import numpy as np
sys.path.insert(0, 'scripts')
import auto_collect as a, auto_research as R, domestic_model as D

EN = {'バイエルン ミュンヘン': 'Bayern Munich', 'ＳＣフライブルク': 'Freiburg', 'アイントラハト フランクフルト': 'Ein Frankfurt', 'シュツットガルト': 'Stuttgart',
      'ボルシア メンヘングラードバッ': "M'gladbach", 'ＦＣアウグスブルク': 'Augsburg', 'ホッフェンハイム': 'Hoffenheim', 'バイヤー レヴァークーゼン': 'Leverkusen', 'ＲＢライプツィヒ': 'RB Leipzig',
      'ボーフム': 'Bochum', 'ＦＳＶマインツ０５': 'Mainz', 'ボルシア ドルトムント': 'Dortmund', 'シャルケ０４': 'Schalke 04', 'ヴェルダー ブレーメン': 'Werder Bremen', 'ＶｆＬヴォルフスブルク': 'Wolfsburg',
      'ハンブルガー': 'Hamburg', 'ハイデンハイム': 'Heidenheim', 'ホルスタイン キール': 'Holstein Kiel', 'ウニオン ベルリン': 'Union Berlin', '１．ＦＣケルン': 'FC Koln', 'ダルムシュタット': 'Darmstadt',
      'ＦＣザンクトパウリ': 'St Pauli', 'ヘルタ ベルリン': 'Hertha', 'ＳＣパーダーボルン': 'Paderborn', 'エルフェアスベルク': 'Elversberg',
      'リヴァプール': 'Liverpool', 'トテナム ホットスパー': 'Tottenham', 'アーセナル': 'Arsenal', 'アストン ヴィラ': 'Aston Villa', 'クリスタル パレス': 'Crystal Palace',
      'ブライトンアンドホーヴアルビオ': 'Brighton', 'マンチェスター シティ': 'Man City', 'チェルシー': 'Chelsea', 'ウェストハム ユナイテッド': 'West Ham', 'マンチェスター ユナイテッド': 'Man United',
      'ＡＦＣボーンマウス': 'Bournemouth', 'ニューカッスル ユナイテッド': 'Newcastle', 'ノッティンガム フォレスト': "Nott'm Forest", 'フラム': 'Fulham', 'ブレントフォード': 'Brentford',
      'ウルヴァーハンプトン ワンダラ': 'Wolves', 'サウザンプトン': 'Southampton', 'レスター シティ': 'Leicester', 'バーンリーＦＣ': 'Burnley', 'シェフィールド ユナイテッド': 'Sheffield United',
      'エヴァートン': 'Everton', 'リーズ ユナイテッド': 'Leeds', 'ルートン タウン': 'Luton', 'イプスウィッチ タウン': 'Ipswich', 'サンダーランド': 'Sunderland', 'コヴェントリー シティ': 'Coventry', 'ハル シティ': 'Hull'}

J = D.load('data/auto'); jt = {m['home'] for m in J}
F = {}
for lg in ('E0', 'D1'):
    F[lg] = [m for s in R.SEASONS for m in R.read_matches(a.get(f'https://www.football-data.co.uk/mmz4281/{s}/{lg}.csv'))]

rows, skip, cache = [], {}, {}
def fit(key, tr, day):
    if (key, day) not in cache: cache[key, day] = R.fit(tr, day)
    return cache[key, day]
def lack(why): skip[why] = skip.get(why, 0) + 1

for line in open('data/history/official_votes_results.jsonl'):
    x = json.loads(line); v = x['votes'].get('totoGOAL3'); t = x['results'][-1] if x['results'] else []
    if not v or len(t) != 6 or 'team' not in t[0]: continue
    day = dt.date(*map(int, re.match(r'(\d+)年(\d+)月(\d+)日', v['at']).groups()))
    for k in range(3):
        h, aw = t[2 * k]['team'], t[2 * k + 1]['team']
        jh, ja = D.club(h, jt), D.club(aw, jt)
        if jh and ja:
            area = '国内'
            tr = [(m['day'], m['home'], m['away'], *m['score'], None) for m in J if m['state'] == 'game-over' and None not in m['score'] and m['day'] < day]
            home, away, key = jh, ja, 'J'
        elif h in EN and aw in EN:
            home, away = EN[h], EN[aw]; area = '海外（英独）'
            lg = next((l for l in F if any(m[1] == home for m in F[l]) and any(m[2] == away for m in F[l])), None)
            if not lg: lack('英独の同じリーグでない'); continue
            tr = [m for m in F[lg] if m[0] < day]; key = lg
        else: lack('代表戦・他の国など'); continue
        if len(tr) < 300: lack(f'{area}: 学習の試合が足りない'); continue
        A, De, mh, ma = fit(key, tr, day)
        known = {t_ for m in tr for t_ in m[1:3]}
        if home not in known or away not in known: lack(f'{area}: 過去の成績が無いチーム'); continue
        for i, lam in enumerate((mh * A[home] * De[away], ma * A[away] * De[home])):
            c = np.array(v['counts'][2 * k + i], float)
            p = [math.exp(-lam) * lam ** g / math.factorial(g) for g in range(3)]
            rows.append((area, x['round'], day, np.array(p + [1 - sum(p)]), c / c.sum(), min(3, t[2 * k + i]['goals']), lam, t[2 * k + i]['goals']))

W = [i / 10 for i in range(11)]
def report(name, rs):
    y = np.array([r[5] for r in rs]); M = np.array([r[3] for r in rs]); V = np.array([r[4] for r in rs])
    loss = {w: -np.log(np.clip((w * M + (1 - w) * V)[np.arange(len(y)), y], 1e-9, 1)) for w in W}
    hit = {w: np.mean((w * M + (1 - w) * V).argmax(1) == y) for w in W}
    rounds = np.array([r[1] for r in rs]); U = np.unique(rounds); idx = [np.where(rounds == u)[0] for u in U]
    rng = np.random.default_rng(1); S = [np.concatenate([idx[i] for i in rng.integers(0, len(U), len(U))]) for _ in range(4000)]
    print(f'\n## {name}: {len(y)}枠（{len(y)//2}試合、{len(U)}回）{min(r[2] for r in rs)}〜{max(r[2] for r in rs)}')
    print('計算の得点の平均 %.2f / 実際 %.2f' % (np.mean([r[6] for r in rs]), np.mean([r[7] for r in rs])))
    print('実際の割合', (np.bincount(y, minlength=4) / len(y)).round(3), '投票', V.mean(0).round(3), '計算', M.mean(0).round(3))
    for w in W:
        d = loss[.3] - loss[w]; lo, hi = np.percentile([d[s].mean() for s in S], [2.5, 97.5])
        print(f'計算{int(w*100):3d}% 投票{100-int(w*100):3d}%  損失 {loss[w].mean():.4f}  今との差 {d.mean():+.4f} [{lo:+.4f}, {hi:+.4f}]  本命的中 {hit[w]*100:.1f}%')

for area in ('国内', '海外（英独）'):
    rs = sorted([r for r in rows if r[0] == area], key=lambda r: r[2])
    report(area, rs)
    n = len(rs) // 2
    report(area + ' 前半', rs[:n]); report(area + ' 後半', rs[n:])
report('全部', rows)
print('\n使わなかった試合:', skip)
