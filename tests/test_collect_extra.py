import datetime as dt, json, os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'scripts'))
import collect_extra as x
NOW = dt.datetime(2026, 12, 27, tzinfo=dt.timezone.utc)


def ev(state='pre', date='2027-01-19T17:45Z', draw='+280'):
    m = {k: {'close': {'odds': v}} for k, v in (('home', '+230'), ('away', 'EVEN'), ('draw', draw))}
    return {'id': '1', 'date': date, 'status': {'type': {'state': state}}, 'competitions': [{'odds': [None, {'provider': {'name': 'P'}, 'moneyline': m, 'overUnder': 3.5}][1:],
            'competitors': [{'homeAway': 'home', 'team': {'displayName': 'A'}}, {'homeAway': 'away', 'team': {'displayName': 'B'}}]}]}


class T(unittest.TestCase):
    def test_dec(self):
        self.assertEqual([x.dec('+230'), x.dec('-200'), x.dec('EVEN')], [3.3, 1.5, 2.0])

    def test_odds_order_and_only_before_kickoff(self):
        r = x.espn_odds({'events': [ev()]}, 'UCL', NOW)[0]
        self.assertEqual((r['home'], r['away'], r['odds']), ('A', 'B', [3.3, 3.8, 2.0])); self.assertAlmostEqual(sum(r['prob']), 1, 4)
        for e in (ev('in'), ev('post'), ev(date='2026-12-26T17:45Z'), ev(draw=None)):
            self.assertEqual(x.espn_odds({'events': [e]}, 'UCL', NOW), [])

    def test_months_over_new_year(self):
        self.assertEqual(list(x.months(dt.date(2026, 12, 5), dt.date(2027, 2, 1))), [(2026, 12), (2027, 1), (2027, 2)])

    def test_jleague_page(self):
        t = lambda n, s: {'fullName': n, 'score': s}
        d = {'scheduleList': [{'schedules': [{'leagueName': 'j2', 'leagueDisplayName': 'J2', 'matchDate': '$D2026-11-03T00:00:00.000Z', 'seasonText': '第15節', 'matches': [{'id': '9', 'state': 'game-over', 'time': '14:00', 'homeTeam': t('富山', 1), 'awayTeam': t('仙台', 0)}]}]}]}
        h = '<script>self.__next_f.push([1,' + json.dumps('x:' + json.dumps(d, separators=(',', ':'))) + '])</script>'
        m = x.parse_jleague(h)[0]
        self.assertEqual((m['date'], m['home'], m['away'], m['score']), ('2026-11-03', '富山', '仙台', [1, 0]))
        self.assertIsNone(x.parse_jleague('<html></html>'))


if __name__ == '__main__':
    unittest.main()
