'use strict';

const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const { validateSnapshot, snapshotPath, saveSnapshot } = require('../scripts/injury_status_snapshot.js');

const TEAMS = Array.from({ length: 26 }, (_, i) => 'Team' + String(i + 1).padStart(2, '0'));
const RETRIEVED = '2026-12-04T00:32:00.000Z';
const DEADLINE = '2026-12-05T03:50:00.000Z';

function validSnapshot() {
  const fixtures = Array.from({ length: 13 }, (_, i) => ({
    matchNumber: i + 1,
    date: '2026-12-05',
    kickoff: '14:00',
    homeTeam: TEAMS[i * 2],
    awayTeam: TEAMS[i * 2 + 1],
  }));
  const teamChecks = TEAMS.map((team, i) => {
    if (i === 2) {
      return {
        team, status: 'fetch_failed',
        attemptedUrl: 'https://example.jp/team/news',
        checkedAt: RETRIEVED,
        error: 'HTTP 503',
      };
    }
    if (i === 0) {
      return {
        team, status: 'notice_found', sourceType: 'official_club',
        sourceUrl: 'https://example.jp/team/news/1',
        sourcePublishedAt: '2026-12-03T23:00:00.000Z',
        checkedAt: RETRIEVED,
        note: 'Official notice found; player status recorded separately.',
      };
    }
    return {
      team, status: 'no_notice', sourceType: 'official_club',
      sourceUrl: 'https://example.jp/team/news',
      sourcePublishedAt: null,
      checkedAt: RETRIEVED,
      note: 'Checked the official news page; no relevant notice found. This is not confirmation of availability.',
    };
  });
  return {
    schemaVersion: 2,
    product: 'toto13',
    round: 1676,
    phase: 'pre_deadline',
    deadlineAt: DEADLINE,
    retrievedAt: RETRIEVED,
    officialSchedule: {
      sourceUrl: 'https://store.toto-dream.com/official-round-1676',
      pageDisplayedAt: '2026-12-03T15:00:00+09:00',
      retrievedAt: '2026-12-03T06:01:00.000Z',
      fixtures,
    },
    teamChecks,
    players: [
      {
        matchNumber: 1, team: TEAMS[0], player: 'Player A',
        status: 'confirmed_out', sourceType: 'official_club',
        sourceUrl: 'https://example.jp/team/news/player-a',
        sourcePublishedAt: '2026-12-03T23:00:00.000Z',
        retrievedAt: RETRIEVED,
        evidence: 'The club explicitly announced the player will miss the match.',
      },
      {
        matchNumber: 2, team: TEAMS[2], player: 'Player B',
        status: 'unknown', sourceType: 'secondary',
        sourceUrl: 'https://example-news.jp/player-b',
        sourcePublishedAt: null,
        retrievedAt: RETRIEVED,
        reason: 'A secondary report mentions discomfort, but no official availability confirmation exists.',
      },
    ],
  };
}

test('valid snapshot requires 13 fixtures and 26 explicit team checks', () => {
  assert.deepEqual(validateSnapshot(validSnapshot()), []);
});

test('snapshot path is deterministic and uses the retrievedAt UTC timestamp', () => {
  const p = snapshotPath(validSnapshot(), '/tmp/repo');
  assert.equal(p, path.join('/tmp/repo', 'data', 'injury_status', 'round_1676', '20261204T003200000Z.json'));
});

test('writer creates one immutable JSON file and refuses overwrite', () => {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'injury-status-v2-'));
  try {
    const snapshot = validSnapshot();
    const saved = saveSnapshot(snapshot, root);
    assert.equal(fs.existsSync(saved), true);
    assert.deepEqual(JSON.parse(fs.readFileSync(saved, 'utf8')), snapshot);
    assert.throws(() => saveSnapshot(snapshot, root), /EEXIST|already exists/i);
    assert.equal(fs.readdirSync(path.dirname(saved)).length, 1);
  } finally {
    fs.rmSync(root, { recursive: true, force: true });
  }
});

test('missing or duplicate team checks fail closed', () => {
  const missing = validSnapshot();
  missing.teamChecks.pop();
  assert.ok(validateSnapshot(missing).some(x => x.includes('exactly 26')));
  const duplicate = validSnapshot();
  duplicate.teamChecks[1].team = duplicate.teamChecks[0].team;
  assert.ok(validateSnapshot(duplicate).some(x => x.includes('duplicate teamChecks')));
});

test('no_notice requires an official source and is not an availability assertion', () => {
  const snapshot = validSnapshot();
  const row = snapshot.teamChecks.find(x => x.status === 'no_notice');
  row.sourceType = 'secondary';
  assert.ok(validateSnapshot(snapshot).some(x => x.includes('no_notice requires an official')));
});

test('fetch_failed requires attemptedUrl and error and cannot masquerade as no_notice', () => {
  const snapshot = validSnapshot();
  const row = snapshot.teamChecks.find(x => x.status === 'fetch_failed');
  row.error = '';
  assert.ok(validateSnapshot(snapshot).some(x => x.includes('fetch_failed requires an error')));
  row.error = 'timeout';
  row.sourceUrl = 'https://example.jp/team/news';
  assert.ok(validateSnapshot(snapshot).some(x => x.includes('must not be represented as a successful sourceUrl')));
});

test('confirmed player statuses require explicit primary-source evidence', () => {
  const snapshot = validSnapshot();
  snapshot.players[0].sourceType = 'secondary';
  assert.ok(validateSnapshot(snapshot).some(x => x.includes('requires an official sourceType')));
  snapshot.players[0].sourceType = 'official_club';
  snapshot.players[0].sourcePublishedAt = null;
  assert.ok(validateSnapshot(snapshot).some(x => x.includes('requires sourcePublishedAt')));
});

test('unknown is non-numeric and cannot carry xG or probability adjustments', () => {
  const snapshot = validSnapshot();
  snapshot.players[1].xgDelta = -0.1;
  assert.ok(validateSnapshot(snapshot).some(x => x.includes('xgDelta is not allowed')));
});

test('pre-deadline snapshots at or after the deadline are rejected', () => {
  const snapshot = validSnapshot();
  snapshot.retrievedAt = '2026-12-05T03:50:00.000Z';
  assert.ok(validateSnapshot(snapshot).some(x => x.includes('strictly before deadlineAt')));
});

test('player must belong to the specified official match and duplicate rows are rejected', () => {
  const snapshot = validSnapshot();
  snapshot.players[0].team = TEAMS[3];
  assert.ok(validateSnapshot(snapshot).some(x => x.includes('does not belong to match')));
  const duplicate = validSnapshot();
  duplicate.players.push({ ...duplicate.players[0] });
  assert.ok(validateSnapshot(duplicate).some(x => x.includes('duplicate player status record')));
});

test('post-deadline snapshots are explicitly labeled and never accepted as pre-deadline', () => {
  const snapshot = validSnapshot();
  snapshot.phase = 'post_deadline';
  snapshot.retrievedAt = '2026-12-05T04:00:00.000Z';
  snapshot.officialSchedule.retrievedAt = '2026-12-05T03:59:00.000Z';
  snapshot.teamChecks.forEach(x => { x.checkedAt = snapshot.retrievedAt; });
  snapshot.players.forEach(x => { x.retrievedAt = snapshot.retrievedAt; });
  assert.deepEqual(validateSnapshot(snapshot), []);
});
