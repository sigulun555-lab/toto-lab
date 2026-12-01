'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');
const root = path.resolve(__dirname, '..');
const artifactDir = path.join(root, 'artifacts/round_1676_toto13_v1_revision_20261130');
const originalPath = path.join(root, 'predictions/round_1676_ChatGPT_shared_score_v1.jsonl');
const originalManifestPath = path.join(root, 'reports/round_1676_toto13_v1_manifest_20261128T1905JST.json');
const previousPath = path.join(root, 'predictions/round_1676_ChatGPT_shared_score_v1_revision_20261129071609JST.jsonl');
const previousManifestPath = path.join(root, 'reports/round_1676_toto13_v1_revision_manifest_20261129071609JST.json');
const readRows = p => fs.readFileSync(p,'utf8').trim().split('\n').map(JSON.parse);
const sha = b => crypto.createHash('sha256').update(b).digest('hex');

test('round 1676 V1 revision-2 is append-only and targets the immediately previous revision',()=>{
  const rows=readRows(path.join(artifactDir,'predictions.jsonl'));
  const manifest=JSON.parse(fs.readFileSync(path.join(artifactDir,'manifest.json'),'utf8'));
  const originalBytes=fs.readFileSync(originalPath);
  const previousBytes=fs.readFileSync(previousPath);
  const originalRows=readRows(originalPath);
  const previousRows=readRows(previousPath);
  const originalManifest=JSON.parse(fs.readFileSync(originalManifestPath,'utf8'));
  const previousManifest=JSON.parse(fs.readFileSync(previousManifestPath,'utf8'));
  assert.equal(rows.length,13);
  assert.equal(originalRows.length,13);
  assert.equal(previousRows.length,13);
  assert.equal(manifest.product,'toto13');
  assert.equal(manifest.round,1676);
  assert.equal(manifest.predictionVersion,'V1-revision-2');
  assert.equal(manifest.predictionFile.rows,13);
  assert.equal(manifest.predictionFile.revisionOfLinks,13);
  assert.equal(manifest.predictionFile.marketBlend,false);
  assert.equal(manifest.originalV1.preserved,true);
  assert.equal(manifest.previousRevision.preserved,true);
  assert.equal(manifest.originalV1.predictionSha256,sha(originalBytes));
  assert.equal(manifest.previousRevision.predictionSha256,sha(previousBytes));
  assert.equal(originalManifest.predictionFile.sha256,sha(originalBytes));
  assert.equal(previousManifest.predictionFile.sha256,sha(previousBytes));
  assert.equal(manifest.predictionFile.sha256,sha(fs.readFileSync(path.join(artifactDir,'predictions.jsonl'))));
  assert.equal(new Set(rows.map(x=>x.predictionId)).size,13);
  assert.equal(new Set(rows.map(x=>x.revisionOf)).size,13);
  assert.deepEqual(rows.map(x=>x.matchNumber),Array.from({length:13},(_,i)=>i+1));
  const previousByMatch=new Map(previousRows.map(x=>[x.matchNumber,x]));
  const originalByMatch=new Map(originalRows.map(x=>[x.matchNumber,x]));
  for(const old of previousRows) assert.equal(old.revisionOf,originalByMatch.get(old.matchNumber).predictionId);
  for(const row of rows){
    assert.equal(row.product,'toto13');
    assert.equal(row.round,1676);
    assert.equal(row.revisionOf,previousByMatch.get(row.matchNumber).predictionId);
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
});

test('refreshed history provenance is pinned and append-only',()=>{
  const manifest=JSON.parse(fs.readFileSync(path.join(artifactDir,'manifest.json'),'utf8'));
  assert.equal(manifest.model.commit,'23eda4c7b41d98f0fb524cfbd5eac82beeaf493d');
  assert.equal(manifest.model.blobSha,'20cde0fc85016db3ef7abac7d2bb485510ba4e22');
  assert.equal(manifest.input.historyBlobSha,'2f6e04f1aa3f299755ca9bd033a1f7866c2673a8');
  assert.equal(manifest.input.priorHistoryBlobSha,'295ece76cdafd25542b1e85c765a4967b05d1227');
  assert.equal(manifest.input.historyRows,567);
  assert.equal(manifest.input.priorHistoryRows,544);
  assert.equal(manifest.input.addedMatchCount,23);
  assert.equal(manifest.input.removedMatchCount,0);
  assert.equal(manifest.input.changedMatchCount,0);
  assert.ok(manifest.input.addedMatches.every(x=>x.date==='2026-11-29'));
  assert.equal(manifest.input.teamAliasesBlobSha,'5de22584524ff4c07ddac1d27f49afbbbc5f88ab');
  assert.equal(manifest.input.parserBlobSha,'ef557e084cab802df7830d949bd1f52ddee5db7c');
  assert.equal(manifest.officialSchedule.fixtureCount,13);
  assert.deepEqual(manifest.officialJLeagueCrosscheck.crossCheckedToto13MatchNumbers,[10,11,12,13]);
  assert.equal(manifest.officialScheduleCrossCheck.correction.j1.matches.length,9);
});

test('team-news, V2 freshness and product separation are explicit',()=>{
  const manifest=JSON.parse(fs.readFileSync(path.join(artifactDir,'manifest.json'),'utf8'));
  assert.equal(manifest.teamNewsAudit.clubSearchCount,26);
  assert.equal(manifest.teamNewsAudit.all26ClubQueriesIssued,true);
  assert.equal(manifest.teamNewsAudit.all26AvailabilityFullyVerified,false);
  assert.equal(manifest.teamNewsAudit.officialStartingLineupsPublished,false);
  assert.equal(manifest.teamNewsAudit.predictionHandling.injuryOrSuspensionProbabilityAdjustmentApplied,false);
  assert.equal(manifest.marketSnapshot.eligibleForV2,false);
  assert.ok(manifest.marketSnapshot.ageSecondsAtRetrieval>manifest.marketSnapshot.freshnessGateSeconds);
  assert.equal(manifest.marketSnapshot.officialPageFreshFetchAtGeneration,false);
  assert.equal(manifest.v2DefinitionAudit.generated,false);
  assert.equal(manifest.productSeparation.miniTotoAIndependentPredictionGenerated,false);
  assert.equal(manifest.productSeparation.miniTotoBIndependentPredictionGenerated,false);
  assert.equal(manifest.productSeparation.totoGOAL3IndependentPredictionGenerated,false);
  assert.equal(manifest.productSeparation.totoGOAL3ResearchNotUsed,true);
});

test('latest official suspension recheck is linked without claiming a fresh 26-club sweep',()=>{
  const manifest=JSON.parse(fs.readFileSync(path.join(artifactDir,'manifest.json'),'utf8'));
  const recheck=manifest.teamNewsAudit.latestOfficialSuspensionRecheck;
  assert.equal(recheck.checkedAt,'2026-11-30T09:27:18+09:00');
  assert.equal(recheck.sourceUrl,'https://aboutj.jleague.jp/corporate//news/article/122');
  assert.equal(recheck.confirmedSuspensions[0].suspensionMatches[1].toto13MatchNumber,3);
  assert.equal(manifest.teamNewsAudit.fullClubSweepRecheckedAtRevisionGeneration,false);
});

test('revision workflow interpolates timestamps and revision filenames',()=>{
  const workflow=fs.readFileSync(path.join(root,'.github/workflows/round-1676-toto13-v1-revision-20261130.yml'),'utf8');
  assert.ok(workflow.includes('PREDICTION_GENERATED_AT: ${{ steps.timestamp.outputs.utc }}'));
  assert.ok(workflow.includes('prediction_file="predictions/round_1676_ChatGPT_shared_score_v1_revision_${tag}.jsonl"'));
  assert.ok(workflow.includes('manifest_file="reports/round_1676_toto13_v1_revision_manifest_${tag}.json"'));
  assert.ok(workflow.includes('name: round-1676-toto13-v1-revision-2-${{ github.run_id }}'));
  assert.equal(workflow.includes('\\${{'),false);
  assert.equal(workflow.includes('\\${tag}'),false);
});
