#!/usr/bin/env node
'use strict';

const fs = require('node:fs');
const path = require('node:path');

const PLAYER_STATUSES = new Set(['confirmed_out', 'confirmed_available', 'unknown']);
const TEAM_CHECK_STATUSES = new Set(['notice_found', 'no_notice', 'fetch_failed']);
const OFFICIAL_SOURCE_TYPES = new Set(['official_club', 'jleague_official']);
const SOURCE_TYPES = new Set(['official_club', 'jleague_official', 'secondary']);
const FORBIDDEN_MODEL_FIELDS = new Set([
  'probabilities', 'outcomeProbabilities', 'xgDelta', 'xgAdjustment',
  'probabilityAdjustment', 'marketWeight', 'modelWeight', 'prediction',
]);

function timeMs(value) {
  if (typeof value !== 'string' || !value.trim()) return null;
  const ms = Date.parse(value);
  return Number.isFinite(ms) ? ms : null;
}

function isUtcIso(value) {
  return typeof value === 'string'
    && /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,3})?Z$/.test(value)
    && timeMs(value) !== null;
}

function isHttpsUrl(value) {
  if (typeof value !== 'string' || !value.trim()) return false;
  try {
    return new URL(value).protocol === 'https:';
  } catch {
    return false;
  }
}

function utcFilename(retrievedAt) {
  const iso = new Date(retrievedAt).toISOString();
  return iso.replace(/[-:]/g, '').replace(/\.(\d{3})Z$/, '$1Z') + '.json';
}

function snapshotPath(snapshot, rootDir = path.resolve(__dirname, '..')) {
  return path.join(rootDir, 'data', 'injury_status', 'round_' + snapshot.round, utcFilename(snapshot.retrievedAt));
}

function rejectModelFields(value, at, errors) {
  if (!value || typeof value !== 'object') return;
  if (Array.isArray(value)) {
    value.forEach((item, index) => rejectModelFields(item, at + '[' + index + ']', errors));
    return;
  }
  for (const [key, child] of Object.entries(value)) {
    if (FORBIDDEN_MODEL_FIELDS.has(key)) {
      errors.push(at + '.' + key + ' is not allowed in an injury-status snapshot');
    }
    rejectModelFields(child, at + '.' + key, errors);
  }
}

