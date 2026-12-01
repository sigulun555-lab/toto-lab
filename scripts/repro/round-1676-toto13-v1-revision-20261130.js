'use strict';
const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const { execFileSync } = require('node:child_process');

const root = path.resolve(__dirname, '../..');
const gptCurrent = path.join(root, 'gpt-current');
const gptPrior = path.join(root, 'gpt-prior');
const schedulePath = path.join(root, 'data/schedule/round_1676.json');
const scheduleManifestPath = path.join(root, 'reports/round_1676_schedule_manifest.json');
const teamNewsPath = path.join(root, 'reports/round_1676_toto13_team_news_recheck_20261130T0059JST.json');
const suspensionRecheckPath = path.join(root, 'reports/round_1676_toto13_official_suspension_recheck_20261130T0927JST.json');
const scheduleCrosscheckPath = path.join(root, 'reports/round_1676_official_schedule_crosscheck_20261130T0059JST.json');
const marketSnapshotPath = path.join(root, 'reports/round_1676_toto13_official_market_snapshot_20261130T0917JST.json');
const v2AuditPath = path.join(root, 'reports/round_1676_toto13_v2_definition_audit_20261130T0927JST.json');
const j2CrosscheckPath = path.join(root, 'reports/round_1676_official_j2_schedule_crosscheck_20261129T0704JST.json');
const oldRowsPath = path.join(root, 'predictions/round_1676_ChatGPT_shared_score_v1_revision_20261129071609JST.jsonl');
const oldManifestPath = path.join(root, 'reports/round_1676_toto13_v1_revision_manifest_20261129071609JST.json');
const originalRowsPath = path.join(root, 'predictions/round_1676_ChatGPT_shared_score_v1.jsonl');
const originalManifestPath = path.join(root, 'reports/round_1676_toto13_v1_manifest_20261128T1905JST.json');
const artifactDir = path.join(root, 'artifacts/round_1676_toto13_v1_revision_20261130');
const deadlineAt = '2026-12-05T12:50:00+09:00';
const deadlineAtUtc = '2026-12-05T03:50:00.000Z';
const modelVersion = 'GPT-shared-poisson-score-v1-2026-11-28';
const expected = Object.freeze({
  currentGptCommit: '23eda4c7b41d98f0fb524cfbd5eac82beeaf493d',
  priorGptCommit: 'ac1a7dcceb57f927158f9ca52227fad1566cfcdd',
  modelBlob: '20cde0fc85016db3ef7abac7d2bb485510ba4e22',
  currentHistoryBlob: '2f6e04f1aa3f299755ca9bd033a1f7866c2673a8',
  priorHistoryBlob: '295ece76cdafd25542b1e85c765a4967b05d1227',
  aliasesBlob: '5de22584524ff4c07ddac1d27f49afbbbc5f88ab',
  parserBlob: 'ef557e084cab802df7830d949bd1f52ddee5db7c',
  scheduleBlob: '10327e8e969d057e9a8c2d347a463b20dcb8c06b',
  scheduleManifestBlob: 'f3fe3f834dffea613af966dc0559642278d3716c',
  teamNewsUpdateBlob: '33be73f2d244f868caf84057e81c309d2a55e80c',
  teamNewsRecheckBlob: 'cc7a5be0f61aafb071a2160021c1d37323e98705',
  suspensionRecheckBlob: 'e9869fe89bd5afaae0163038b0e53fd52ea3048d',
  scheduleCrosscheckBlob: '1fc8426d7e80de58415435416278141b2926ec09',
  marketBlob: 'e894f10e183c4d8d11bc431ecc663f6829774527',
  v2AuditBlob: 'db94cd3b373536d397dd52a44fa8eabc67397788',
  oldRowsBlob: '875445fb9611963df39800e1382896d606b3885b',
  oldManifestBlob: '35c9a79bdc3d70699cbf1ee7d9f51da36ab55e20',
  originalRowsBlob: 'a5839ef08ced555f9629b4f88db7b1292343f221',
  originalManifestBlob: '97f7d06dcb90c1f54aaf90b178c6ad4634309fcc'
});
const hashObject = (repo, file) => execFileSync('git', ['-C', repo, 'hash-object', file], { encoding: 'utf8' }).trim();
const currentHead = execFileSync('git', ['-C', gptCurrent, 'rev-parse', 'HEAD'], { encoding: 'utf8' }).trim();
const priorHead = execFileSync('git', ['-C', gptPrior, 'rev-parse', 'HEAD'], { encoding: 'utf8' }).trim();
assert.equal(currentHead, expected.currentGptCommit, 'current GPT main commit');
assert.equal(priorHead, expected.priorGptCommit, 'prior V1 GPT commit');
assert.equal(hashObject(gptCurrent, 'model.js'), expected.modelBlob, 'current model.js blob');
assert.equal(hashObject(gptPrior, 'model.js'), expected.modelBlob, 'prior model.js blob');
assert.equal(hashObject(gptCurrent, 'data/history.json'), expected.currentHistoryBlob, 'current history blob');
assert.equal(hashObject(gptPrior, 'data/history.json'), expected.priorHistoryBlob, 'prior history blob');
assert.equal(hashObject(gptCurrent, 'data/team_aliases.json'), expected.aliasesBlob, 'current team aliases blob');
assert.equal(hashObject(gptPrior, 'data/team_aliases.json'), expected.aliasesBlob, 'prior team aliases blob');
assert.equal(hashObject(gptCurrent, 'scripts/auto_pipeline.js'), expected.parserBlob, 'current history parser blob');
assert.equal(hashObject(gptPrior, 'scripts/auto_pipeline.js'), expected.parserBlob, 'prior history parser blob');
assert.equal(hashObject(root, 'data/schedule/round_1676.json'), expected.scheduleBlob, 'official schedule JSON blob');
assert.equal(hashObject(root, 'reports/round_1676_schedule_manifest.json'), expected.scheduleManifestBlob, 'official schedule manifest blob');
assert.equal(hashObject(root, 'reports/round_1676_toto13_team_news_update_20261129T0109JST.json'), expected.teamNewsUpdateBlob, 'official suspension addendum blob');
assert.equal(hashObject(root, teamNewsPath), expected.teamNewsRecheckBlob, 'full 26-club team-news recheck blob');
assert.equal(hashObject(root, suspensionRecheckPath), expected.suspensionRecheckBlob, 'latest official suspension recheck blob');
assert.equal(hashObject(root, oldRowsPath), expected.oldRowsBlob, 'previous V1 revision rows must remain byte-identical');
assert.equal(hashObject(root, oldManifestPath), expected.oldManifestBlob, 'previous V1 revision manifest must remain byte-identical');
assert.equal(hashObject(root, originalRowsPath), expected.originalRowsBlob, 'original V1 rows must remain byte-identical');
assert.equal(hashObject(root, originalManifestPath), expected.originalManifestBlob, 'original V1 manifest must remain byte-identical');
assert.equal(hashObject(root, scheduleCrosscheckPath), expected.scheduleCrosscheckBlob, 'full official schedule cross-check blob');
assert.equal(hashObject(root, marketSnapshotPath), expected.marketBlob, 'official market snapshot blob');
assert.equal(hashObject(root, v2AuditPath), expected.v2AuditBlob, 'V2 definition audit blob');

