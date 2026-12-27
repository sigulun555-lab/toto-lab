import json, os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'scripts'))
import auto_collect as a, make_round_forecast as f
MO, MK, OD = [.6, .2, .2], [.4, .3, .3], [.5, .3, .2]


class T(unittest.TestCase):
    def test_new_mix_start_round_per_competition(self):
        for r, c in ((1685, 'Premier League'), (1687, 'Premier League'), (1688, 'Bundesliga'), (1688, 'FA Cup')):
            self.assertEqual(f.production_mix(r, c, MO, MK, OD), ([.45, .3, .25], f.NEW, None))
        for r, c in ((1684, 'Premier League'), (1687, 'Bundesliga'), (1687, 'FA Cup'), (1690, 'UCL'), (1700, 'J1'), (1700, None)):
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
        self.assertLessEqual(set(f.ESPN_NAME.values()), set(a.club_map().values()))

    def test_missing_odds_falls_back_and_says_so(self):
        p, how, note = f.production_mix(1689, 'Bundesliga', MO, MK, None)
        self.assertEqual((p, how), ([.46, .27, .27], f.OLD)); self.assertTrue(note)

    def test_league_labels_in_fixtures(self):
        d = json.load(open('data/overseas/fixtures_1686_1692.json', encoding='utf-8'))['rounds']
        self.assertEqual({x['competition'] for r in d.values() for x in r['matches']}, set(f.ODDS_FROM) | {'UCL'})


if __name__ == '__main__':
    unittest.main()
