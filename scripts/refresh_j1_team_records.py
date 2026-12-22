#!/usr/bin/env python3
"""J1の全結果から、エンジン用のホーム/アウェイ成績と直近5試合を作る（リーグ戦のみ、90分）。
使い方: refresh_j1_team_records.py <JPN.csv か ->（- なら football-data.co.uk から取得） <出力JSON> [その日より前 YYYY-MM-DD]
出力は候補データ。本番の画面へ反映するかどうかは別に判断する。"""
import csv, datetime as dt, io, json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
K = {'Avispa Fukuoka': 'fukuoka', 'Cerezo Osaka': 'osaka', 'Chiba': 'chiba', 'FC Tokyo': 'fc_tokyo', 'Gamba Osaka': 'gamba', 'Kashima Antlers': 'kashima', 'Kashiwa Reysol': 'kashiwa',
     'Kawasaki Frontale': 'kawasaki', 'Kyoto': 'kyoto', 'Machida': 'machida', 'Mito': 'mito', 'Nagoya Grampus': 'nagoya', 'Okayama': 'okayama', 'Sanfrecce Hiroshima': 'hiroshima',
     'Shimizu S-Pulse': 'shimizu', 'Urawa Reds': 'urawa', 'V-Varen Nagasaki': 'nagasaki', 'Verdy': 'verdy', 'Vissel Kobe': 'kobe', 'Yokohama F. Marinos': 'yokohama'}


def load(text, season='2026/2027'):
    out = []
    for r in csv.DictReader(io.StringIO(text)):
        if r['Season'] == season and r['League'].strip() == 'J1 League' and r['HG']:
            out.append((dt.datetime.strptime(r['Date'], '%d/%m/%Y').date(), K[r['Home']], K[r['Away']], int(r['HG']), int(r['AG'])))
    return sorted(out)


def records(ms, before=None):
    z = lambda: dict(wins=0, losses=0, draws=0, goalsFor=0, goalsAgainst=0)
    T = {k: dict(home=z(), away=z(), form=[]) for k in K.values()}
    for d, h, a, g, c in ms:
        if before and d >= before: continue
        for t, s, x, y in ((h, 'home', g, c), (a, 'away', c, g)):
            v = T[t][s]; v['wins' if x > y else 'draws' if x == y else 'losses'] += 1; v['goalsFor'] += x; v['goalsAgainst'] += y; T[t]['form'].append(int(x > y))
    for v in T.values():
        v['totalMatches'] = len(v['form']); v['recentForm'] = v.pop('form')[-5:][::-1]
    return T


if __name__ == '__main__':
    if sys.argv[1] == '-':
        import auto_collect
        text = auto_collect.get('https://football-data.co.uk/new/JPN.csv')
    else:
        text = open(sys.argv[1], encoding='utf-8-sig').read()
    ms = load(text); b = dt.date.fromisoformat(sys.argv[3]) if len(sys.argv) > 3 else None; T = records(ms, b)
    use = [m for m in ms if not b or m[0] < b]
    json.dump({'source': 'https://football-data.co.uk/new/JPN.csv', 'lastMatchDateUTC': str(use[-1][0]), 'matches': len(use), 'note': 'J1リーグ戦のみ。recentFormは新しい順、勝ち=1。', 'teams': T}, open(sys.argv[2], 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(len(use), 'matches, last', use[-1][0])