const schedule = JSON.parse(fs.readFileSync(schedulePath, 'utf8'));
const scheduleManifest = JSON.parse(fs.readFileSync(scheduleManifestPath, 'utf8'));
const teamNews = JSON.parse(fs.readFileSync(teamNewsPath, 'utf8'));
const suspensionRecheck = JSON.parse(fs.readFileSync(suspensionRecheckPath, 'utf8'));
const j2Crosscheck = JSON.parse(fs.readFileSync(j2CrosscheckPath, 'utf8'));
const scheduleCrosscheck = JSON.parse(fs.readFileSync(scheduleCrosscheckPath, 'utf8'));
const marketSnapshot = JSON.parse(fs.readFileSync(marketSnapshotPath, 'utf8'));
const v2Audit = JSON.parse(fs.readFileSync(v2AuditPath, 'utf8'));
const currentHistoryDoc = JSON.parse(fs.readFileSync(path.join(gptCurrent, 'data/history.json'), 'utf8'));
const priorHistoryDoc = JSON.parse(fs.readFileSync(path.join(gptPrior, 'data/history.json'), 'utf8'));
const currentHistory = currentHistoryDoc.history;
const priorHistory = priorHistoryDoc.history;
const oldRows = fs.readFileSync(oldRowsPath, 'utf8').trim().split('\n').map(JSON.parse);
const oldManifest = JSON.parse(fs.readFileSync(oldManifestPath, 'utf8'));
const originalRows = fs.readFileSync(originalRowsPath, 'utf8').trim().split('\n').map(JSON.parse);
const originalManifest = JSON.parse(fs.readFileSync(originalManifestPath, 'utf8'));
const { predict, canonical } = require(path.join(gptCurrent, 'model.js'));

