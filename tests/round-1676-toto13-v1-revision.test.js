'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');
const root = path.resolve(__dirname, '..');
const artifactDir = path.join(root, 'artifacts/round_1676_toto13_v1_revision');
const originalPath = path.join(root, 'predictions/round_1676_ChatGPT_shared_score_v1.jsonl');
const originalManifestPath = path.join(root, 'reports/round_1676_toto13_v1_manifest_20261128T1905JST.json');
const teamNewsPath = path.join(root, 'reports/round_1676_toto13_team_news_update_20261129T0109JST.json');
const j2Path = path.join(root, 'reports/round_1676_official_j2_schedule_crosscheck_20261129T0704JST.json');
const readRows = p => fs.readFileSync(p,'utf8').trim().split('\n').map(JSON.parse);
const sha = b => crypto.createHash('sha256').update(b).digest('hex');

test('round 1676 V1 revision is a separate append-only 13-row toto13 file',()=>{
  const rows=readRows(path.join(artifactDir,'predictions.jsonl'));
  const manifest=JSON.parse(fs.readFileSync(path.join(artifactDir,'manifest.json'),'utf8'));
  const originalBytes=fs.readFileSync(originalPath);
  const originalRows=readRows(originalPath);
  assert.equal(rows.length,13);
  assert.equal(originalRows.length,13);
  assert.equal(manifest.product,'toto13');
  assert.equal(manifest.round,1676);
  assert.equal(manifest.predictionVersion,'V1-revision');
  assert.equal(manifest.predictionFile.rows,13);
  assert.equal(manifest.predictionFile.revisionOfLinks,13);
  assert.equal(manifest.predictionFile.marketBlend,false);
  assert.equal(manifest.originalV1.preserved,true);
  assert.equal(manifest.originalV1.predictionSha256,sha(originalBytes));
  assert.equal(new Set(rows.map(x=>x.predictionId)).size,13);
  assert.equal(new Set(rows.map(x=>x.revisionOf)).size,13);
  assert.deepEqual(rows.map(x=>x.matchNumber),Array.from({length:13},(_,i)=>i+1));
  const oldByMatch=new Map(originalRows.map(x=>[x.matchNumber,x]));
  for(const row of rows){
    assert.equal(row.product,'toto13');
    assert.equal(row.round,1676);
    assert.equal(row.revisionOf,oldByMatch.get(row.matchNumber).predictionId);
    assert.ok(!('marketBlend' in row));
    assert.ok(!('marketWeights' in row));
    assert.equal(row.historyHomeMatches,12);
    assert.equal(row.historyAwayMatches,12);
    assert.ok(Math.abs(row.homeGoalProbabilities.reduce((a,b)=>a+b,0)-1)<1e-7);
    assert.ok(Math.abs(row.awayGoalProbabilities.reduce((a,b)=>a+b,0)-1)<1e-7);
    assert.ok(Math.abs(Object.values(row.outcomeProbabilities).reduce((a,b)=>a+b,0)-1)<1e-7);
    assert.equal(row.predictionConfirmedAt,manifest.generatedAtUtc);
    assert.equal(row.deadlineAt,manifest.deadlineAt);
    assert.ok(Date.parse(row.predictionConfirmedAt)<Date.parse(manifest.deadlineAtUtc));
  }
  assert.equal(manifest.input.historyRows,544);
  assert.equal(manifest.input.priorHistoryRows,540);
  assert.equal(manifest.input.addedMatchCount,4);
  assert.equal(manifest.input.removedMatchCount,0);
});

test('four new history rows and all pinned source identities are explicit',()=>{
  const manifest=JSON.parse(fs.readFileSync(path.join(artifactDir,'manifest.json'),'utf8'));
  assert.equal(manifest.model.commit,'ac1a7dcceb57f927158f9ca52227fad1566cfcdd');
  assert.equal(manifest.model.blobSha,'20cde0fc85016db3ef7abac7d2bb485510ba4e22');
  assert.equal(manifest.input.historyBlobSha,'295ece76cdafd25542b1e85c765a4967b05d1227');
  assert.equal(manifest.input.priorHistoryBlobSha,'bfb8bdc2b2a29c828d3a2041ce6e514a8b40ab6f');
  assert.equal(manifest.input.teamAliasesBlobSha,'5de22584524ff4c07ddac1d27f49afbbbc5f88ab');
  assert.equal(manifest.input.parserBlobSha,'ef557e084cab802df7830d949bd1f52ddee5db7c');
  assert.deepEqual(manifest.input.addedMatches.map(x=>x.home+'|'+x.away).sort(),[
    '大宮|今治','柏|広島','神戸|千葉','鹿島|岡山'
  ]);
  assert.equal(manifest.officialSchedule.fixtureCount,13);
  assert.deepEqual(manifest.officialJLeagueCrosscheck.crossCheckedToto13MatchNumbers,[10,11,12,13]);
});

test('market freshness and incomplete availability remain explicit',()=>{
  const manifest=JSON.parse(fs.readFileSync(path.join(artifactDir,'manifest.json'),'utf8'));
  const teamNews=JSON.parse(fs.readFileSync(teamNewsPath,'utf8'));
  const j2=JSON.parse(fs.readFileSync(j2Path,'utf8'));
  assert.equal(manifest.marketSnapshot.eligibleForV2,false);
  assert.ok(manifest.marketSnapshot.displayAgeSeconds>manifest.marketSnapshot.freshnessGateSeconds);
  assert.equal(teamNews.relevantConfirmedSuspensions[0].player,'新井 悠太');
  assert.equal(teamNews.relevantConfirmedSuspensions[0].round1676MatchNumber,3);
  assert.equal(manifest.teamNewsAudit.all26AvailabilityFullyVerified,false);
  assert.equal(manifest.teamNewsAudit.officialStartingLineupsPublished,false);
  assert.equal(manifest.teamNewsAudit.appliedToV1,false);
  assert.equal(j2.fixtures.length,4);
  assert.equal(manifest.productSeparation.miniTotoAIndependentPredictionGenerated,false);
  assert.equal(manifest.productSeparation.miniTotoBIndependentPredictionGenerated,false);
  assert.equal(manifest.productSeparation.totoGOAL3IndependentPredictionGenerated,false);
});
