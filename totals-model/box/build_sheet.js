#!/usr/bin/env node
/* The sheet with nobody clicking (2 Dec 2026). The Super Model page works everything out in a browser from the files the runs
   write. This opens the page in a hidden browser, puts back what the page knew (the state file: the page's own backup), loads the
   new files the way Load slate does, and writes tonight's sheet: the same file the Phone button saves, the cards under every pick.
   Then it saves the page's backup again as the new state, so the next build starts from here.

     node box/build_sheet.js --state STATE.json --date 2026-12-02 --out sheet.html FILE.json [FILE.json ...]

   --state   the page's backup file. Read if it exists, written again at the end (the one before it kept as STATE.prev.json).
             Seed it once with a backup saved from the page (Save a backup file).
   --date    the night the sheet is for (default: today, this machine's date).
   --out     where the sheet goes. Written whole to a side file and moved into place, so a phone never opens half a sheet.
   --page    the built page (default: web/callsheet3.html beside this folder).
   --no-save do not write the state back (a dry run).
   FILES     what the runs wrote, in any order: slate, odds, splits, early, props, closing props, grade. They are loaded in that order.

   It prints one line of JSON: the sheet's lines, what each file's load said, how long it took. Exit 0 a sheet was written,
   2 nothing on the board for the date, 1 anything else. Needs Node and Playwright with a Chromium (CHROME=path to use another). */
const fs = require('fs'); const path = require('path');
let chromium; try { ({ chromium } = require('playwright')); } catch (e) { console.error('Playwright is not installed here: npm install playwright, then npx playwright install chromium'); process.exit(1); }