assert.equal(schedule.round, 1676);
assert.equal(scheduleManifest.round, 1676);
assert.equal(schedule.matches.length, 13);
assert.equal(scheduleManifest.fixtureCount, 13);
assert.deepEqual(schedule.matches.map(x => x.matchNumber).sort((a,b)=>a-b), Array.from({length:13},(_,i)=>i+1));
assert.deepEqual(scheduleManifest.products.toto13.matchNumbers, Array.from({length:13},(_,i)=>i+1));
assert.deepEqual(scheduleManifest.products.miniTotoA.toto13MatchNumbers, [1,2,3,4,5]);
assert.deepEqual(scheduleManifest.products.miniTotoB.toto13MatchNumbers, [6,7,8,9,10]);
assert.deepEqual(scheduleManifest.products.totoGOAL3.toto13MatchNumbers, [1,4,5]);
assert.equal(scheduleManifest.products.totoGOAL3.teamSideCount, 6);
assert.equal(scheduleManifest.networkDeadlineAt, deadlineAt);
assert.equal(oldRows.length, 13);
assert.equal(originalRows.length, 13);
assert.equal(oldManifest.predictionFile.rows, 13);
assert.equal(oldManifest.predictionFile.revisionOfLinks, 13);
assert.equal(oldManifest.predictionFile.sha256, crypto.createHash('sha256').update(fs.readFileSync(oldRowsPath)).digest('hex'));
assert.equal(originalManifest.predictionFile.sha256, crypto.createHash('sha256').update(fs.readFileSync(originalRowsPath)).digest('hex'));
assert.deepEqual(oldRows.map(x=>x.matchNumber), Array.from({length:13},(_,i)=>i+1));
assert.equal(new Set(oldRows.map(x=>x.predictionId)).size, 13);
assert.ok(oldRows.every(x=>x.product==='toto13' && x.round===1676 && x.revisionOf===originalRows.find(o=>o.matchNumber===x.matchNumber).predictionId));

