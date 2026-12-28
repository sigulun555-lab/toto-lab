import json, os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'scripts'))
import datetime as dt
import auto_collect as a, domestic_model as dom, footystats_odds as fs, make_round_forecast as f
MO, MK, OD = [.6, .2, .2], [.4, .3, .3], [.5, .3, .2]


class T(unittest.TestCase):
    def test_new_mix_start_round_per_competition(self):
        e8, e7, e5 = ([.48, .3, .22], 'オッズ80%+投票20%', None), ([.47, .3, .23], 'オッズ70%+投票30%', None), ([.45, .3, .25], 'オッズ50%+投票50%', None)
        for r, c, e in ((1685, 'Premier League', e8), (1687, 'Premier League', e8), (1688, 'Bundesliga', e8), (1693, 'J1', e7),
                        (1688, 'FA Cup', e5), (1693, 'J2', e5), (1693, 'J3', e5)):
            self.assertEqual(f.production_mix(r, c, MO, MK, OD), e)
        for r, c in ((1684, 'Premier League'), (1687, 'Bundesliga'), (1687, 'FA Cup'), (1690, 'UCL'), (1692, 'J1'), (1692, 'J2'), (1700, '国内（リーグ戦以外）'), (1700, None)):
            self.assertEqual(f.production_mix(r, c, MO, MK, OD), ([.46, .27, .27], f.OLD, None))

    def test_pick_odds(self):
        pair = ('Fulham', 'Brighton'); avg = {pair: {'prob': [1, 0, 0]}}
        one = {('Premier League', *pair): {'prob': [0, 1, 0]}, ('FA Cup', *pair): {'prob': [0, 0, 1]}}
        self.assertEqual(f.pick_odds('Premier League', pair, avg, one)['source'], 'football-data')
        self.assertEqual(f.pick_odds('Premier League', pair, {}, one)['prob'], [0, 1, 0])
        self.assertEqual(f.pick_odds('FA Cup', pair, avg, one)['prob'], [0, 0, 1])  # リーグ戦のオッズを使わない
        self.assertIsNone(f.pick_odds('FA Cup', pair, avg, {}))

    def test_latest_espn_kept_next_to_average(self):
        pair = ('Fulham', 'Brighton'); e = {'prob': [0, 1, 0]}
        self.assertEqual(f.pick_odds('Premier League', pair, {pair: {'prob': [1, 0, 0]}}, {('Premier League', *pair): e})['latestESPN_recordOnly'], e)

    def test_espn_names_are_in_club_list(self):
        self.assertLessEqual(set(f.ESPN_NAME.values()) - set(dom.ESPN.values()), set(a.club_map().values()))
        self.assertLessEqual(set(dom.ESPN.values()) | set(fs.NAME.values()), {m[k] for m in dom.load() for k in ('home', 'away')})

    def test_missing_odds_falls_back_and_says_so(self):
        p, how, note = f.production_mix(1689, 'Bundesliga', MO, MK, None)
        self.assertEqual((p, how), ([.46, .27, .27], f.OLD)); self.assertTrue(note)

    def test_league_labels_in_fixtures(self):
        d = json.load(open('data/overseas/fixtures_1686_1692.json', encoding='utf-8'))['rounds']
        self.assertEqual({x['competition'] for r in d.values() for x in r['matches']}, set(f.ODDS_FROM) - {'J1', 'J2', 'J3'} | {'UCL'})


    def page(self, body, got='2027-02-18T00:00:00Z', lg='j2'):
        return {'results': [{'url': f'https://footystats.org/japan/{lg}-league/odds', 'acquired_at': got, 'full_content': '## Betting Odds For Next Fixtures - J2 League\n' + body +
                             '\n## Past Odds This Season\nDecember 13, 2026\n[Shonan Bellmare 1.64 vs 0.83 Imabari](u)\n1.70\n3.60\n4.25\n'}]}

    def test_footystats_reads_only_future_matches(self):
        day = dt.date(2027, 2, 19); row = '[Yokohama 1.64 vs 0.83 Tochigi City](u)\n1.70\n3.60\n4.25\n1.24\n'
        o, w = fs.parse(self.page('February 20, 2027\nHome\n' + row), day)
        self.assertEqual(list(o), [('J2', '横浜FC', '栃木シティ')]); self.assertEqual(w, [])
        q = f.pick_odds('J2', ('横浜FC', '栃木シティ'), {}, o)
        self.assertEqual(q['source'], 'FootyStats'); self.assertAlmostEqual(sum(q['prob']), 1, 4)
        self.assertEqual(f.production_mix(1693, 'J2', MO, MK, q['prob'])[1], 'オッズ50%+投票50%')
        self.assertEqual(fs.parse(self.page('February 18, 2027\n' + row), day)[0], {})  # もう始まった試合
        for body in ('Unfortunately, no future matches with odds were detected.', 'February 20, 2027\n[Yokohama vs Nowhere](u)\n1.7\n3.6\n4.2', 'February 20, 2027\n[Yokohama vs Tochigi](u)\n1.7\n3.6\nBTTS'):
            o, w = fs.parse(self.page(body), day); self.assertEqual(o, {}); self.assertTrue(w)
        self.assertTrue(fs.parse(self.page('February 20, 2027\n' + row, '2027-02-10T00:00:00Z'), day)[1])  # 古いページ


if __name__ == '__main__':
    unittest.main()
