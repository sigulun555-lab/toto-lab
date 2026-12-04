'use strict';
const fs = require('node:fs');
const path = require('node:path');

const TOP = new Set(['schemaVersion','product','round','retrievedAt','deadlineAt','teamChecks','findings','officialStartingLineups','predictedStartingLineups','recentMemberChanges','limitations']);
const CHECK = new Set(['matchNumber','team','checkResult','availability','sourceType','sourceUrl','sourceAt','checkedAt','details']);
const FINDING = new Set(['matchNumber','team','player','type','status','sourceType','sourceUrl','sourceAt','recordedAt','returnEstimate','details']);
const LINEUP = new Set(['status','checkedAt','sourceUrl','details']);
const CHANGE = new Set(['status','checkedAt','details']);
const RESULTS = new Set(['notice_found','no_notice','fetch_failed']);
const AVAILABILITY = new Set(['confirmed_out','confirmed_available','unknown']);
const SOURCES = new Set(['official_club','official_league','official_match','other_primary']);

function timeMs(value, label) {
  if (typeof value !== 'string' || !/(Z|[+-]\d{2}:\d{2})$/.test(value)) throw new Error(label + ' must include an ISO-8601 timezone');
  const ms = Date.parse(value);
  if (!Number.isFinite(ms)) throw new Error(label + ' is invalid');
  return ms;
}
function https(value, label) {
  let u;
  try { u = new URL(value); } catch { throw new Error(label + ' must be a valid URL'); }
  if (u.protocol !== 'https:') throw new Error(label + ' must use HTTPS');
}
function onlyKeys(value, allowed, label) {
  for (const key of Object.keys(value)) if (!allowed.has(key)) throw new Error('unexpected ' + label + ' field: ' + key);
}
function expectedTeamsFromSchedule(schedule) {
  if (!schedule || !Number.isInteger(schedule.round) || !Array.isArray(schedule.matches) || schedule.matches.length !== 13) {
    throw new Error('official schedule must contain exactly 13 matches');
  }
  const teams = [];
  for (let i = 0; i < 13; i++) {
    const m = schedule.matches[i];
    if (m.matchNumber !== i + 1 || !m.homeTeam || !m.awayTeam || m.homeTeam === m.awayTeam) throw new Error('invalid official match mapping at ' + (i + 1));
    teams.push({matchNumber: i + 1, team: m.homeTeam}, {matchNumber: i + 1, team: m.awayTeam});
  }
  if (new Set(teams.map(x => x.team)).size !== 26) throw new Error('official schedule must contain 26 unique teams');
  return teams;
}
function validateSnapshot(snapshot, schedule) {
  if (!snapshot || typeof snapshot !== 'object' || Array.isArray(snapshot)) throw new Error('snapshot must be an object');
  onlyKeys(snapshot, TOP, 'snapshot');
  if (snapshot.schemaVersion !== 1 || snapshot.product !== 'toto13' || !Number.isInteger(snapshot.round) || snapshot.round < 1) throw new Error('invalid schemaVersion/product/round');
  if (!schedule || schedule.round !== snapshot.round) throw new Error('snapshot round does not match official schedule');
  const expected = expectedTeamsFromSchedule(schedule);
  const expectedByTeam = new Map(expected.map(x => [x.team, x.matchNumber]));
  const retrieved = timeMs(snapshot.retrievedAt, 'retrievedAt');
  timeMs(snapshot.deadlineAt, 'deadlineAt');
  if (!Array.isArray(snapshot.teamChecks) || snapshot.teamChecks.length !== 26) throw new Error('teamChecks must contain exactly 26 teams');
  const seen = new Set();
  const checkByTeam = new Map();
  let latestCheck = -Infinity;
  for (const c of snapshot.teamChecks) {
    if (!c || typeof c !== 'object') throw new Error('invalid teamCheck');
    onlyKeys(c, CHECK, 'teamCheck');
    const match = expectedByTeam.get(c.team);
    if (match === undefined) throw new Error('unknown team: ' + c.team);
    if (seen.has(c.team)) throw new Error('duplicate teamCheck: ' + c.team);
    seen.add(c.team);
    checkByTeam.set(c.team, c);
    if (c.matchNumber !== match) throw new Error('wrong matchNumber for ' + c.team);
    if (!RESULTS.has(c.checkResult) || !AVAILABILITY.has(c.availability) || !SOURCES.has(c.sourceType)) throw new Error('invalid teamCheck status/sourceType');
    https(c.sourceUrl, 'teamCheck sourceUrl');
    const checked = timeMs(c.checkedAt, 'teamCheck checkedAt');
    latestCheck = Math.max(latestCheck, checked);
    if (c.sourceAt !== undefined && c.sourceAt !== null && timeMs(c.sourceAt, 'teamCheck sourceAt') > retrieved) throw new Error('teamCheck sourceAt is later than retrievedAt');
    if ((c.checkResult === 'no_notice' || c.checkResult === 'fetch_failed') && c.availability !== 'unknown') throw new Error(c.checkResult + ' must remain unknown');
    if ((c.availability === 'confirmed_out' || c.availability === 'confirmed_available') && c.checkResult !== 'notice_found') throw new Error('confirmed availability requires notice_found');
    if ((c.availability === 'confirmed_out' || c.availability === 'confirmed_available') && c.sourceAt == null) throw new Error('confirmed availability requires sourceAt');
  }
  if (seen.size !== 26) throw new Error('teamChecks do not cover all official teams');
  if (latestCheck > retrieved) throw new Error('retrievedAt precedes a team check');
  if (!Array.isArray(snapshot.findings)) throw new Error('findings must be an array');
  for (const f of snapshot.findings) {
    if (!f || !expectedByTeam.has(f.team) || expectedByTeam.get(f.team) !== f.matchNumber) throw new Error('finding does not match official schedule');
    onlyKeys(f, FINDING, 'finding');
    if (checkByTeam.get(f.team).checkResult !== 'notice_found') throw new Error('finding requires notice_found');
    if (typeof f.player !== 'string' || !f.player.trim() || !AVAILABILITY.has(f.status) || !SOURCES.has(f.sourceType)) throw new Error('invalid finding player/status/sourceType');
    if (!['injury','injury_surgery','suspension','return','squad_change','other'].includes(f.type)) throw new Error('invalid finding type');
    https(f.sourceUrl, 'finding sourceUrl');
    const source = f.sourceAt === null ? null : timeMs(f.sourceAt, 'finding sourceAt');
    if ((f.status === 'confirmed_out' || f.status === 'confirmed_available') && source === null) throw new Error('confirmed finding requires sourceAt');
    const recorded = timeMs(f.recordedAt, 'finding recordedAt');
    if (recorded > retrieved) throw new Error('finding recordedAt is later than retrievedAt');
    if (source !== null && (source > retrieved || recorded < source)) throw new Error('finding sourceAt/recordedAt chronology is invalid');
    if (typeof f.details !== 'string' || !f.details.trim()) throw new Error('finding details are required');
  }
  for (const name of ['officialStartingLineups','predictedStartingLineups']) {
    const item = snapshot[name];
    if (!item || !['published','not_published','not_checked'].includes(item.status)) throw new Error(name + '.status is invalid');
    onlyKeys(item, LINEUP, name);
    if (timeMs(item.checkedAt, name + '.checkedAt') > retrieved) throw new Error(name + '.checkedAt is later than retrievedAt');
    if (item.sourceUrl !== undefined) https(item.sourceUrl, name + '.sourceUrl');
    if (item.status === 'published' && item.sourceUrl === undefined) throw new Error(name + ' published status requires sourceUrl');
  }
  const changes = snapshot.recentMemberChanges;
  if (!changes || !['complete','partial','not_checked'].includes(changes.status)) throw new Error('recentMemberChanges.status is invalid');
  onlyKeys(changes, CHANGE, 'recentMemberChanges');
  if (timeMs(changes.checkedAt, 'recentMemberChanges.checkedAt') > retrieved || typeof changes.details !== 'string') throw new Error('recentMemberChanges timestamp/details invalid');
  if (!Array.isArray(snapshot.limitations) || snapshot.limitations.some(x => typeof x !== 'string' || !x.trim())) throw new Error('limitations must be non-empty strings');
  return true;
}
function utcFilenameTag(value) {
  const d = new Date(timeMs(value, 'retrievedAt'));
  const pad = n => String(n).padStart(2, '0');
  return String(d.getUTCFullYear()) + pad(d.getUTCMonth()+1) + pad(d.getUTCDate()) + 'T' + pad(d.getUTCHours()) + pad(d.getUTCMinutes()) + pad(d.getUTCSeconds()) + 'Z';
}
function writeSnapshotExclusive(snapshot, schedule, repoRoot) {
  validateSnapshot(snapshot, schedule);
  const rel = path.join('data','injury_status','round_' + snapshot.round,utcFilenameTag(snapshot.retrievedAt) + '.json');
  const absolute = path.join(repoRoot || path.resolve(__dirname,'..'), rel);
  fs.mkdirSync(path.dirname(absolute), {recursive:true});
  const fd = fs.openSync(absolute, 'wx');
  try { fs.writeFileSync(fd, JSON.stringify(snapshot,null,2) + '\n', 'utf8'); }
  finally { fs.closeSync(fd); }
  return rel.split(path.sep).join('/');
}
module.exports = { expectedTeamsFromSchedule, validateSnapshot, utcFilenameTag, writeSnapshotExclusive };
