import csv, datetime as dt, io, json, os, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'scripts'))
import auto_collect as a


def page(*xs): return ''.join(f'<p>{x}</p>' for x in xs)


class T(unittest.TestCase):
    def test_open_rounds_ignores_not_on_sale(self):
        p = page('第1684回', 'x', '12月29日(火)', '販売中', '第1685回', 'x', '01月01日(金)', '販売前')
        self.assertEqual(a.open_rounds(p), [1684])

    def test_schedule_deadline_and_split_names(self):
        p = page('mini toto A組', 'totoGOAL3', '販売予定／払戻日', '販売開始日', '2026年12月19日(土)', '2026年12月26日(土)', '(ネット19:00)', '指定試合（ホームvsアウェイ）',
                 '12/26', '-', '1', 'アストン', 'ヴィラ', 'VS', 'リーズ', 'ユナイテッド', 'mini toto A組', 'totoGOAL3', '販売開始日', '2026年12月19日(土)', '2026年12月26日(土)', '(ネット19:00)')
        s = a.parse_schedule(p)
        self.assertEqual([x['product'] for x in s], ['mini toto A組', 'totoGOAL3'])
        self.assertEqual(s[0]['deadline'].isoformat(), '2026-12-26T19:00:00+09:00')
        self.assertEqual(s[0]['matches'], [{'no': 1, 'date': '12/26', 'home': 'アストン ヴィラ', 'away': 'リーズ ユナイテッド'}])

    def test_vote_fix(self):
        p = a.vote_fix([.7, .2, .1])
        self.assertAlmostEqual(sum(p), 1, 4); self.assertLess(p[0], .7); self.assertGreater(p[2], .1)

    def test_research_payouts(self):
        import auto_research as r
        g = page('等級別当せん金', '等', '当せん金', '当せん口数', '次回への繰越金', '1等', '10,970円', '244口', '0円', '当せん条件')
        self.assertEqual(r.parse_payouts(g), [[['1等', 10970, 244, 0]]])

    def test_research_model(self):
        import auto_research as r
        d = dt.date(2026, 1, 1); tr = [(d, 'X', 'Y', 3, 0, None), (d, 'Y', 'X', 0, 3, None)] * 20
        A, D, h, w = r.fit(tr, dt.date(2026, 2, 1))
        p = r.outcome(h * A['X'] * D['Y'], w * A['Y'] * D['X'])
        self.assertAlmostEqual(sum(p), 1, 6); self.assertGreater(p[0], p[2])

    def test_votes_reject_partial(self):
        c = lambda n, p: f'{n}<br> （{p}%）'
        self.assertEqual(a.parse_votes(c('1,000', 50) + c(600, 30) + c(400, 20), 3)[0], [{'votes': [1000, 600, 400], 'pct': [50, 30, 20]}])
        self.assertIsNone(a.parse_votes(c(1, 50) + c(1, 50), 3)[0])

    def test_odds_skip_started_and_normalise(self):
        t = 'HomeTeam,AwayTeam,Date,Time,AvgH,AvgD,AvgA\nA,B,26/12/2026,15:00,2,4,4\nC,D,20/12/2026,15:00,2,4,4\nE,F,26/12/2026,15:00,,,\n'
        o = a.load_odds(t, dt.datetime(2026, 12, 22, tzinfo=a.UTC))
        self.assertEqual(list(o), [('A', 'B')]); self.assertAlmostEqual(sum(o['A', 'B']['prob']), 1, 4)

    def test_shadow_mix(self):
        s = a.shadows([60, 20, 20], [.5, .25, .25], [.4, .3, .3])
        self.assertEqual(s['odds30_vote70'], [.57, .215, .215]); self.assertEqual(s['current_model30_vote70'], [.54, .23, .23])
        self.assertNotIn('odds', a.shadows([60, 20, 20], None, None))

    def test_results_and_scoring_use_last_pre_deadline_snapshot(self):
        r = a.parse_results(page('アウェイ', 'toto:くじ結果', '1', 'ハル', 'シティ', '2－2', 'リーズ', '0', 'No', '予想チーム', '得点', 'toto:くじ結果', '1', 'ハル', 'シティ', '4', '3'))
        self.assertEqual(r, [[{'home': 'ハル シティ', 'away': 'リーズ', 'goals': [2, 2]}], [{'team': 'ハル シティ', 'goals': 4}]])
        with tempfile.TemporaryDirectory() as d:
            a.save_new(f'{d}/results/round_1.json', {'round': 1, 'products': r})
            for n, at, p in ((1, '2026-12-26T09:00:00+00:00', [.2, .4, .4]), (2, '2026-12-26T11:00:00+00:00', [0, 1, 0])):
                a.save_new(f'{d}/snapshots/round_1/{n}.json', {'products': [{'status': 'ok', 'fetchedAtUTC': at, 'deadline': '2026-12-26T19:00:00+09:00',
                           'matches': [{'home': 'ハル シティ', 'away': 'リーズ', 'shadows': {'vote': p}}]}]})
            a.score(d)
            self.assertEqual(json.load(open(f'{d}/scores.json'))['summary']['vote'], {'n': 1, 'logloss': .9163, 'hits': 1})


    def test_j1_records(self):
        import refresh_j1_team_records as r
        t = 'League,Season,Date,Home,Away,HG,AG\nJ1 League,2026/2027,07/08/2026,Machida,Mito,2,1\nJ1 League,2026/2027,14/08/2026,Mito,Machida,0,0\n'
        x = r.records(r.load(t))['machida']
        self.assertEqual((x['home']['wins'], x['away']['draws'], x['home']['goalsFor'], x['totalMatches'], x['recentForm']), (1, 1, 2, 2, [0, 1]))


if __name__ == '__main__':
    unittest.main()