assert.equal(currentHistory.length, 567);
assert.equal(priorHistory.length, 544);
assert.equal(currentHistoryDoc.updatedAt, '2026-11-29T20:29:03.922Z');
assert.equal(priorHistoryDoc.updatedAt, '2026-11-28T19:59:05.210Z');
assert.equal(new Set(currentHistory.map(x=>x.fetchedAt)).size, 1);
assert.equal(new Set(currentHistory.map(x=>x.fetchedAt)).values().next().value, currentHistoryDoc.updatedAt);
assert.ok(currentHistory.every((x,i)=>i===0||currentHistory[i-1].date<=x.date), 'current history must be date sorted');
assert.equal(currentHistory.reduce((m,x)=>x.date>m?x.date:m,''), '2026-11-29');
const key = x => [x.date,x.home,x.away].join('|');
const currentKeys = new Set(currentHistory.map(key));
const priorKeys = new Set(priorHistory.map(key));
assert.equal(currentKeys.size, currentHistory.length, 'current raw match keys unique');
assert.equal(priorKeys.size, priorHistory.length, 'prior raw match keys unique');
const addedMatches = currentHistory.filter(x=>!priorKeys.has(key(x))).map(x=>({date:x.date,home:x.home,away:x.away,score:x.score,home_goals:x.home_goals,away_goals:x.away_goals,fetchedAt:x.fetchedAt})).sort((a,b)=>key(a).localeCompare(key(b)));
const removedMatches = priorHistory.filter(x=>!currentKeys.has(key(x)));
const changedMatches = currentHistory.filter(x=>{
  const old = priorHistory.find(p=>key(p)===key(x));
  return old && [x.score,x.home_goals,x.away_goals].join('|') !== [old.score,old.home_goals,old.away_goals].join('|');
});
assert.equal(changedMatches.length,0,'no existing result content changed');
assert.equal(addedMatches.length, 23, 'exactly 23 new results since previous V1 revision');
assert.equal(removedMatches.length, 0, 'no prior history row removed');
assert.ok(addedMatches.every(x=>x.date==='2026-11-29'));
assert.ok(addedMatches.every(x=>x.fetchedAt===currentHistoryDoc.updatedAt));
assert.equal(oldManifest.model.blobSha, expected.modelBlob);
assert.equal(oldManifest.input.historyBlobSha, expected.priorHistoryBlob);
assert.equal(oldManifest.input.teamAliasesBlobSha, expected.aliasesBlob);
assert.equal(oldManifest.input.parserBlobSha, expected.parserBlob);

assert.equal(teamNews.round, 1676);
assert.equal(teamNews.clubSearchCoverage.length, 26);
assert.ok(teamNews.clubSearchCoverage.every(x=>x.queryIssued===true));
assert.equal(teamNews.lineups.predictedLineups, 'not confirmed');
assert.ok(teamNews.officialTeamNewsFindings.some(t=>t.team==='東京ヴェルディ' && t.officialSources.some(s=>s.player==='新井 悠太' && s.type==='suspension' && s.detail.includes('2026-12-05'))));
assert.equal(teamNews.predictionHandling.injuryOrSuspensionProbabilityAdjustmentApplied, false);
assert.equal(teamNews.predictionHandling.toto13V2Generated, false);
assert.equal(teamNews.predictionHandling.miniTotoAorBGenerated, false);
assert.equal(teamNews.predictionHandling.newGOAL3ForecastGenerated, false);
assert.equal(suspensionRecheck.round, 1676);
assert.equal(suspensionRecheck.source.url, 'https://aboutj.jleague.jp/corporate//news/article/122');
assert.equal(suspensionRecheck.confirmedSuspensions[0].suspensionMatches[1].toto13MatchNumber, 3);
assert.equal(suspensionRecheck.officialStartingLineupsPublished, false);
assert.equal(j2Crosscheck.round, 1676);
assert.deepEqual(j2Crosscheck.crossCheckedToto13MatchNumbers, [10,11,12,13]);
assert.equal(j2Crosscheck.fixtures.length, 4);
for (const f of j2Crosscheck.fixtures) {
  const expectedFixture = schedule.matches.find(x=>x.matchNumber===f.matchNumber);
  assert.ok(expectedFixture, 'J2 official cross-check match number exists');
  assert.equal(f.date, expectedFixture.date);
  assert.equal(f.homeTeam, expectedFixture.homeTeam);
  assert.equal(f.awayTeam, expectedFixture.awayTeam);
}
assert.equal(j2Crosscheck.marketSnapshot.eligibleForV2, false);
assert.ok(j2Crosscheck.marketSnapshot.displayAgeSeconds > j2Crosscheck.marketSnapshot.freshnessGateSeconds);
assert.equal(scheduleCrosscheck.round, 1676);
assert.equal(scheduleCrosscheck.correction.j1.matches.length, 9);
assert.equal(marketSnapshot.round, 1676);
assert.equal(marketSnapshot.marketType, 'toto13');
assert.equal(marketSnapshot.stale, true);
assert.equal(marketSnapshot.useForV2, false);
assert.ok(marketSnapshot.displayAgeSeconds > marketSnapshot.stalenessGateSeconds);
assert.equal(v2Audit.round, 1676);
assert.equal(v2Audit.decision.toto13V2Generated, false);

