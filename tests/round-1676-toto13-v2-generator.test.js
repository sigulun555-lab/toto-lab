'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const { CONFIG, latestV1Rows, validateMarketSnapshot, marketShareFromDisplayedPercentages, buildRows, writeRowsExclusive } = require('../scripts/round_1676_toto13_v2_generator');
const { blendOutcomeProbabilities, WEIGHTS } = require('../scripts/round_1676_toto13_v2_blend');

function makeV1Rows() {
  const rows=[];
  for (let n=1;n<=13;n++) {
    const base={schemaVersion:1,product:'toto13',round:1676,matchNumber:n,modelName:'ChatGPT',modelVersion:'GPT-shared-poisson-score-v1-2026-11-28',predictionConfirmedAt:'2026-11-28T10:20:00.000Z',deadlineAt:'2026-12-05T12:50:00+09:00',homeTeam:'H'+n,awayTeam:'A'+n,homeGoalProbabilities:[0.2,0.3,0.25,0.25],awayGoalProbabilities:[0.4,0.3,0.2,0.1],outcomeProbabilities:{'1':0.4,'0':0.3,'2':0.3},predictionId:'v1-'+n};
    rows.push(base);
    rows.push({...base,predictionId:'v1r1-'+n,predictionConfirmedAt:'2026-11-29T10:20:00.000Z',revisionOf:base.predictionId});
    rows.push({...base,predictionId:'v1r2-'+n,predictionConfirmedAt:'2026-11-30T00:38:19.456Z',revisionOf:'v1r1-'+n});
  }
  return rows;
}
function makeMarket() {
  const votes={home:1304,draw:1344,away:7352};
  const voteSharePct={home:13.04,draw:13.44,away:73.52};
  return {
    schemaVersion:1,product:'toto13',round:1676,reportType:'official_market_observation',
    source:'スポーツくじ公式・第1676回 toto 投票状況',
    sourceUrl:'https://store.toto-dream.com/dcs/subos/screen/pi09/spin003/PGSPIN00301InitVoteRate.form?commodityId=01&holdCntId=1676',
    pageDisplayAt:'2026-12-01T15:56:00+09:00',retrievedAt:'2026-12-01T15:57:22+09:00',displayAgeSeconds:82,
    freshnessGateSeconds:300,stale:false,eligibleForV2:true,
    summary:{matchCount:13,votesPerMatch:10000,totalVoteCounts:130000,percentageRowsReconcileTo100:true,voteCountsPerMatchConsistent:true},
    outcomeOrder:['1','X','2'],
    matches:Array.from({length:13},(_,i)=>({matchNumber:i+1,home:'H'+(i+1),away:'A'+(i+1),votes:{...votes},voteSharePct:{...voteSharePct}}))
  };
}
const v1=makeV1Rows();
const market=makeMarket();
const generationMs=Date.parse(market.retrievedAt)+1000;