const args = process.argv.slice(2), opt = { files: [], save: true };
for (let i = 0; i < args.length; i++) {
  const a = args[i];
  if (a === '--state') opt.state = args[++i]; else if (a === '--date') opt.date = args[++i]; else if (a === '--out') opt.out = args[++i];
  else if (a === '--page') opt.page = args[++i]; else if (a === '--no-save') opt.save = false; else opt.files.push(a);
}
const today = () => { const d = new Date(); return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0'); };
opt.date = opt.date || today(); opt.page = path.resolve(opt.page || path.join(__dirname, '..', 'web', 'callsheet3.html'));
if (!opt.out || !/^\d{4}-\d{2}-\d{2}$/.test(opt.date)) { console.error('usage: node build_sheet.js --state STATE.json --date YYYY-MM-DD --out sheet.html FILE.json ...'); process.exit(1); }
/* the order Load slate wants them in: the games first, then the prices, then what hangs off the games */
const rank = (f) => { const b = path.basename(f).toLowerCase(); return /grade/.test(b) ? 1 : /slate/.test(b) ? 2 : /^odds|[^a-z]odds/.test(b) ? 3 : /splits/.test(b) ? 4 : /early/.test(b) ? 5 : /props-close/.test(b) ? 7 : /props/.test(b) ? 6 : /marks/.test(b) ? 8 : 9; };
const files = opt.files.map(f => path.resolve(f)).sort((a, b) => rank(a) - rank(b) || a.localeCompare(b));
for (const f of files) if (!fs.existsSync(f)) { console.error('no such file: ' + f); process.exit(1); }
const writeWhole = (file, text) => { const tmp = file + '.part'; fs.writeFileSync(tmp, text); fs.renameSync(tmp, file); };

(async () => {
  const t0 = Date.now(), log = { date: opt.date, loaded: [], errors: [] };
  const browser = await chromium.launch(process.env.CHROME ? { executablePath: process.env.CHROME } : {});
  try {
    const ctx = await browser.newContext({ viewport: { width: 1400, height: 1200 }, acceptDownloads: true });
    const pg = await ctx.newPage();
    pg.on('pageerror', e => log.errors.push(String(e))); pg.on('dialog', d => d.accept());
    const ready = async () => { await pg.waitForFunction(() => window.smStore && window.smStore.ready && typeof window.superModelSheet === 'function', null, { timeout: 60000 }); await pg.evaluate(() => window.smStore.ready); };
    await pg.goto('file://' + opt.page); await ready();
    const said = () => pg.evaluate(() => ['saveMsg', 'propsMsg'].map(id => { const e = document.getElementById(id); return e && !e.hidden ? e.innerText.replace(/\s+/g, ' ').trim() : ''; }).join(' || '));
    /* a file through one of the page's own file boxes; done when the page says something new about it and has gone quiet */
    const feed = async (box, file) => {
      const before = await said(); await pg.setInputFiles(box, file);
      const big = fs.statSync(file).size / 1e6, limit = Date.now() + 30000 + big * 4000; let now = before, still = 0;
      while (Date.now() < limit) { await pg.waitForTimeout(250); const s = await said(); if (s !== before && s === now) { if (++still >= 3) break; } else still = 0; now = s; }
      return now === before ? '(the page said nothing new)' : now;
    };
    if (opt.state && fs.existsSync(opt.state)) {
      log.state = (await feed('#restoreFile', path.resolve(opt.state))).slice(0, 200);
      await pg.waitForTimeout(1500); await pg.reload(); await ready();   // the page as it opens with that state in its store
    } else log.state = 'no state file: starting empty';
    for (const f of files) log.loaded.push({ file: path.basename(f), said: (await feed('#slateFile', f)).slice(0, 240) });
    /* the slate's games go on the card the way they do by hand: Fill form, then Add to card, each game of the night that has a line.
       A game with no line yet is left waiting (the odds run fills it), and a game of another night is not touched */
    log.added = await pg.evaluate(async (date) => {
      const wait = (ms) => new Promise(r => setTimeout(r, ms)), txt = e => (e ? e.innerText : '').replace(/\s+/g, ' ').trim(), out = [], tried = {};
      for (let guard = 0; guard < 80; guard++) {
        const row = [...document.querySelectorAll('#slateList .sg')].find(g => !tried[txt(g.querySelector('b'))] && g.querySelector('[data-slate]'));
        if (!row) break;
        const name = txt(row.querySelector('b')); tried[name] = true;
        row.querySelector('[data-slate]').click(); await wait(250);
        const gd = (document.getElementById('gdate') || {}).value || '', line = (document.getElementById('line') || {}).value || '';
        if (gd !== date) { out.push({ game: name, did: 'another night (' + gd + ')' }); continue; }
        if (!String(line).trim()) { out.push({ game: name, did: 'no line yet' }); continue; }
        document.getElementById('add').click(); await wait(350);
        out.push({ game: name, did: txt(document.getElementById('saveMsg')).slice(0, 90) });
      }
      const c = document.getElementById('clear'); if (c) { c.click(); await wait(150); }
      return out;
    }, opt.date);
    await pg.evaluate((d) => { const b = document.getElementById('boardDate'); b.value = d; b.dispatchEvent(new Event('change', { bubbles: true })); }, opt.date);
    await pg.waitForTimeout(600);
    const sheet = await pg.evaluate((d) => window.superModelSheet(d), opt.date);
    log.lines = sheet.lines; log.props = sheet.props; log.games = sheet.games; log.made = sheet.at;
    if (sheet.lines && sheet.html) { fs.mkdirSync(path.dirname(path.resolve(opt.out)), { recursive: true }); writeWhole(path.resolve(opt.out), sheet.html); log.out = path.resolve(opt.out); log.bytes = sheet.html.length; }
    if (opt.save && opt.state && !log.errors.length) {
      const [dl] = await Promise.all([pg.waitForEvent('download', { timeout: 60000 }), pg.click('#backup')]);
      const tmp = path.resolve(opt.state) + '.part'; await dl.saveAs(tmp);
      const b = JSON.parse(fs.readFileSync(tmp, 'utf8'));   // a state that does not read is not kept
      if (!Array.isArray(b.card)) throw new Error('the page gave back a backup with no card');
      if (fs.existsSync(opt.state)) fs.copyFileSync(opt.state, String(opt.state).replace(/\.json$/i, '') + '.prev.json');
      fs.renameSync(tmp, path.resolve(opt.state)); log.saved = { card: b.card.length, props: (b.props || []).length };
    }
    log.seconds = Math.round((Date.now() - t0) / 100) / 10;
    console.log(JSON.stringify(log));
    await browser.close();
    process.exit(log.errors.length ? 1 : sheet.lines ? 0 : 2);
  } catch (e) {
    log.errors.push(String(e && e.message || e)); log.seconds = Math.round((Date.now() - t0) / 100) / 10; console.log(JSON.stringify(log));
    try { await browser.close(); } catch (e2) {}
    process.exit(1);
  }
})();
