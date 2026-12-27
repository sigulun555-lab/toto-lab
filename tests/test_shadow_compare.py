import json, math, os, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'scripts'))
import shadow_compare as s


def match(home, away, comp='Premier League'):
    return {'home_jp': home, 'away_jp': away, 'competition': comp, 'model': {'home': .6, 'draw': .2, 'away': .2}, 'market': [.4, .3, .3], 'claude': [.45, .3, .25],
            'previousMix_recordOnly': [.46, .27, .27], 'bookmakerOdds': {'source': 'football-data', 'prob': [.5, .3, .2], 'latestESPN_recordOnly': {'prob': [.6, .2, .2]}}}


class T(unittest.TestCase):
    def run_case(self, files):
        with tempfile.TemporaryDirectory() as t:
            os.makedirs(t + '/results'); os.makedirs(t + '/pred')
            json.dump({'round': 1685, 'products': [[{'home': 'A', 'away': 'B', 'goals': [2, 0]}, {'home': 'C', 'away': 'D', 'goals': [1, 1]}]]}, open(t + '/results/round_1685.json', 'w'))
            for v, at, ms in files:
                json.dump({'deadlineJST': '2026-12-29 19:00', 'savedAt': at, 'matches': ms}, open(f'{t}/pred/round_1685_Claude_{v}.json', 'w'))
            return s.run(t, t + '/pred'), open(t + '/research/SHADOW.md', encoding='utf-8').read()

    def test_scores_same_match_once_with_all_methods(self):
        d, md = self.run_case([('v2', '2026-12-29T08:40:00+00:00', [match('A', 'B'), match('A', 'B'), match('C', 'D', 'UCL')])])
        self.assertEqual(len(d['matches']), 2)
        r = d['matches'][0]; self.assertEqual(r['outcome'], 'H'); self.assertAlmostEqual(r['ll']['production'], -math.log(.45), 4)
        self.assertAlmostEqual(r['ll']['espn50_vote50'], -math.log(.5), 4); self.assertEqual(set(r['ll']), set(s.NAMES))
        self.assertEqual(d['matches'][1]['outcome'], 'D'); self.assertIn('## CL（1試合）', md)

    def test_uses_last_version_before_deadline(self):
        late, early = '2026-12-29T10:30:00+00:00', '2026-12-28T13:00:00+00:00'  # 19:30 JST と 前日22:00 JST
        d, _ = self.run_case([('v2', late, [match('A', 'B')]), ('v1_update_20261228', early, [match('A', 'B')])])
        self.assertEqual([r['version'] for r in d['matches']], ['v1_update_20261228'])


if __name__ == '__main__':
    unittest.main()