test('latest V1 selection enforces all 13 matches, unique IDs and continuous revisionOf chains',()=>{
  const latest=latestV1Rows(v1);
  assert.equal(latest.length,13);
  assert.ok(latest.every(r=>r.predictionId.startsWith('v1r2-')));
  assert.throws(()=>latestV1Rows(v1.concat(v1[0])),/duplicate or missing V1 predictionId/);
  const broken=v1.map(r=>({...r}));
  broken.find(r=>r.predictionId==='v1r2-1').revisionOf='wrong';
  assert.throws(()=>latestV1Rows(broken),/broken V1 revision chain/);
});
test('official market freshness is checked at generation time, not only at capture time',()=>{
  validateMarketSnapshot(market,CONFIG,generationMs);
  assert.throws(()=>validateMarketSnapshot(market,CONFIG,generationMs+300000),/stale at generation time/);
  assert.throws(()=>validateMarketSnapshot(market,CONFIG,Date.parse('2026-12-01T18:27:42+09:00')),/stale at generation time/);
});
test('latest saved official observation is the default input and is rejected when older than the 300-second V2 gate',()=>{
  const marketPath='reports/round_1676_toto13_official_market_snapshot_20261202T151317JST_observation.json';
  assert.equal(CONFIG.defaultMarketPath,marketPath);
  const latest=JSON.parse(fs.readFileSync(path.join(__dirname,'..',marketPath),'utf8'));
  assert.equal(latest.product,'toto13');
  assert.equal(latest.round,1676);
  assert.equal(latest.stale,true);
  assert.equal(latest.eligibleForV2,false);
  assert.throws(()=>validateMarketSnapshot(latest,CONFIG,Date.parse(latest.retrievedAt) + 1000),/stale at generation time/);
});
test('official desktop and mobile toto13 vote pages are accepted, while untrusted URLs are rejected',()=>{
  const mobile=structuredClone(market);
  mobile.sourceUrl='https://sp.toto-dream.com/dcs/subos/screen/si01/ssin025/PGSSIN02501ForwardVotetotoSP.form?commodityId=01&fromId=SSIN026&gameAssortment=1&holdCntId=1676';
  assert.doesNotThrow(()=>validateMarketSnapshot(mobile,CONFIG,generationMs));
  const wrong=structuredClone(market); wrong.sourceUrl='https://example.invalid/toto-vote';
  assert.throws(()=>validateMarketSnapshot(wrong,CONFIG,generationMs),/exact official toto vote page/);
});
test('official market rows require 13 matches, vote-count and displayed-percentage reconciliation',()=>{
  const bad=structuredClone(market); bad.matches[0].votes.away-=1;
  assert.throws(()=>validateMarketSnapshot(bad,CONFIG,generationMs),/vote counts do not reconcile/);
  const badPct=structuredClone(market); badPct.matches[0].voteSharePct.draw=13.46;
  assert.throws(()=>validateMarketSnapshot(badPct,CONFIG,generationMs),/do not sum to 100/);
  const badOrder=structuredClone(market); badOrder.outcomeOrder=['X','1','2'];
  assert.throws(()=>validateMarketSnapshot(badOrder,CONFIG,generationMs),/outcome order must be 1\/X\/2/);
  const wrongProduct=structuredClone(market); wrongProduct.product='totoGOAL3';
  assert.throws(()=>validateMarketSnapshot(wrongProduct,CONFIG,generationMs),/official toto13 round 1676/);
});
test('market vote-share mapping preserves official displayed 1/X/2 order, not recomputed vote-count shares',()=>{
  const displayed={...market.matches[0],voteSharePct:{home:13.03,draw:13.45,away:73.52}};
  const share=marketShareFromDisplayedPercentages(displayed);
  assert.ok(Math.abs(share['1']-0.1303)<1e-12);
  assert.ok(Math.abs(share['0']-0.1345)<1e-12);
  assert.ok(Math.abs(share['2']-0.7352)<1e-12);
});
test('frozen 30/70 probability-level formula matches the historical saved example',()=>{
  const result=blendOutcomeProbabilities({'1':0.16069252,'0':0.75792761,'2':0.08137986},{'1':0.1789,'0':0.6447,'2':0.1764});
  assert.deepEqual(result,{'1':0.17343776,'0':0.67866828,'2':0.14789396});
  assert.deepEqual(WEIGHTS,{poissonModel:0.3,totoVoteShare:0.7});
});
test('round 1676 V2 creates 13 append-only revisions against latest V1 rows',()=>{
  const rows=buildRows(v1,market,CONFIG,generationMs,'reports/test-official-market.json');
  assert.equal(rows.length,13);
  assert.equal(new Set(rows.map(r=>r.predictionId)).size,13);
  const latest=latestV1Rows(v1);
  for(const row of rows){
    const base=latest[row.matchNumber-1];
    assert.equal(row.revisionOf,base.predictionId);
    assert.deepEqual(row.baseModelOutcomeProbabilities,base.outcomeProbabilities);
    assert.deepEqual(row.homeGoalProbabilities,base.homeGoalProbabilities);
    assert.deepEqual(row.awayGoalProbabilities,base.awayGoalProbabilities);
    assert.equal(row.marketSnapshotPath,'reports/test-official-market.json');
    assert.equal(row.predictionConfirmedAt,new Date(generationMs).toISOString());
    assert.equal(row.blendWeights.poissonModel,0.3);
    assert.equal(row.blendWeights.totoVoteShare,0.7);
    assert.ok(Math.abs(Object.values(row.outcomeProbabilities).reduce((a,b)=>a+b,0)-1)<=2e-8);
  }
});
test('V2 output creation is exclusive and refuses to overwrite an existing file',()=>{
  const dir=fs.mkdtempSync(path.join(os.tmpdir(),'round1676-v2-'));
  const rows=[{predictionId:'only-row'}];
  const written=writeRowsExclusive('v2.jsonl',rows,dir);
  assert.equal(fs.readFileSync(written,'utf8'),'{\"predictionId\":\"only-row\"}\n');
  assert.throws(()=>writeRowsExclusive('v2.jsonl',rows,dir),{code:'EEXIST'});
  assert.equal(fs.readFileSync(written,'utf8'),'{\"predictionId\":\"only-row\"}\n');
});
