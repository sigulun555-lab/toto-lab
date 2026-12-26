'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const {expectedTeamsFromSchedule,validateSnapshot,utcFilenameTag,writeSnapshotExclusive} = require('../scripts/injury_status_snapshot');

const checkedAt = '2026-12-03T02:00:00.000Z';
function schedule() {
  return {round:1676,matches:Array.from({length:13},(_,i)=>({matchNumber:i+1,homeTeam:'Home '+(i+1),awayTeam:'Away '+(i+1)}))};
}
function snapshot() {
  const s = schedule();
  return {
    schemaVersion:1, product:'toto13', round:1676,
    retrievedAt:'2026-12-03T02:01:00.000Z', deadlineAt:'2026-12-05T03:50:00.000Z',
    teamChecks:expectedTeamsFromSchedule(s).map(x=>({...x,checkResult:'no_notice',availability:'unknown',sourceType:'official_club',sourceUrl:'https://club.example/news',sourceAt:null,checkedAt,details:'no notice is not proof of availability'})),
    findings:[],
    officialStartingLineups:{status:'not_published',checkedAt},
    predictedStartingLineups:{status:'not_checked',checkedAt},
    recentMemberChanges:{status:'partial',checkedAt,details:'some clubs remain unchecked'},
    limitations:['fixture only; not real team data']
  };
}
test('official schedule mapping requires 13 matches and 26 unique teams',()=>{
  assert.equal(expectedTeamsFromSchedule(schedule()).length,26);
  const bad=schedule(); bad.matches[12].awayTeam=bad.matches[0].homeTeam;
  assert.throws(()=>expectedTeamsFromSchedule(bad),/26 unique teams/);
});
test('valid snapshot covers all 26 teams and keeps no_notice as unknown',()=>{
  assert.equal(validateSnapshot(snapshot(),schedule()),true);
  assert.ok(snapshot().teamChecks.every(x=>x.checkResult==='no_notice'&&x.availability==='unknown'));
});
test('wrong round, missing, duplicate, unknown, or mis-mapped teams fail closed',()=>{
  const wrong=snapshot(); wrong.round=1675;
  assert.throws(()=>validateSnapshot(wrong,schedule()),/does not match official schedule/);
  const missing=snapshot(); missing.teamChecks.pop();
  assert.throws(()=>validateSnapshot(missing,schedule()),/exactly 26/);
  const duplicate=snapshot(); duplicate.teamChecks[25].team=duplicate.teamChecks[0].team;
  assert.throws(()=>validateSnapshot(duplicate,schedule()),/duplicate teamCheck/);
  const unknown=snapshot(); unknown.teamChecks[0].team='not on card';
  assert.throws(()=>validateSnapshot(unknown,schedule()),/unknown team/);
  const mismatch=snapshot(); mismatch.teamChecks[0].matchNumber=2;
  assert.throws(()=>validateSnapshot(mismatch,schedule()),/wrong matchNumber/);
});
test('no_notice and fetch_failed cannot be converted to confirmed availability',()=>{
  const a=snapshot(); a.teamChecks[0].availability='confirmed_available';
  assert.throws(()=>validateSnapshot(a,schedule()),/must remain unknown/);
  const b=snapshot(); b.teamChecks[0].checkResult='fetch_failed'; b.teamChecks[0].availability='confirmed_out';
  assert.throws(()=>validateSnapshot(b,schedule()),/must remain unknown/);
  const c=snapshot(); c.teamChecks[0].checkResult='notice_found'; c.teamChecks[0].availability='confirmed_out'; c.teamChecks[0].sourceAt='2026-12-03T02:00:30.000Z';
  assert.equal(validateSnapshot(c,schedule()),true);
});
test('HTTPS provenance and timestamps are required; chronology cannot be backdated',()=>{
  const badUrl=snapshot(); badUrl.teamChecks[0].sourceUrl='http://club.example/news';
  assert.throws(()=>validateSnapshot(badUrl,schedule()),/HTTPS/);
  const badTime=snapshot(); badTime.teamChecks[0].checkedAt='2026-12-03T02:02:00.000Z';
  assert.throws(()=>validateSnapshot(badTime,schedule()),/precedes a team check/);
  const badFinding=snapshot(); badFinding.teamChecks[0].checkResult='notice_found'; badFinding.teamChecks[0].availability='confirmed_out'; badFinding.teamChecks[0].sourceAt='2026-12-03T02:00:30.000Z';
  badFinding.findings.push({matchNumber:1,team:'Home 1',player:'Player 1',type:'injury',status:'confirmed_out',sourceType:'official_club',sourceUrl:'https://club.example/news',sourceAt:'2026-12-03T02:02:00.000Z',recordedAt:'2026-12-03T02:03:00.000Z',details:'fixture'});
  assert.throws(()=>validateSnapshot(badFinding,schedule()),/later than retrievedAt/);
});
test('confirmed availability requires source time and published lineups require source URL',()=>{
  const team=snapshot();
  team.teamChecks[0].checkResult='notice_found';
  team.teamChecks[0].availability='confirmed_out';
  team.teamChecks[0].sourceAt=null;
  assert.throws(()=>validateSnapshot(team,schedule()),/confirmed availability requires sourceAt/);

  const finding=snapshot();
  finding.teamChecks[0].checkResult='notice_found';
  finding.teamChecks[0].availability='confirmed_out';
  finding.teamChecks[0].sourceAt='2026-12-03T02:00:30.000Z';
  finding.findings.push({matchNumber:1,team:'Home 1',player:'Player 1',type:'injury',status:'confirmed_out',sourceType:'official_club',sourceUrl:'https://club.example/news',sourceAt:null,recordedAt:'2026-12-03T02:00:30.000Z',details:'confirmed injury'});
  assert.throws(()=>validateSnapshot(finding,schedule()),/confirmed finding requires sourceAt/);

  const lineup=snapshot();
  lineup.officialStartingLineups={status:'published',checkedAt};
  assert.throws(()=>validateSnapshot(lineup,schedule()),/published status requires sourceUrl/);
});
test('prediction and xG fields are prohibited in factual records',()=>{
  const a=snapshot(); a.xgDelta=-0.08;
  assert.throws(()=>validateSnapshot(a,schedule()),/unexpected snapshot field/);
  const b=snapshot(); b.teamChecks[0].prediction=0.6;
  assert.throws(()=>validateSnapshot(b,schedule()),/unexpected teamCheck field/);
});
test('UTC path and exclusive creation preserve the original snapshot',()=>{
  assert.equal(utcFilenameTag('2026-12-03T11:00:00+09:00'),'20261203T020000Z');
  const root=fs.mkdtempSync(path.join(os.tmpdir(),'injury-status-'));
  const s=snapshot(); const rel=writeSnapshotExclusive(s,schedule(),root);
  assert.equal(rel,'data/injury_status/round_1676/20261203T020100Z.json');
  const absolute=path.join(root,rel); const before=fs.readFileSync(absolute,'utf8');
  assert.deepEqual(JSON.parse(before),s);
  assert.ok(before.endsWith('\n'));
  assert.throws(()=>writeSnapshotExclusive(s,schedule(),root),{code:'EEXIST'});
  assert.equal(fs.readFileSync(absolute,'utf8'),before);
});


