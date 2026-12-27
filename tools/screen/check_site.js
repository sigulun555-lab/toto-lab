// 画面（docs/index.html）が壊れていないかの確認。誤りがあれば終了コード1。
// 使い方（リポジトリの一番上で）: NODE_PATH=$(npm root -g) node tools/screen/check_site.js [画像の保存先]
const { chromium } = require('playwright'), fs = require('fs'), path = require('path');
const root = path.join(__dirname, '../..'), html = fs.readFileSync(path.join(root, 'docs/index.html'));
const json = fs.readFileSync(path.join(root, 'data/auto/screen/rounds.json')), rounds = JSON.parse(json).rounds;
const URL = 'https://sigulun555-lab.github.io/toto-lab/';
const RAW = 'https://raw.githubusercontent.com/sigulun555-lab/toto-lab/claude/overseas-teams-schedule/data/auto/screen/rounds.json';
const bad = [], ok = (c, m) => { if (!c) bad.push(m); };
(async () => {
    const b = await chromium.launch();
    const open = async (width, data) => {
        const p = await b.newPage({ viewport: { width, height: 844 } });
        p.on('pageerror', e => bad.push(`幅${width}: ${e.message}`));
        // 外には出ず、手元のファイルだけで確かめる
        await p.route('**/*', r => {
            const u = r.request().url();
            if (u === URL) return r.fulfill({ contentType: 'text/html; charset=utf-8', body: html });
            if (u === RAW && data) return r.fulfill({ contentType: 'application/json', headers: { 'access-control-allow-origin': '*' }, body: json });
            return r.abort();
        });
        await p.goto(URL); await p.waitForTimeout(800);
        return p;
    };
    const text = (p, id) => p.evaluate(i => document.getElementById(i).innerText, id);
    await Promise.all([390, 1280].map(async width => {
        const p = await open(width, true), w = () => p.evaluate(() => document.documentElement.scrollWidth);
        ok(await p.evaluate(() => [...document.querySelectorAll('[data-rounds-status]')].every(e => e.hidden)), `幅${width}: rounds.json を読めていない`);
        ok(await p.evaluate(() => [...document.querySelectorAll('[hidden]')].every(e => getComputedStyle(e).display === 'none')), `幅${width}: 隠すはずの部品が出ている`);
        for (const [no, r] of Object.entries(rounds)) {
            const at = `第${no}回 幅${width}`;
            await p.click('#mainTabBtn13cmp'); await p.click(`[data-t13round="${no}"]`);
            const s = await text(p, 't13Matches');
            ok((await text(p, 't13Title')).includes(no), `${at}: 勝敗の題名が違う`);
            for (const m of r.matches) ok(s.includes(m.home) && s.includes(m.away), `${at}: 勝敗 第${m.no}試合が出ていない`);
            ok(!/NaN|undefined|null/.test(s + await text(p, 't13Note')), `${at}: 勝敗におかしな値`); ok(await w() <= width, `${at}: 勝敗が横にはみ出す`);
            await p.click('#mainTabBtnGoal3'); await p.click(`[data-g3round="${no}"]`);
            const g = await text(p, 'g3Matches');
            for (const m of r.goal3) ok(g.includes(m.home) && g.includes(m.away), `${at}: GOAL3 第${m.no}試合が出ていない`);
            ok(!/NaN|undefined|null/.test(g), `${at}: GOAL3におかしな値`); ok(await w() <= width, `${at}: GOAL3が横にはみ出す`);
        }
        if (process.argv[2]) { await p.click('#mainTabBtn13cmp'); await p.evaluate(() => scrollTo(0, 0)); await p.screenshot({ path: path.join(process.argv[2], `site_${width}.png`) }); }
    }));
    const p = await open(390, false);
    ok(await p.evaluate(() => [...document.querySelectorAll('[data-rounds-status]')].some(e => !e.hidden && e.innerText)), 'データを読めないときの注意が出ない');
    await b.close();
    ok(Object.keys(rounds).length > 0, 'rounds.json に回が無い');
    console.log(bad.length ? '誤り:\n' + bad.join('\n') : `問題なし（${Object.keys(rounds).length}回）`);
    process.exit(bad.length ? 1 : 0);
})();
