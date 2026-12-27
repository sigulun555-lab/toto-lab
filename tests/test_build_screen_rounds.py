import copy, json, os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'scripts'))
import build_screen_rounds as b
INFO = {'deadlineJST': '2027-01-01T19:00:00+09:00', 'goal3': [2], 'matches': [{'matchNumber': 1}, {'matchNumber': 2}]}
OK = {'round': 1686, 'ai': 'GPT', 'version': 'v1', 'createdAt': '2026-12-31T21:00:00+09:00', 'independent': True, 'usedMarket': False,
      'matches': [{'no': 1, 'p': [.5, .3, .2]}, {'no': 2, 'p': [.2, .3, .5]}], 'goal3': [{'no': 2, 'home': [.25] * 4, 'away': [.25] * 4}]}


class T(unittest.TestCase):
    def chk(self, **kw):
        return b.check({**copy.deepcopy(OK), **kw}, 1686, 'gpt', 'v1', INFO)

    def test_good_file_votes_only_when_independent_and_without_market(self):
        self.assertTrue(self.chk()['vote'])
        self.assertFalse(self.chk(usedMarket=True)['vote'])
        self.assertFalse(self.chk(independent=False)['vote'])
        self.assertEqual(self.chk(goal3=None)['G'], {})

    def test_bad_files_are_refused(self):
        for kw in ({'round': 1687}, {'version': 'v2'}, {'createdAt': '2027-01-01T19:00:00+09:00'}, {'createdAt': '2026-12-31T21:00:00'}, {'matches': OK['matches'][:1]},
                   {'matches': [{'no': 1, 'p': [50, 30, 20]}, OK['matches'][1]]}, {'matches': [{'no': 1, 'p': [.5, .3, .1]}, OK['matches'][1]]}, {'matches': [], 'goal3': []}, {'independent': 'yes'}, {'ai': ' '}):
            with self.assertRaises((AssertionError, KeyError), msg=kw):
                self.chk(**kw)

    def test_version_order(self):
        v = ['v0', 'v1', 'v1_update_20261228', 'v2', 'v2_1']
        self.assertEqual(sorted(reversed(v), key=b.version_key), v)

    def test_repository_files_build(self):
        d = b.build(os.path.join(os.path.dirname(__file__), '..'))
        self.assertEqual(len(d['rounds']['1688']['matches']), 13)
        self.assertEqual([len(s['extra'][0]['p']) for g in d['rounds']['1688']['goal3'] for s in g['sides']], [4] * 6)


if __name__ == '__main__':
    unittest.main()
