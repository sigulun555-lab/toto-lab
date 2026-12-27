const {chromium}=require('playwright');const fs=require('fs');const vm=require('vm');
(async()=>{const f=process.cwd()+'/engine.html';const s=fs.readFileSync(f,'utf8');let n=0;for(const m of s.matchAll(/<script(?![^>]*src)[^>]*>([\s\S]*?)<\/script>/g)){new vm.Script(m[1]);n++}
const b=await chromium.launch();const p=await b.newPage({viewport:{width:390,height:844}});const errs=[];p.on('pageerror',e=>errs.push(e.message));
await p.goto('file://'+f);await p.waitForTimeout(1500);await p.click('#mainTabBtnGoal3');
console.log(n,'scripts ok errs',errs,await p.evaluate(()=>[document.getElementById('g3Title').innerText,document.getElementById('g3RoundBtns').innerText,document.getElementById('g3Matches').innerText.match(/買い目[^\n]*/g),document.getElementById('g3Note').innerText.slice(-90),document.documentElement.scrollWidth]));await b.close()})();
