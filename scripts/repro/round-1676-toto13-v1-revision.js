'use strict';
const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const { execFileSync } = require('node:child_process');

const root = path.resolve(__dirname, '../..');
const gptCurrent = path.join(root, 'gpt-current');
const gptPrior = path.join(root, 'gpt-input');
const schedulePath = path.join(root, 'data/schedule/round_1676.json');
const scheduleManifestPath = path.join(root, 'reports/round_1676_schedule_manifest.json');
const teamNewsPath = path.join(root, 'reports/round_1676_toto13_team_news_update_20261129T0109JST.json');
const j2CrosscheckPath = path.join(root, 'reports/round_1676_official_j2_schedule_crosscheck_20261129T0704JST.json');
const oldRowsPath = path.join(root, 'predictions/round_1676_ChatGPT_shared_score_v1.jsonl');
const oldManifestPath = path.join(root, 'reports/round_1676_toto13_v1_manifest_20261128T1905JST.json');
const artifactDir = path.join(root, 'artifacts/round_1676_toto13_v1_revision');
const deadlineAt = '2026-12-05T12:50:00+09:00';
const deadlineAtUtc = '2026-12-05T03:50:00.000Z';
const modelVersion = 'GPT-shared-poisson-score-v1-2026-11-28';
const expected = Object.freeze({
  currentGptCommit: 'ac1a7dcceb57f927158f9ca52227fad1566cfcdd',
  priorGptCommit: '38d03bcf8e42b22b26ec16de9886848a00f95fb7',
  modelBlob: '20cde0fc85016db3ef7abac7d2bb485510ba4e22',
  currentHistoryBlob: '295ece76cdafd25542b1e85c765a4967b05d1227',
  priorHistoryBlob: 'bfb8bdc2b2a29c828d3a2041ce6e514a8b40ab6f',
  aliasesBlob: '5de22584524ff4c07ddac1d27f49afbbbc5f88ab',
  parserBlob: 'ef557e084cab802df7830d949bd1f52ddee5db7c',
  scheduleBlob: '10327e8e969d057e9a8c2d347a463b20dcb8c06b',
  scheduleManifestBlob: 'f3fe3f834dffea613af966dc0559642278d3716c',
  teamNewsBlob: '33be73f2d244f868caf84057e81c309d2a55e80c',
  oldRowsBlob: 'a5839ef08ced555f9629b4f88db7b1292343f221',
  oldManifestBlob: '97f7d06dcb90c1f54aaf90b178c6ad4634309fcc'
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
assert.equal(hashObject(root, 'reports/round_1676_toto13_team_news_update_20261129T0109JST.json'), expected.teamNewsBlob, 'official suspension addendum blob');
assert.equal(hashObject(root, 'predictions/round_1676_ChatGPT_shared_score_v1.jsonl'), expected.oldRowsBlob, 'original V1 rows must remain byte-identical');
assert.equal(hashObject(root, 'reports/round_1676_toto13_v1_manifest_20261128T1905JST.json'), expected.oldManifestBlob, 'original V1 manifest must remain byte-identical');

const schedule = JSON.parse(fs.readFileSync(schedulePath, 'utf8'));
const scheduleManifest = JSON.parse(fs.readFileSync(scheduleManifestPath, 'utf8'));
const teamNews = JSON.parse(fs.readFileSync(teamNewsPath, 'utf8'));
const j2Crosscheck = JSON.parse(fs.readFileSync(j2CrosscheckPath, 'utf8'));
const currentHistoryDoc = JSON.parse(fs.readFileSync(path.join(gptCurrent, 'data/history.json'), 'utf8'));
const priorHistoryDoc = JSON.parse(fs.readFileSync(path.join(gptPrior, 'data/history.json'), 'utf8'));
const currentHistory = currentHistoryDoc.history;
const priorHistory = priorHistoryDoc.history;
const oldRows = fs.readFileSync(oldRowsPath, 'utf8').trim().split('\n').map(JSON.parse);
const oldManifest = JSON.parse(fs.readFileSync(oldManifestPath, 'utf8'));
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
assert.equal(oldManifest.predictionFile.rows, 13);
assert.equal(oldManifest.predictionFile.sha256, crypto.createHash('sha256').update(fs.readFileSync(oldRowsPath)).digest('hex'));
assert.deepEqual(oldRows.map(x=>x.matchNumber), Array.from({length:13},(_,i)=>i+1));
assert.equal(new Set(oldRows.map(x=>x.predictionId)).size, 13);
assert.ok(oldRows.every(x=>x.product==='toto13' && x.round===1676 && x.revisionOf===null));

assert.equal(currentHistory.length, 544);
assert.equal(priorHistory.length, 540);
assert.equal(currentHistoryDoc.updatedAt, '2026-11-28T19:59:05.210Z');
assert.equal(new Set(currentHistory.map(x=>x.fetchedAt)).size, 1);
assert.equal(new Set(currentHistory.map(x=>x.fetchedAt)).values().next().value, currentHistoryDoc.updatedAt);
assert.ok(currentHistory.every((x,i)=>i===0||currentHistory[i-1].date<=x.date), 'current history must be date sorted');
assert.equal(currentHistory.reduce((m,x)=>x.date>m?x.date:m,''), '2026-11-28');
const key = x => [x.date,x.home,x.away].join('|');
const currentKeys = new Set(currentHistory.map(key));
const priorKeys = new Set(priorHistory.map(key));
assert.equal(currentKeys.size, currentHistory.length, 'current raw match keys unique');
assert.equal(priorKeys.size, priorHistory.length, 'prior raw match keys unique');
const addedMatches = currentHistory.filter(x=>!priorKeys.has(key(x))).map(x=>({date:x.date,home:x.home,away:x.away,score:x.score,home_goals:x.home_goals,away_goals:x.away_goals,fetchedAt:x.fetchedAt})).sort((a,b)=>key(a).localeCompare(key(b)));
const removedMatches = priorHistory.filter(x=>!currentKeys.has(key(x)));
assert.equal(addedMatches.length, 4, 'exactly four new results since original V1');
assert.equal(removedMatches.length, 0, 'no prior history row removed');
assert.deepEqual(addedMatches.map(x=>key(x)), [
  '2026-11-28|大宮|今治',
  '2026-11-28|柏|広島',
  '2026-11-28|神戸|千葉',
  '2026-11-28|鹿島|岡山'
]);
assert.ok(addedMatches.every(x=>x.fetchedAt===currentHistoryDoc.updatedAt));
assert.equal(oldManifest.model.blobSha, expected.modelBlob);
assert.equal(oldManifest.input.historyBlobSha, expected.priorHistoryBlob);
assert.equal(oldManifest.input.teamAliasesBlobSha, expected.aliasesBlob);
assert.equal(oldManifest.input.parserBlobSha, expected.parserBlob);

assert.equal(teamNews.round, 1676);
assert.equal(teamNews.currentRunLimitations.all26ClubAvailabilityRechecked, false);
assert.equal(teamNews.currentRunLimitations.officialStartingLineupsRechecked, false);
assert.equal(teamNews.relevantConfirmedSuspensions.length, 1);
assert.equal(teamNews.relevantConfirmedSuspensions[0].player, '新井 悠太');
assert.equal(teamNews.relevantConfirmedSuspensions[0].round1676MatchNumber, 3);
assert.ok(teamNews.relevantConfirmedSuspensions[0].suspendedMatches.includes('2026-12-05'));
assert.equal(teamNews.predictionHandling.injuryOrSuspensionAdjustmentApplied, false);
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

const generatedAtUtc = process.env.PREDICTION_GENERATED_AT || new Date().toISOString();
assert.ok(Number.isFinite(Date.parse(generatedAtUtc)), 'valid actual generation timestamp');
const generatedAtJst = new Date(Date.parse(generatedAtUtc)+9*60*60*1000).toISOString().replace('Z','+09:00');
const timestampTag = generatedAtJst.slice(0,19).replace(/[-:T]/g,'')+'JST';
const round8 = x => Number(x.toFixed(8));
const close = (a,b,tol=1e-7) => assert.ok(Math.abs(a-b)<=tol,'probability mismatch: '+a+' vs '+b);
const fixtures = [...schedule.matches].sort((a,b)=>a.matchNumber-b.matchNumber);
const oldByMatch = new Map(oldRows.map(x=>[x.matchNumber,x]));
const source = currentHistoryDoc.source;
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
  const old = oldByMatch.get(fixture.matchNumber);
  assert.ok(old,'original V1 row exists');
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
    dataSource:'GPT model.js predict(history, fixture) at '+currentHead+'; history from '+source.name+' ('+source.url+'), fetchedAt '+currentHistoryDoc.updatedAt+'. Four additional 2026-11-28 community-mirror results versus the original 540-row snapshot.',
    notes:'V1 revision from refreshed history only. No market blend. The confirmed 2026-12-05 suspension of 新井 悠太 (東京ヴェルディ, match 3) is recorded but not adjusted; 26-club availability remains incomplete and official starting lineups are not published.'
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
  predictionVersion:'V1-revision',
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
    addedMatches,
    latestResultDate:'2026-11-28',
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
    predictionFile:oldRowsPath.replace(root+'/',''),
    predictionBlobSha:expected.oldRowsBlob,
    predictionSha256:crypto.createHash('sha256').update(fs.readFileSync(oldRowsPath)).digest('hex'),
    manifestBlobSha:expected.oldManifestBlob,
    rows:oldRows.length,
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
  teamNewsAudit:{
    path:'reports/round_1676_toto13_team_news_update_20261129T0109JST.json',
    blobSha:expected.teamNewsBlob,
    checkedAt:teamNews.checkedAt,
    relevantConfirmedSuspensions:teamNews.relevantConfirmedSuspensions,
    all26AvailabilityFullyVerified:false,
    officialStartingLineupsPublished:false,
    appliedToV1:false
  },
  marketSnapshot:{
    product:'toto13',
    used:false,
    eligibleForV2:false,
    officialUrl:j2Crosscheck.marketSnapshot.officialVoteRateUrl,
    voteStatusDisplayedAt:j2Crosscheck.marketSnapshot.voteStatusDisplayedAt,
    retrievedAt:j2Crosscheck.marketSnapshot.retrievedAt,
    displayAgeSeconds:j2Crosscheck.marketSnapshot.displayAgeSeconds,
    freshnessGateSeconds:300,
    reason:j2Crosscheck.marketSnapshot.reason || 'stale official vote-status timestamp'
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
  productSeparation:{
    toto13MatchNumbers:Array.from({length:13},(_,i)=>i+1),
    miniTotoAIndependentPredictionGenerated:false,
    miniTotoBIndependentPredictionGenerated:false,
    totoGOAL3IndependentPredictionGenerated:false,
    totoGOAL3ResearchNotUsed:true
  },
  limitations:[
    'history.json is a community mirror snapshot, not an official J.League publication-time feed.',
    'All 544 current history rows share one fetchedAt timestamp; first-known historical availability is not proven.',
    'The alias map is current at 2026-10-22; its historical as-of mapping is not proven for all earlier targets.',
    'The 26-club availability review is incomplete; absence of a notice is not evidence of availability.',
    'Official starting lineups are not yet published; no injury, suspension, availability or lineup adjustment was applied.',
    'The confirmed Arai Yuta suspension for toto13 match 3 is recorded but not included in the baseline model.',
    'No V2 was generated because the official vote-status timestamp exceeded the 300-second freshness gate.'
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
