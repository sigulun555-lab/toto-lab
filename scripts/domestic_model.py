#!/usr/bin/env python3
"""国内（J1〜J3）の計算（12/27 ユーザー承認で、画面の国内エンジンから差し替え）。標準ライブラリのみ。
Jリーグ公式の結果（data/auto/jleague/、自動収集）から、攻撃力・守備力の単純ポアソンを作る。半減期480日・6得点ぶん平均に引き寄せ（検証と同じ設定。auto_research.fit）。
使い方: python3 scripts/domestic_model.py <ホーム> <アウェイ> [YYYY-MM-DD]（その日より前の結果だけで計算）"""
import datetime as dt, glob, json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import auto_collect as a, auto_research as R

# totoの略称で、正式名の一部になっていないもの
SHORT = {'C大阪': 'セレッソ大阪', 'G大阪': 'ガンバ大阪', '川崎F': '川崎フロンターレ', '横浜FM': '横浜F・マリノス', '東京V': '東京ヴェルディ', '札幌': '北海道コンサドーレ札幌', '栃木C': '栃木シティ', '栃木': '栃木SC',
         '大宮': 'RB大宮アルディージャ', '岩手': 'いわてグルージャ盛岡', 'YS横浜': 'Y.S.C.C.横浜', '滋賀': 'レイラック滋賀FC'}
RENAMED = {'大宮アルディージャ': 'RB大宮アルディージャ'}
# ESPNの表記（J1、2026-27の20クラブ）
ESPN = {'Avispa Fukuoka': 'アビスパ福岡', 'Cerezo Osaka': 'セレッソ大阪', 'FC Tokyo': 'FC東京', 'Fagiano Okayama': 'ファジアーノ岡山', 'Gamba Osaka': 'ガンバ大阪', 'JEF United Ichihara-Chiba': 'ジェフユナイテッド千葉',
        'Kashima Antlers': '鹿島アントラーズ', 'Kashiwa Reysol': '柏レイソル', 'Kawasaki Frontale': '川崎フロンターレ', 'Kyoto Sanga': '京都サンガF.C.', 'Machida Zelvia': 'FC町田ゼルビア', 'Mito Hollyhock': '水戸ホーリーホック',
        'Nagoya Grampus': '名古屋グランパス', 'Sanfrecce Hiroshima': 'サンフレッチェ広島', 'Shimizu S-Pulse': '清水エスパルス', 'Tokyo Verdy 1969': '東京ヴェルディ', 'Urawa Red Diamonds': '浦和レッズ',
        'V-Varen Nagasaki': 'V・ファーレン長崎', 'Vissel Kobe': 'ヴィッセル神戸', 'Yokohama F. Marinos': '横浜F・マリノス'}

HIST = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data/history')


def one(s):
    return RENAMED.get(a.key(s), a.key(s))


def load(root='data/auto'):
    """日程と結果の全試合。名前は正式名（全角・空白をそろえた形）。"""
    out = []
    # J2・J3百年構想リーグ（2026年2〜6月、400試合）は12/27にユーザー承認で追加。league は 'j2j3'
    for f in sorted(glob.glob(f'{root}/jleague/j*.json')) + sorted(glob.glob(f'{HIST}/j2j3_100y/*.json')):
        for m in json.load(open(f, encoding='utf-8'))['matches']:
            out.append({**m, 'day': dt.date.fromisoformat(m['date']), 'home': one(m['home']), 'away': one(m['away'])})
    assert out, 'Jリーグの結果が無い'
    return out


def club(name, teams):
    """totoの表記 → 正式名。Jリーグのクラブでない・1つに決まらないときは None。"""
    s = one(name)
    if s in SHORT or s in teams:
        return SHORT.get(s, s)
    h = [t for t in teams if s in t]
    return h[0] if len(h) == 1 else None


class Model:
    def __init__(self, matches, day):
        """day より前に終わった試合だけで学習する。"""
        self.day = day
        tr = [(m['day'], m['home'], m['away'], *m['score'], None) for m in matches if m['state'] == 'game-over' and None not in m['score'] and m['day'] < day]
        assert len(tr) >= 300, f'学習できる試合が少ない（{len(tr)}）'
        self.n, self.last = len(tr), max(m[0] for m in tr)
        self.A, self.D, self.mh, self.ma = R.fit(tr, day)
        self.known = {t for m in tr for t in m[1:3]}

    def predict(self, home, away):
        lh, la = self.mh * self.A[home] * self.D[away], self.ma * self.A[away] * self.D[home]
        p = R.outcome(lh, la)
        return {'lambda': [round(lh, 3), round(la, 3)], 'model': dict(zip(('home', 'draw', 'away'), (round(x, 4) for x in p))), 'goal3': {'home': buckets(lh), 'away': buckets(la)}}


def buckets(lam):
    p = [math.exp(-lam) * lam ** k / math.factorial(k) for k in range(3)]
    return [round(x, 4) for x in p + [1 - sum(p)]]


def fixture_league(matches, home, away, mmdd, near):
    """公式日程で同じ対戦・同じ日のリーグ戦を探し、J1・J2・J3 を返す。無ければ（カップ戦・日付違いなど）None。"""
    h = {m['league'].upper() for m in matches if (m['home'], m['away']) == (home, away) and (m['day'].month, m['day'].day) == tuple(map(int, mmdd.split('/'))) and abs((m['day'] - near).days) < 60}
    return h.pop() if len(h) == 1 else None


def predict_round(pairs, day, matches=None):
    """pairs: [(ホーム, アウェイ, 'MM/DD')]。totoの表記で渡す。{(key, key): 予想} と注意を返す。1つも国内でなければ (None, [])。"""
    matches = matches or load()
    teams = {m[k] for m in matches for k in ('home', 'away')}
    J = {(h, w): (club(h, teams), club(w, teams)) for h, w, _ in pairs}
    if not any(x for v in J.values() for x in v):
        return None, []
    lost = [h if not v[0] else w for (h, w), v in J.items() if None in v]
    assert not lost, f'国内と海外が混ざった回か、名前を照合できないチーム: {lost}'
    m, out, warn = Model(matches, day), {}, []
    for h, w, d in pairs:
        H, W = J[h, w]; lg = fixture_league(matches, H, W, d, day)
        if not lg:
            warn.append(f'{h}−{w}: 公式のリーグ戦の日程に無い（カップ戦か日付の違い）。従来の配合')
        for n, t in ((h, H), (w, W)):
            if t not in m.known:
                warn.append(f'{n}: 結果が1試合も無く、平均的なチームとして計算')
        out[a.key(h), a.key(w)] = {**m.predict(H, W), 'competition': lg or '国内（リーグ戦以外）', 'clubs': (H, W)}
    if (day - m.last).days > 14:
        warn.append(f'最後の結果が {m.last} で古い（中断期間なら問題なし）')
    return out, list(dict.fromkeys(warn))


if __name__ == '__main__':
    M = load(); T = {m[k] for m in M for k in ('home', 'away')}
    H, W = (club(x, T) for x in sys.argv[1:3])
    m = Model(M, dt.date.fromisoformat(sys.argv[3]) if len(sys.argv) > 3 else dt.datetime.now(a.JST).date())
    print(H, W, m.predict(H, W), f'学習 {m.n}試合、最後 {m.last}')
