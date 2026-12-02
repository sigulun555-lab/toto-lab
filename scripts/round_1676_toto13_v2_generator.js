'use strict';
const fs = require('node:fs');
const path = require('node:path');
const { blendOutcomeProbabilities, WEIGHTS } = require('./round_1676_toto13_v2_blend');
const ROOT = path.join(__dirname, '..');
const OFFICIAL_URLS = new Set([
  'https://store.toto-dream.com/dcs/subos/screen/pi09/spin003/PGSPIN00301InitVoteRate.form?commodityId=01&holdCntId=1676',
  'https://sp.toto-dream.com/dcs/subos/screen/si01/ssin025/PGSSIN02501ForwardVotetotoSP.form?commodityId=01&fromId=SSIN026&gameAssortment=1&holdCntId=1676'
]);
const CONFIG = Object.freeze({
  v1Paths: [
    'predictions/round_1676_ChatGPT_shared_score_v1.jsonl',
    'predictions/round_1676_ChatGPT_shared_score_v1_revision_20261129071609JST.jsonl',
    'predictions/round_1676_ChatGPT_shared_score_v1_revision_20261130093819JST.jsonl'
  ],
  // Latest observation is intentionally stale; never fall back to an older capture.
  defaultMarketPath: 'reports/round_1676_toto13_official_market_snapshot_20261202T210815JST_observation.json',
  outputPath: 'predictions/round_1676_ChatGPT_shared_score_v2.jsonl',
  product: 'toto13',
  marketType: 'toto13',
  round: 1676,
  idPrefix: 'toto-1676-chatgpt-score-shared',
  modelVersion: 'GPT-shared-poisson-score-v2-market-blend-30-70-2026-12-01',
  freshnessGateSeconds: 300,
  notes: 'Experimental comparison only. Official vote shares are market choices, not calibrated true outcome probabilities. No injury/suspension/availability/lineup adjustment. Research-only; not a production model or market-weight change.'
});
function readJsonl(file) {
  return fs.readFileSync(path.join(ROOT, file), 'utf8').trim().split(/\r?\n/).filter(Boolean).map(JSON.parse);
}
function readV1Rows(files = CONFIG.v1Paths) {
  return files.flatMap(readJsonl);
}
function latestV1Rows(v1Rows, options = CONFIG) {
  if (!Array.isArray(v1Rows) || v1Rows.length < 13) throw new Error('V1 history must contain all 13 match rows');
  const ids = new Set();
  const byMatch = new Map();
  for (const row of v1Rows) {
    if (row.product !== options.product || row.round !== options.round) throw new Error('V1 product/round mismatch');
    if (!Number.isInteger(row.matchNumber) || row.matchNumber < 1 || row.matchNumber > 13) throw new Error('invalid V1 match number');
    if (!row.predictionId || ids.has(row.predictionId)) throw new Error('duplicate or missing V1 predictionId');
    ids.add(row.predictionId);
    if (!Number.isFinite(Date.parse(row.predictionConfirmedAt))) throw new Error('invalid V1 predictionConfirmedAt');
    const probabilities = row.outcomeProbabilities;
    if (!probabilities || !['1','0','2'].every(k => Number.isFinite(probabilities[k]) && probabilities[k] >= 0) || Math.abs(['1','0','2'].reduce((s,k)=>s+probabilities[k],0)-1)>1e-6) throw new Error('invalid V1 1/X/2 vector');
    const list = byMatch.get(row.matchNumber) || [];
    list.push(row);
    byMatch.set(row.matchNumber, list);
  }
  if (byMatch.size !== 13) throw new Error('V1 must cover all 13 match numbers');
  const latest = [];
  for (let n=1;n<=13;n++) {
    const list = byMatch.get(n);
    if (!list) throw new Error('missing V1 match ' + n);
    list.sort((a,b)=>Date.parse(a.predictionConfirmedAt)-Date.parse(b.predictionConfirmedAt));
    for (let i=1;i<list.length;i++) {
      if (list[i].revisionOf !== list[i-1].predictionId) throw new Error('broken V1 revision chain for match ' + n);
      if (Date.parse(list[i].predictionConfirmedAt) <= Date.parse(list[i-1].predictionConfirmedAt)) throw new Error('non-increasing V1 revision time for match ' + n);
    }
    latest.push(list[list.length-1]);
  }
  return latest;
}
function validateMarketSnapshot(snapshot, options = CONFIG, nowMs = Date.now()) {
  if (!snapshot || snapshot.product !== options.product || snapshot.round !== options.round || snapshot.reportType !== 'official_market_observation') throw new Error('official toto13 round 1676 market snapshot required');
  if (!OFFICIAL_URLS.has(snapshot.sourceUrl) || !String(snapshot.source || '').includes('公式')) throw new Error('market source is not the exact official toto vote page');
  const displayMs = Date.parse(snapshot.pageDisplayAt);
  const retrievedMs = Date.parse(snapshot.retrievedAt);
  if (!Number.isFinite(displayMs) || !Number.isFinite(retrievedMs)) throw new Error('official market display/retrieval timestamps are required');
  if (retrievedMs < displayMs || nowMs < retrievedMs) throw new Error('invalid official market timestamp order');
  const captureAgeSeconds = (retrievedMs - displayMs) / 1000;
  if (Number.isFinite(snapshot.displayAgeSeconds) && Math.abs(snapshot.displayAgeSeconds - captureAgeSeconds) > 1) throw new Error('saved market displayAgeSeconds does not match timestamps');
  const generationAgeSeconds = (nowMs - displayMs) / 1000;
  const retrievalAgeSeconds = (nowMs - retrievedMs) / 1000;
  if (captureAgeSeconds > options.freshnessGateSeconds || generationAgeSeconds > options.freshnessGateSeconds || retrievalAgeSeconds > options.freshnessGateSeconds) {
    throw new Error('official market snapshot is stale at generation time (300-second gate)');
  }
  if (snapshot.stale !== false || snapshot.eligibleForV2 !== true || snapshot.freshnessGateSeconds !== options.freshnessGateSeconds) throw new Error('official market snapshot is not marked V2-eligible');
  if (snapshot.summary?.matchCount !== 13 || !snapshot.summary.percentageRowsReconcileTo100 || !snapshot.summary.voteCountsPerMatchConsistent) throw new Error('official market summary reconciliation failed');
  if (JSON.stringify(snapshot.outcomeOrder) !== JSON.stringify(['1', 'X', '2'])) throw new Error('official market outcome order must be 1/X/2');
  if (!Array.isArray(snapshot.matches) || snapshot.matches.length !== 13) throw new Error('official market must contain exactly 13 matches');
  const totalVotes = snapshot.summary.votesPerMatch;
  if (!Number.isInteger(totalVotes) || totalVotes <= 0) throw new Error('invalid official votes-per-match summary');
  for (let i=0;i<13;i++) {
    const m=snapshot.matches[i];
    if (m.matchNumber !== i+1) throw new Error('official market match order must be 1..13');
    if (!m.home || !m.away || !m.votes || !m.voteSharePct) throw new Error('official market row is incomplete');
    if (![m.votes.home,m.votes.draw,m.votes.away].every(n => Number.isInteger(n) && n >= 0)) throw new Error('official vote counts are invalid for match ' + m.matchNumber);
    const voteSum = m.votes.home + m.votes.draw + m.votes.away;
    if (voteSum !== totalVotes) throw new Error('official vote counts do not reconcile for match ' + m.matchNumber);
    const pct = m.voteSharePct;
    if (![pct.home,pct.draw,pct.away].every(Number.isFinite) || Math.abs(pct.home+pct.draw+pct.away-100)>0.011) throw new Error('official vote percentages do not sum to 100 for match ' + m.matchNumber);
    // The official page's displayed percentages are authoritative. They may differ
    // by 0.01 percentage point from a recomputation over integer vote counts due
    // to page-side rounding; do not replace the displayed values with recalculated shares.
  }
  if (snapshot.summary.totalVoteCounts !== totalVotes*13) throw new Error('official total vote count does not reconcile');
  return { displayMs, retrievedMs, captureAgeSeconds, generationAgeSeconds, retrievalAgeSeconds };
}
function marketShareFromDisplayedPercentages(marketRow) {
  return {
    '1': marketRow.voteSharePct.home / 100,
    '0': marketRow.voteSharePct.draw / 100,
    '2': marketRow.voteSharePct.away / 100
  };
}
function jstTimestampTag(nowMs) {
  const d = new Date(nowMs + 9 * 60 * 60 * 1000);
  const pad = n => String(n).padStart(2,'0');
  return String(d.getUTCFullYear()) + pad(d.getUTCMonth()+1) + pad(d.getUTCDate()) + 'T' + pad(d.getUTCHours()) + pad(d.getUTCMinutes()) + pad(d.getUTCSeconds()) + 'JST';
}
function buildRows(v1Rows, marketSnapshot, options = CONFIG, nowMs = Date.now(), marketSnapshotPath = options.defaultMarketPath) {
  const bases = latestV1Rows(v1Rows, options);
  validateMarketSnapshot(marketSnapshot, options, nowMs);
  const tag = jstTimestampTag(nowMs);
  return bases.map(base => {
    const market = marketSnapshot.matches.find(row => row.matchNumber === base.matchNumber);
    if (!market) throw new Error('missing official market row for match ' + base.matchNumber);
    if (market.home !== base.homeTeam || market.away !== base.awayTeam) throw new Error('official market team mismatch for match ' + base.matchNumber);
    const deadlineMs = Date.parse(base.deadlineAt);
    if (!Number.isFinite(deadlineMs) || deadlineMs <= nowMs) throw new Error('toto13 round 1676 deadline is invalid or has passed');
    const marketVoteShare = marketShareFromDisplayedPercentages(market);
    const outcomeProbabilities = blendOutcomeProbabilities(base.outcomeProbabilities, marketVoteShare);
    return {
      ...base,
      product: options.product,
      marketType: options.marketType,
      productMatchNumber: market.matchNumber,
      predictionId: options.idPrefix + '-' + String(base.matchNumber).padStart(2,'0') + '-v2-market-' + tag,
      predictionConfirmedAt: new Date(nowMs).toISOString(),
      revisionOf: base.predictionId,
      outcomeProbabilities,
      modelVersion: options.modelVersion,
      dataSource: 'V2 probability-level blend: 30% latest GPT Poisson V1 + 70% official displayed toto13 vote share. Base V1 row ' + base.predictionId + '; base provenance: ' + base.dataSource + '; official market snapshot ' + marketSnapshotPath + '; page display ' + marketSnapshot.pageDisplayAt + '; retrieved ' + marketSnapshot.retrievedAt + '.',
      notes: options.notes,
      baseModelOutcomeProbabilities: base.outcomeProbabilities,
      marketVoteShare,
      marketVoteSharePct: market.voteSharePct,
      marketVotes: market.votes,
      blendWeights: WEIGHTS,
      marketDataSource: marketSnapshot.source,
      marketDataUrl: marketSnapshot.sourceUrl,
      marketOfficialDisplayAt: marketSnapshot.pageDisplayAt,
      marketRetrievedAt: marketSnapshot.retrievedAt,
      marketSnapshotPath
    };
  });
}
function writeRowsExclusive(file, rows, root = ROOT) {
  const absolute = path.join(root, file);
  fs.writeFileSync(absolute, rows.map(row => JSON.stringify(row)).join('\n') + '\n', { flag: 'wx' });
  return absolute;
}
function main(argv = process.argv.slice(2)) {
  const marketPath = argv[0] || CONFIG.defaultMarketPath;
  const outputPath = argv[1] || CONFIG.outputPath;
  const absoluteOutput = path.join(ROOT, outputPath);
  if (fs.existsSync(absoluteOutput)) throw new Error('refusing to overwrite existing V2 output: ' + outputPath);
  const v1Rows = readV1Rows();
  const marketSnapshot = JSON.parse(fs.readFileSync(path.join(ROOT, marketPath), 'utf8'));
  const rows = buildRows(v1Rows, marketSnapshot, CONFIG, Date.now(), marketPath);
  writeRowsExclusive(outputPath, rows);
  process.stdout.write(JSON.stringify({ product: CONFIG.product, round: CONFIG.round, rows: rows.length, generatedAt: rows[0].predictionConfirmedAt, predictionIds: rows.map(row => row.predictionId) }, null, 2) + '\n');
}
if (require.main === module) {
  try { main(); }
  catch (error) { process.stderr.write(String(error.message || error) + '\n'); process.exitCode = 1; }
}
module.exports = { CONFIG, readJsonl, readV1Rows, latestV1Rows, validateMarketSnapshot, marketShareFromDisplayedPercentages, buildRows, writeRowsExclusive };
