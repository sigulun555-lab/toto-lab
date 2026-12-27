import json, os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'scripts'))
import auto_collect as a, make_round_forecast as f
MO, MK, OD = [.6, .2, .2], [.4, .3, .3], [.5, .3, .2]


class T(unittest.TestCase):
    def test_new_mix_only_from_1688_and_two_leagues(self):
        for c in ('Premier League', 'Bundesliga'):
            self.assertEqual(f.production_mix(1688, c, MO, MK, OD), ([.45, .3, .25], f.NEW, None))
        for r, c in ((1687, 'Premier League'), (1688, 'UCL'), (1688, 'FA Cup'), (1700, 'J1')):
            self.assertEqual(f.production_mix(r, c, MO, MK, OD), ([.46, .27, .27], f.OLD, None))

    def test_missing_odds_falls_back_and_says_so(self):
        p, how, note = f.production_mix(1689, 'Bundesliga', MO, MK, None)
        self.assertEqual((p, how), ([.46, .27, .27], f.OLD)); self.assertTrue(note)

    def test_league_labels_in_fixtures(self):
        d = json.load(open('data/overseas/fixtures_1686_1692.json', encoding='utf-8'))['rounds']
        self.assertEqual({x['competition'] for r in d.values() for x in r['matches']}, f.ODDS_COMP | {'UCL', 'FA Cup'})


if __name__ == '__main__':
    unittest.main()