const generatedAtUtc = process.env.PREDICTION_GENERATED_AT || new Date().toISOString();
assert.ok(Number.isFinite(Date.parse(generatedAtUtc)), 'valid actual generation timestamp');
const generatedAtJst = new Date(Date.parse(generatedAtUtc)+9*60*60*1000).toISOString().replace('Z','+09:00');
const timestampTag = generatedAtJst.slice(0,19).replace(/[-:T]/g,'')+'JST';
const round8 = x => Number(x.toFixed(8));
const close = (a,b,tol=1e-7) => assert.ok(Math.abs(a-b)<=tol,'probability mismatch: '+a+' vs '+b);
const fixtures = [...schedule.matches].sort((a,b)=>a.matchNumber-b.matchNumber);
const oldByMatch = new Map(oldRows.map(x=>[x.matchNumber,x]));
const source = currentHistoryDoc.source;
const priorRevisionByMatch = new Map(oldRows.map(x=>[x.matchNumber,x]));
const rows = fixtures.map(fixture => {
  const p = predict(currentHistory, {home:fixture.homeTeam,away:fixture.awayTeam,date:fixture.date});
  const homeTarget = canonical(fixture.homeTeam);
  const awayTarget = canonical(fixture.awayTeam);
  const prior = currentHistory.filter(m=>m.date<fixture.date && Number.isFinite(m.home_goals) && Number.isFinite(m.away_goals));
  const homePrior = prior.filter(m=>canonical(m.home)===homeTarget||canonical(m.away)===homeTarget).slice(-12);
  const awayPrior = prior.filter(m=>canonical(m.home)===awayTarget||canonical(m.away)===awayTarget).slice(-12);
  assert.equal(homePrior.length,12,'12 prior matches required for '+fixture.homeTeam);
  assert.equal(awayPrior.length,12,'12 prior matches required for '+fixture.awayTeam);
  assert.equal(p.historyHomeMatches,12);
  assert.equal(p.historyAwayMatches,12);
  const old = priorRevisionByMatch.get(fixture.matchNumber);
  assert.ok(old,'previous V1 revision row exists');
  assert.equal(old.homeTeam,fixture.homeTeam);
  assert.equal(old.awayTeam,fixture.awayTeam);
  return {
    schemaVersion:1,
    product:'toto13',
    round:1676,
    matchNumber:fixture.matchNumber,
    predictionId:'toto-1676-chatgpt-score-shared-'+String(fixture.matchNumber).padStart(2,'0')+'-v1-rev-'+timestampTag,
    modelName:'ChatGPT',
    modelVersion,
    predictionConfirmedAt:generatedAtUtc,
    deadlineAt,
    homeTeam:fixture.homeTeam,
    awayTeam:fixture.awayTeam,
    homeExpectedGoals:round8(p.homeExpectedGoals),
    awayExpectedGoals:round8(p.awayExpectedGoals),
    homeGoalProbabilities:p.homeGoalProbabilities.map(round8),
    awayGoalProbabilities:p.awayGoalProbabilities.map(round8),
    outcomeProbabilities:{
      '1':round8(p.probabilities['1']),
      '0':round8(p.probabilities['0']),
      '2':round8(p.probabilities['2'])
    },
    historyHomeMatches:p.historyHomeMatches,
    historyAwayMatches:p.historyAwayMatches,
    historyMatchesPerTeam:12,
    revisionOf:old.predictionId,
    dataSource:'GPT model.js predict(history, fixture) at '+currentHead+'; history from '+source.name+' ('+source.url+'), fetchedAt '+currentHistoryDoc.updatedAt+'. 23 additional 2026-11-29 community-mirror results versus the previous 544-row snapshot.',
    notes:'V1 revision-2 from refreshed history only. No market blend. Confirmed suspension and official Kyoto injury notices are recorded but not adjusted; 26-club availability remains incomplete and official starting lineups are not published.'
  };
});
assert.equal(rows.length,13);
assert.equal(new Set(rows.map(x=>x.predictionId)).size,13);
assert.equal(new Set(rows.map(x=>x.revisionOf)).size,13);
assert.deepEqual(rows.map(x=>x.matchNumber),Array.from({length:13},(_,i)=>i+1));
assert.ok(rows.every(x=>x.product==='toto13'&&x.round===1676&&x.revisionOf));
assert.ok(rows.every(x=>!('marketBlend' in x)&&!('marketWeights' in x)));
for (const row of rows) {
  close(row.homeGoalProbabilities.reduce((a,b)=>a+b,0),1);
  close(row.awayGoalProbabilities.reduce((a,b)=>a+b,0),1);
  close(Object.values(row.outcomeProbabilities).reduce((a,b)=>a+b,0),1);
  assert.equal(row.predictionConfirmedAt,generatedAtUtc);
  assert.equal(row.deadlineAt,deadlineAt);
}
assert.ok(Date.parse(generatedAtUtc)<Date.parse(deadlineAtUtc),'generation must be before deadline');

