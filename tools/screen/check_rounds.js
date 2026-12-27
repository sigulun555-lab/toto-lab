const {chromium}=require('playwright'),http=require('http'),fs=require('fs');
(async()=>{const srv=http.createServer((q,r)=>{const f='.'+q.url.split('?')[0];if(q.url.includes('nojson')||!fs.existsSync(f)){r.writeHead(404);return r.end()}r.writeHead(200,{'content-type':f.endsWith('json')?'application/json':'text/html; charset=utf-8'});r.end(fs.readFileSync(f))}).listen(8123);
const b=await chromium.launch();const errs=[];
const p=await b.newPage({viewport:{width:390,height:844}});p.on('pageerror',e=>errs.push(e.message));
await p.goto('http://localhost:8123/engine.html');await p.waitForTimeout(1500);
const t=id=>p.evaluate(i=>document.getElementById(i).innerText,id);
console.log(await t('t13Title'),await t('t13RoundBtns'));
for(const no of Object.keys(JSON.parse(fs.readFileSync("rounds.json")).rounds)){await p.click('#mainTabBtn13cmp');await p.click(`[data-t13round="${no}"]`);const s=await t('t13Matches');
 console.log(no,await t('t13Title'),'|',await t('t13Deadline'),'|',await t('t13CostNote'),'| 割れ',(s.match(/ダブル＝/g)||[]).length,'NaN',/NaN|undefined|null/.test(s+await t('t13Note')),'w',await p.evaluate(()=>document.documentElement.scrollWidth));
 await p.click('#mainTabBtnGoal3');await p.click(`[data-g3round="${no}"]`);const g=await t('g3Matches');console.log('  G3',await t('g3Targets'),(g.match(/買い目：\S+/g)||[]).join(' '),/NaN|undefined/.test(g),await p.evaluate(()=>document.documentElement.scrollWidth));}
await p.route('**/rounds.json',r=>r.abort());await p.reload();await p.waitForTimeout(1200);console.log('失敗時',await p.evaluate(()=>document.querySelector('#tab-panel-13cmp [data-rounds-status]').innerText),await t('t13Title'));
console.log('errs',errs);await b.close();srv.close()})()