function round1676OfficialSchedule() {
  return {round:1676,matches:[
    {matchNumber:1,homeTeam:'ジェフユナイテッド千葉',awayTeam:'鹿島アントラーズ'},
    {matchNumber:2,homeTeam:'浦和レッズ',awayTeam:'名古屋グランパス'},
    {matchNumber:3,homeTeam:'東京ヴェルディ',awayTeam:'京都サンガF.C.'},
    {matchNumber:4,homeTeam:'セレッソ大阪',awayTeam:'水戸ホーリーホック'},
    {matchNumber:5,homeTeam:'Ｖ・ファーレン長崎',awayTeam:'清水エスパルス'},
    {matchNumber:6,homeTeam:'サンフレッチェ広島',awayTeam:'ヴィッセル神戸'},
    {matchNumber:7,homeTeam:'ガンバ大阪',awayTeam:'横浜Ｆ・マリノス'},
    {matchNumber:8,homeTeam:'柏レイソル',awayTeam:'アビスパ福岡'},
    {matchNumber:9,homeTeam:'ＦＣ町田ゼルビア',awayTeam:'ファジアーノ岡山'},
    {matchNumber:10,homeTeam:'北海道コンサドーレ札幌',awayTeam:'アルビレックス新潟'},
    {matchNumber:11,homeTeam:'藤枝ＭＹＦＣ',awayTeam:'ブラウブリッツ秋田'},
    {matchNumber:12,homeTeam:'徳島ヴォルティス',awayTeam:'ジュビロ磐田'},
    {matchNumber:13,homeTeam:'ベガルタ仙台',awayTeam:'湘南ベルマーレ'}
  ]};
}
test('saved round 1676 factual snapshot validates against the official 13-match card',()=>{
  const snapshotPath=path.join(__dirname,'../data/injury_status/round_1676/20261202T210903Z.json');
  const actual=JSON.parse(fs.readFileSync(snapshotPath,'utf8'));
  assert.equal(validateSnapshot(actual,round1676OfficialSchedule()),true);
  assert.equal(actual.teamChecks.length,26);
  assert.equal(actual.findings.length,17);
  assert.equal(actual.findings.filter(x=>x.status==='confirmed_out').length,2);
  assert.equal(actual.teamChecks.filter(x=>x.checkResult==='fetch_failed').length,2);
  assert.ok(actual.teamChecks.filter(x=>x.checkResult==='no_notice'||x.checkResult==='fetch_failed').every(x=>x.availability==='unknown'));
});