function validateSnapshot(snapshot) {
  const errors = [];
  if (!snapshot || typeof snapshot !== 'object' || Array.isArray(snapshot)) {
    return ['snapshot must be a JSON object'];
  }

  if (snapshot.schemaVersion !== 2) errors.push('schemaVersion must be 2');
  if (snapshot.product !== 'toto13') errors.push('product must be toto13');
  if (!Number.isInteger(snapshot.round) || snapshot.round < 1) errors.push('round must be a positive integer');
  if (!isUtcIso(snapshot.retrievedAt)) errors.push('retrievedAt must be an ISO-8601 UTC timestamp ending in Z');
  if (timeMs(snapshot.deadlineAt) === null) errors.push('deadlineAt must be a valid ISO-8601 timestamp');
  if (!['pre_deadline', 'post_deadline'].includes(snapshot.phase)) errors.push('phase must be pre_deadline or post_deadline');

  const retrievedMs = timeMs(snapshot.retrievedAt);
  const deadlineMs = timeMs(snapshot.deadlineAt);
  if (retrievedMs !== null && deadlineMs !== null) {
    if (snapshot.phase === 'pre_deadline' && retrievedMs >= deadlineMs) {
      errors.push('pre_deadline snapshot must be retrieved strictly before deadlineAt');
    }
    if (snapshot.phase === 'post_deadline' && retrievedMs < deadlineMs) {
      errors.push('post_deadline snapshot must be retrieved at or after deadlineAt');
    }
  }

  const schedule = snapshot.officialSchedule;
  if (!schedule || typeof schedule !== 'object') {
    errors.push('officialSchedule is required');
  } else {
    if (!isHttpsUrl(schedule.sourceUrl)) errors.push('officialSchedule.sourceUrl must be HTTPS');
    if (timeMs(schedule.pageDisplayedAt) === null) errors.push('officialSchedule.pageDisplayedAt must be a valid timestamp');
    if (!isUtcIso(schedule.retrievedAt)) errors.push('officialSchedule.retrievedAt must be UTC');
    if (retrievedMs !== null && timeMs(schedule.retrievedAt) !== null && timeMs(schedule.retrievedAt) > retrievedMs) {
      errors.push('officialSchedule.retrievedAt cannot be later than snapshot.retrievedAt');
    }
    if (!Array.isArray(schedule.fixtures) || schedule.fixtures.length !== 13) {
      errors.push('officialSchedule.fixtures must contain exactly 13 toto13 fixtures');
    }
  }

  const fixtures = Array.isArray(schedule && schedule.fixtures) ? schedule.fixtures : [];
  const fixtureByNumber = new Map();
  const expectedTeams = new Set();
  for (const fixture of fixtures) {
    if (!fixture || typeof fixture !== 'object') {
      errors.push('each official fixture must be an object');
      continue;
    }
    if (!Number.isInteger(fixture.matchNumber) || fixture.matchNumber < 1 || fixture.matchNumber > 13) {
      errors.push('fixture.matchNumber must be an integer from 1 to 13');
      continue;
    }
    if (fixtureByNumber.has(fixture.matchNumber)) errors.push('duplicate fixture matchNumber ' + fixture.matchNumber);
    fixtureByNumber.set(fixture.matchNumber, fixture);
    if (typeof fixture.date !== 'string' || !/^\d{4}-\d{2}-\d{2}$/.test(fixture.date)) {
      errors.push('fixture ' + fixture.matchNumber + ' date must be YYYY-MM-DD');
    }
    if (typeof fixture.kickoff !== 'string' || !/^\d{2}:\d{2}$/.test(fixture.kickoff)) {
      errors.push('fixture ' + fixture.matchNumber + ' kickoff must be HH:MM');
    }
    if (typeof fixture.homeTeam !== 'string' || !fixture.homeTeam.trim()) {
      errors.push('fixture ' + fixture.matchNumber + ' homeTeam is required');
    }
    if (typeof fixture.awayTeam !== 'string' || !fixture.awayTeam.trim()) {
      errors.push('fixture ' + fixture.matchNumber + ' awayTeam is required');
    }
    if (fixture.homeTeam && fixture.awayTeam && fixture.homeTeam === fixture.awayTeam) {
      errors.push('fixture ' + fixture.matchNumber + ' homeTeam and awayTeam must differ');
    }
    if (fixture.homeTeam) expectedTeams.add(fixture.homeTeam);
    if (fixture.awayTeam) expectedTeams.add(fixture.awayTeam);
  }
  if (fixtureByNumber.size === 13) {
    for (let n = 1; n <= 13; n++) {
      if (!fixtureByNumber.has(n)) errors.push('official fixture ' + n + ' is missing');
    }
  }
  if (expectedTeams.size !== 26) errors.push('official schedule must identify 26 distinct teams (found ' + expectedTeams.size + ')');

  if (!Array.isArray(snapshot.teamChecks) || snapshot.teamChecks.length !== 26) {
    errors.push('teamChecks must contain exactly 26 team records');
  }
  const checkedTeams = new Set();
  for (const check of Array.isArray(snapshot.teamChecks) ? snapshot.teamChecks : []) {
    if (!check || typeof check !== 'object') {
      errors.push('each teamChecks item must be an object');
      continue;
    }
    const team = check.team;
    if (typeof team !== 'string' || !team.trim()) {
      errors.push('teamChecks.team is required');
      continue;
    }
    if (checkedTeams.has(team)) errors.push('duplicate teamChecks entry for ' + team);
    checkedTeams.add(team);
    if (!TEAM_CHECK_STATUSES.has(check.status)) errors.push(team + ': invalid team-check status');
    if (!isUtcIso(check.checkedAt)) errors.push(team + ': checkedAt must be UTC');
    if (retrievedMs !== null && timeMs(check.checkedAt) !== null && timeMs(check.checkedAt) > retrievedMs) {
      errors.push(team + ': checkedAt cannot be later than snapshot.retrievedAt');
    }

    if (check.status === 'fetch_failed') {
      if (!isHttpsUrl(check.attemptedUrl)) errors.push(team + ': fetch_failed requires an HTTPS attemptedUrl');
      if (typeof check.error !== 'string' || !check.error.trim()) errors.push(team + ': fetch_failed requires an error');
      if (check.sourceUrl) errors.push(team + ': fetch_failed must not be represented as a successful sourceUrl');
    } else {
      if (!isHttpsUrl(check.sourceUrl)) errors.push(team + ': ' + check.status + ' requires an HTTPS sourceUrl');
      if (!SOURCE_TYPES.has(check.sourceType)) errors.push(team + ': ' + check.status + ' requires a valid sourceType');
      if (check.status === 'no_notice' && !OFFICIAL_SOURCE_TYPES.has(check.sourceType)) {
        errors.push(team + ': no_notice requires an official club or J.League source');
      }
      if (typeof check.note !== 'string' || !check.note.trim()) errors.push(team + ': ' + check.status + ' requires a note');
      if (check.sourcePublishedAt !== null && check.sourcePublishedAt !== undefined
          && timeMs(check.sourcePublishedAt) === null) {
        errors.push(team + ': sourcePublishedAt must be a valid timestamp or null');
      }
    }
  }
  for (const team of expectedTeams) {
    if (!checkedTeams.has(team)) errors.push('teamChecks is missing ' + team);
  }
  for (const team of checkedTeams) {
    if (!expectedTeams.has(team)) errors.push('teamChecks contains team outside official card: ' + team);
  }

  if (!Array.isArray(snapshot.players)) errors.push('players must be an array (use [] when no player-specific notice was found)');
  const playerKeys = new Set();
  for (const player of Array.isArray(snapshot.players) ? snapshot.players : []) {
    if (!player || typeof player !== 'object') {
      errors.push('each players item must be an object');
      continue;
    }
    if (!Number.isInteger(player.matchNumber) || !fixtureByNumber.has(player.matchNumber)) {
      errors.push('player.matchNumber must identify one of the 13 official fixtures');
      continue;
    }
    const fixture = fixtureByNumber.get(player.matchNumber);
    if (![fixture.homeTeam, fixture.awayTeam].includes(player.team)) {
      errors.push('player ' + (player.player || '(unnamed)') + ' team does not belong to match ' + player.matchNumber);
    }
    if (typeof player.player !== 'string' || !player.player.trim()) errors.push('player.player is required');
    if (!PLAYER_STATUSES.has(player.status)) errors.push((player.player || 'player') + ': invalid player status');
    const key = player.matchNumber + '|' + player.team + '|' + player.player;
    if (playerKeys.has(key)) errors.push('duplicate player status record: ' + key);
    playerKeys.add(key);

    if (!isUtcIso(player.retrievedAt)) errors.push((player.player || 'player') + ': retrievedAt must be UTC');
    if (retrievedMs !== null && timeMs(player.retrievedAt) !== null && timeMs(player.retrievedAt) > retrievedMs) {
      errors.push((player.player || 'player') + ': player retrievedAt cannot be later than snapshot.retrievedAt');
    }

    if (player.status === 'confirmed_out' || player.status === 'confirmed_available') {
      if (!OFFICIAL_SOURCE_TYPES.has(player.sourceType)) {
        errors.push(player.player + ': ' + player.status + ' requires an official sourceType');
      }
      if (!isHttpsUrl(player.sourceUrl)) errors.push(player.player + ': ' + player.status + ' requires an HTTPS sourceUrl');
      if (timeMs(player.sourcePublishedAt) === null) {
        errors.push(player.player + ': ' + player.status + ' requires sourcePublishedAt');
      }
      if (typeof player.evidence !== 'string' || !player.evidence.trim()) {
        errors.push(player.player + ': ' + player.status + ' requires explicit evidence');
      }
      if (timeMs(player.sourcePublishedAt) !== null && timeMs(player.retrievedAt) !== null
          && timeMs(player.sourcePublishedAt) > timeMs(player.retrievedAt)) {
        errors.push(player.player + ': sourcePublishedAt cannot be later than retrievedAt');
      }
    } else if (player.status === 'unknown') {
      if (typeof player.reason !== 'string' || !player.reason.trim()) {
        errors.push(player.player + ': unknown requires a reason');
      }
      if (player.sourceUrl && !isHttpsUrl(player.sourceUrl)) {
        errors.push(player.player + ': unknown sourceUrl must be HTTPS when present');
      }
      if (player.sourceType && !SOURCE_TYPES.has(player.sourceType)) {
        errors.push(player.player + ': unknown sourceType is invalid');
      }
      if (player.sourcePublishedAt && timeMs(player.sourcePublishedAt) === null) {
        errors.push(player.player + ': unknown sourcePublishedAt must be a valid timestamp when present');
      }
    }
  }

  rejectModelFields(snapshot, 'snapshot', errors);
  return [...new Set(errors)];
}