const rowsText = rows.map(x=>JSON.stringify(x)).join('\n')+'\n';
const rowsSha256 = crypto.createHash('sha256').update(rowsText).digest('hex');
const j2CrosscheckBlob = hashObject(root,'reports/round_1676_official_j2_schedule_crosscheck_20261129T0704JST.json');
const revisionFile = 'predictions/round_1676_ChatGPT_shared_score_v1_revision_'+timestampTag+'.jsonl';
const manifestFile = 'reports/round_1676_toto13_v1_revision_manifest_'+timestampTag+'.json';
const manifest = {
  schemaVersion:1,
  product:'toto13',
  round:1676,
  predictionVersion:'V1-revision-2',
  status:'generated_by_actual_pinned_gpt_model_saved_on_dedicated_branch',
  generatedAtJst,
  generatedAtUtc,
  deadlineAt,
  deadlineAtUtc,
  revisionTag:timestampTag,
  model:{repository:'sigulun555-lab/gpt',commit:currentHead,path:'model.js',blobSha:expected.modelBlob,function:'predict(history, fixture)',version:modelVersion},
  input:{
    repository:'sigulun555-lab/gpt',
    commit:currentHead,
    historyPath:'data/history.json',
    historyBlobSha:expected.currentHistoryBlob,
    historyRows:currentHistory.length,
    priorHistoryCommit:priorHead,
    priorHistoryBlobSha:expected.priorHistoryBlob,
    priorHistoryRows:priorHistory.length,
    addedMatchCount:addedMatches.length,
    removedMatchCount:removedMatches.length,
    changedMatchCount:changedMatches.length,
    addedMatches,
    latestResultDate:'2026-11-29',
    fetchedAt:currentHistoryDoc.updatedAt,
    fetchedAtUniqueCount:new Set(currentHistory.map(x=>x.fetchedAt)).size,
    sourceUrl:source.url,
    sourceName:source.name,
    sourceKind:source.kind,
    teamAliasesPath:'data/team_aliases.json',
    teamAliasesBlobSha:expected.aliasesBlob,
    teamAliasesUpdatedAt:JSON.parse(fs.readFileSync(path.join(gptCurrent,'data/team_aliases.json'),'utf8')).updatedAt,
    parserPath:'scripts/auto_pipeline.js',
    parserBlobSha:expected.parserBlob,
    dateSorted:true
  },
  originalV1:{
    predictionFile:originalRowsPath.replace(root+'/',''),
    predictionBlobSha:expected.originalRowsBlob,
    predictionSha256:crypto.createHash('sha256').update(fs.readFileSync(originalRowsPath)).digest('hex'),
    manifestBlobSha:expected.originalManifestBlob,
    rows:originalRows.length,
    preserved:true
  },
  previousRevision:{
    predictionFile:oldRowsPath.replace(root+'/',''),
    predictionBlobSha:expected.oldRowsBlob,
    predictionSha256:crypto.createHash('sha256').update(fs.readFileSync(oldRowsPath)).digest('hex'),
    manifestBlobSha:expected.oldManifestBlob,
    revisionTag:'20261129071609JST',
    generatedAtUtc:oldManifest.generatedAtUtc,
    rows:oldRows.length,
    revisionOfLinks:oldRows.filter(x=>x.revisionOf).length,
    preserved:true
  },
  officialSchedule:{
    sourceUrl:scheduleManifest.sourceUrl,
    pageDisplayedAt:scheduleManifest.pageDisplayedAt,
    retrievedAt:scheduleManifest.retrievedAt,
    snapshotBranch:scheduleManifest.snapshotBranch,
    snapshotCommit:scheduleManifest.snapshotCommit,
    scheduleBlobSha:expected.scheduleBlob,
    scheduleManifestBlobSha:expected.scheduleManifestBlob,
    fixtureCount:13,
    officialFixtures:scheduleManifest.fixtures
  },
  officialJLeagueCrosscheck:{
    path:'reports/round_1676_official_j2_schedule_crosscheck_20261129T0704JST.json',
    blobSha:j2CrosscheckBlob,
    sourceUrl:j2Crosscheck.source.url,
    retrievedAt:j2Crosscheck.source.retrievedAt,
    crossCheckedToto13MatchNumbers:j2Crosscheck.crossCheckedToto13MatchNumbers
  },
  officialScheduleCrossCheck:{
    path:'reports/round_1676_official_schedule_crosscheck_20261130T0059JST.json',
    blobSha:expected.scheduleCrosscheckBlob,
    checkedAt:scheduleCrosscheck.checkedAt,
    correction:scheduleCrosscheck.correction
  },
  teamNewsAudit:{
    path:'reports/round_1676_toto13_team_news_recheck_20261130T0059JST.json',
    blobSha:expected.teamNewsRecheckBlob,
    checkedAt:teamNews.checkedAt,
    fullClubSweepAt:teamNews.checkedAt,
    fullClubSweepRecheckedAtRevisionGeneration:false,
    latestOfficialSuspensionRecheck:{
      path:'reports/round_1676_toto13_official_suspension_recheck_20261130T0927JST.json',
      blobSha:expected.suspensionRecheckBlob,
      checkedAt:suspensionRecheck.checkedAt,
      sourceUrl:suspensionRecheck.source.url,
      publishedDate:suspensionRecheck.source.publishedDate,
      confirmedSuspensions:suspensionRecheck.confirmedSuspensions,
      scope:suspensionRecheck.recheckScope
    },
    officialCardDisplayedAt:teamNews.officialCard.displayedAt,
    clubSearchCount:teamNews.clubSearchCoverage.length,
    all26ClubQueriesIssued:teamNews.clubSearchCoverage.length===26 && teamNews.clubSearchCoverage.every(x=>x.queryIssued===true),
    all26AvailabilityFullyVerified:false,
    officialStartingLineupsPublished:false,
    officialTeamNewsFindings:teamNews.officialTeamNewsFindings,
    lineups:teamNews.lineups,
    predictionHandling:teamNews.predictionHandling,
    limitations:teamNews.limitations
  },
  marketSnapshot:{
    path:'reports/round_1676_toto13_official_market_snapshot_20261130T0917JST.json',
    blobSha:expected.marketBlob,
    officialDisplayAt:marketSnapshot.officialDisplayAt,
    retrievedAt:marketSnapshot.retrievedAt,
    ageSecondsAtRetrieval:marketSnapshot.displayAgeSeconds,
    ageSecondsAtPredictionGeneration:Math.floor((Date.parse(generatedAtUtc)-Date.parse(marketSnapshot.officialDisplayAt))/1000),
    freshnessGateSeconds:marketSnapshot.stalenessGateSeconds,
    officialPageFreshFetchAtGeneration:false,
    stale:true,
    used:false,
    eligibleForV2:false,
    reason:marketSnapshot.reason
  },
  v2DefinitionAudit:{
    path:'reports/round_1676_toto13_v2_definition_audit_20261130T0927JST.json',
    blobSha:expected.v2AuditBlob,
    modelVersion:v2Audit.existingV2Definition.modelVersion,
    exactFormula:v2Audit.existingV2Definition.exactFormula,
    blendWeights:v2Audit.existingV2Definition.blendWeights,
    generated:false,
    reason:v2Audit.decision.reason
  },
  productSeparation:{
    toto13MatchNumbers:Array.from({length:13},(_,i)=>i+1),
    miniTotoAIndependentPredictionGenerated:false,
    miniTotoBIndependentPredictionGenerated:false,
    totoGOAL3IndependentPredictionGenerated:false,
    totoGOAL3ResearchNotUsed:true
  },
  predictionFile:{
    path:revisionFile,
    rows:rows.length,
    revisionRows:rows.length,
    revisionOfLinks:rows.filter(x=>x.revisionOf).length,
    marketBlend:false,
    sha256:rowsSha256
  },
  teamWindows:fixtures.map(f=>{
    const row=rows.find(x=>x.matchNumber===f.matchNumber);
    return {matchNumber:f.matchNumber,homeTeam:f.homeTeam,awayTeam:f.awayTeam,homePriorMatches:row.historyHomeMatches,awayPriorMatches:row.historyAwayMatches,historyCutoffExclusive:f.date};
  }),
  limitations:[
    'history.json is a community mirror snapshot, not an official J.League publication-time feed.',
    'All 567 current history rows share one fetchedAt timestamp; first-known historical availability is not proven.',
    'The alias map is current at 2026-10-22; its historical as-of mapping is not proven for all earlier targets.',
    'The full 26-club search was last issued at 2026-11-30 00:59 JST; only the official J.League suspension notice was reopened at 09:27 JST, so no fresh 26-club availability sweep is claimed.',
    'Official starting lineups were not published in the sources checked at 2026-11-30 00:59 JST.',
    'The confirmed Arai Yuta suspension and Kyoto injury notices are recorded but are not included in the baseline model.',
    'No V2 was generated because the official toto13 page displayed 09:17 JST and was retrieved at 09:27 JST, exceeding the 300-second freshness gate.',
    'Mini toto A/B and totoGOAL3 predictions were not generated; this file is toto13 only.',
    'GOAL3 research artifacts and k=6/k=10 research results were not used in this prediction.'
  ]
};
fs.mkdirSync(artifactDir,{recursive:true});
fs.writeFileSync(path.join(artifactDir,'predictions.jsonl'),rowsText);
fs.writeFileSync(path.join(artifactDir,'manifest.json'),JSON.stringify(manifest,null,2)+'\n');
fs.writeFileSync(path.join(artifactDir,'timestamp_tag.txt'),timestampTag+'\n');
fs.writeFileSync(path.join(artifactDir,'summary.json'),JSON.stringify({
  product:'toto13',round:1676,rows:13,revisionOfLinks:13,generatedAtUtc,generatedAtJst,timestampTag,
  gptCommit:currentHead,modelBlob:expected.modelBlob,currentHistoryBlob:expected.currentHistoryBlob,
  priorHistoryBlob:expected.priorHistoryBlob,historyRows:currentHistory.length,priorHistoryRows:priorHistory.length,
  addedMatches,removedMatches:removedMatches.length,marketBlend:false,v2Eligible:false,
  officialJ2CrosscheckMatches:4,confirmedSuspensions:1,all26AvailabilityVerified:false,
  originalV1Preserved:true,miniTotoPredictionsGenerated:false,totoGOAL3PredictionsGenerated:false
},null,2)+'\n');
process.stdout.write(JSON.stringify({
  product:'toto13',round:1676,rows:13,revisionOfLinks:13,generatedAtUtc,generatedAtJst,timestampTag,
  gptCommit:currentHead,historyRows:currentHistory.length,priorHistoryRows:priorHistory.length,
  addedMatches,marketBlend:false,v2Eligible:false,officialJ2CrosscheckMatches:4,
  originalV1Preserved:true,miniTotoPredictionsGenerated:false,totoGOAL3PredictionsGenerated:false
},null,2)+'\n');
