const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');

const file = 'results/round_1668_toto13.jsonl';
const rows = fs.readFileSync(file, 'utf8').trim().split(/\r?\n/).map(JSON.parse);

test('round 1668 toto13 result data is exactly 13 separate fixtures', () => {
  assert.equal(rows.length, 13);
  assert.deepEqual(rows.map(r => r.matchNumber), Array.from({length:13}, (_,i)=>i+1));
  assert.equal(new Set(rows.map(r => r.matchNumber)).size, 13);
  assert.ok(rows.every(r => r.product === 'toto13' && r.round === 1668));
});

test('toto13 outcome codes agree with official final scores', () => {
  for (const r of rows) {
    const expected = r.homeGoals > r.awayGoals ? '1' : r.homeGoals === r.awayGoals ? '0' : '2';
    assert.equal(r.totoOutcome, expected, `match ${r.matchNumber}`);
    assert.equal(r.status, 'final');
    assert.equal(r.confidence, 'verified');
  }
});

test('each toto13 result has an official J.League source and retrieval time', () => {
  for (const r of rows) {
    assert.match(r.sourceUrl, /^https:\/\/www\.jleague\.jp\/match\/j[12]\/2026\//);
    assert.ok(r.retrievedAt);
    assert.equal(r.sourcePublishedAt, null);
    assert.equal(r.finishedAt, null);
  }
});