function saveSnapshot(snapshot, rootDir = path.resolve(__dirname, '..')) {
  const errors = validateSnapshot(snapshot);
  if (errors.length) throw new Error('Invalid injury-status snapshot:\n- ' + errors.join('\n- '));
  const target = snapshotPath(snapshot, rootDir);
  fs.mkdirSync(path.dirname(target), { recursive: true });
  // Exclusive create is intentional: one retrieval creates one immutable file; collisions never overwrite.
  fs.writeFileSync(target, JSON.stringify(snapshot, null, 2) + '\n', { encoding: 'utf8', flag: 'wx' });
  return target;
}

function main(argv) {
  const inputPath = argv[2];
  const rootDir = argv[3] || path.resolve(__dirname, '..');
  if (!inputPath) throw new Error('Usage: node scripts/injury_status_snapshot.js <snapshot.json> [repoRoot]');
  const snapshot = JSON.parse(fs.readFileSync(inputPath, 'utf8'));
  const saved = saveSnapshot(snapshot, rootDir);
  process.stdout.write(saved + '\n');
}

if (require.main === module) {
  try {
    main(process.argv);
  } catch (error) {
    process.stderr.write(error.message + '\n');
    process.exitCode = 1;
  }
}

module.exports = { validateSnapshot, snapshotPath, saveSnapshot, utcFilename };
