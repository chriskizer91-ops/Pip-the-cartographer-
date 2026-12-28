/* Walks through everything the screen does, in every level, by stepping frames (tools/shots/kit.js):
   talks to every person, reads every sign, opens every chest from its button, plants every pin, digs every X, buys from
   Bramble, reloads the page and checks that it all lasted, and loads a save from before coins were kept.
     node tools/tests/hud/flows.js <built game folder>            prints one line per check; exits 1 if any failed */
const K = require('../../shots/kit.js'), dist = process.argv[2];
let bad = 0; const ok = (c, m) => { if (!c) bad++; console.log((c ? 'ok    ' : 'FAIL  ') + m); };
const IN = `(() => { const G = LEVEL_TEST.game; window.T_ = {
  at(x, z, y) { const W = G.world, p = W.pip.position; if (y !== undefined) W.py = y; p.set(x, 0, z); W.py = y !== undefined ? y : W.surfAt(x, z); p.y = W.py; W.air = false; W.vy = 0; W.vel.set(0, 0, 0); W.pop = null; W.camPos.copy(p); W.hearts = W.maxHearts; W.ouch = 9; },
  by(x, z, y, r) { const W = G.world; for (let k = 0; k < 24; k++) for (const d of [r, r * .75, r * 1.2]) { const a = k * .2618 + 1.2, X = x + Math.sin(a) * d, Z = z + Math.cos(a) * d; if (X < 1 || Z < 1 || X > W.size[0] - 1 || Z > W.size[1] - 1) continue; W.py = y; const s = W.surfAt(X, Z); if (Math.abs(s - y) < .8 && !W.wetAt(X, Z) && !W.solids.some(q => Math.hypot(q[0] - X, q[1] - Z) < q[2] + .4)) { T_.at(X, Z, s); W.pip.rotation.y = Math.atan2(x - X, z - Z); return true; } } return false; },
  tap() { document.getElementById('pipTalk').dispatchEvent(new PointerEvent('pointerdown', { bubbles: true, cancelable: true })); } }; for (const f of G.world.foes) f.m.visible = false; for (const k of G.world.cracks) { k.m.visible = false; for (const [x, z] of k.cells) G.world.walls[z][x] = '.'; } })()`;
const st = g => g.eval('JSON.parse(JSON.stringify(LEVEL_TEST.HUD.state))');
async function talkThrough(g) { const seen = []; for (let i = 0; i < 40; i++) { const s = (await st(g)).talk; if (!s) break; if (seen[s.k] === undefined) seen[s.k] = s.text; await g.run(14); await g.eval('T_.tap()'); } await g.run(45); return seen; }
(async () => {
  const s = await K.serve(dist), P = { size: 'phone' };
  const levels = [['conch-cove', ''], ['index', ''], ['index', 'item.spyglass,met.vellum,met.bramble,item.conch_horn'], ['conch-cove-1', 'item.spyglass,met.bramble'], ['mirrormere', 'item.spyglass'], ['amberfall', 'item.spyglass,item.conch_horn,amber.rootbackAwake,amber.hogsChased']];
  const one = async ([page, flags]) => {
    const g = await K.open(s, `${page}.html?flags=${flags}#play`, P), N = page + (flags ? '*' : ''); await g.eval(IN); await g.run(4);
    // people
    const ids = await g.eval('LEVEL_TEST.game.world.npcs.map((n, i) => i)');
    for (const i of ids) {
      const info = await g.eval(`(() => { const W = LEVEL_TEST.game.world, n = W.npcs[${i}], p = n.m.position; const y = p.y; return JSON.stringify({ id: n.id, name: n.name, gives: n.gives, lines: n.when ? LEVEL_TEST.J.linesFor(n).lines : n.lines, near: n.ferry ? [.6, 1.3, 2, 2.7, 3.4, 4].some(y => T_.by(p.x, p.z, y, 2.6)) : T_.by(p.x, p.z, y, 1.9) }); })()`).then(JSON.parse);
      await g.run(14); const a = await st(g); if (!a.prompt || a.prompt !== 'Talk') { ok(false, `${N}: ${info.name} offers Talk (${a.prompt}, placed ${info.near})`); continue; }
      await g.eval('LEVEL_TEST.HUD.act()'); await g.run(2); const said = await talkThrough(g); await g.run(4);
      ok(JSON.stringify(said) === JSON.stringify(info.lines), `${N}: ${info.name} says ${said.length} of ${info.lines.length} lines`);
      ok(await g.eval(`LEVEL_TEST.J.has('met.${info.id}')`), `${N}: ${info.name} is met`); if (info.gives && !flags) { ok(await g.eval(`LEVEL_TEST.J.has('item.${info.gives}')`), `${N}: ${info.name} gives the ${info.gives}`); await g.run(6); ok((await st(g)).found, `${N}: its card shows`); await g.run(300); }
      if (info.id === 'bramble') { await g.run(50); ok((await st(g)).prompt === 'Shop', `${N}: Bramble's shop is offered after the talk`); }
    }
    // signs
    const signs = JSON.parse(await g.eval('JSON.stringify(LEVEL_TEST.game.world.signs.map(q => [q.x, q.z, q.text]))')); let read = 0;
    for (const [x, z, text] of signs) { if (await g.eval(`!!LEVEL_TEST.game.world.trapAt(${x}, ${z})`)) { read++; continue; }   // (over the raised drawbridge: nobody can stand there yet)
      await g.eval(`(() => { const W = LEVEL_TEST.game.world; W.py = 999; for (const y of [0, 10, 20, 30, 40, 50, 60]) { W.py = y; const s = W.surfAt(${x}, ${z} + 1.3); if (Math.abs(s - y) <= 10 && T_.by(${x}, ${z}, s, 1.2)) break; } })()`); await g.run(14); const a = await st(g);
      if (a.prompt === 'Read') { await g.eval('LEVEL_TEST.HUD.act()'); await g.run(2); const t = await talkThrough(g); if (t[0] === text) read++; else console.log('   sign said', t, 'not', text); } else console.log('   no Read at', x, z, a.prompt); }
    ok(read === signs.length, `${N}: ${read} of ${signs.length} signs read`);
    // chests, from their own button
    if (flags) { const n = await g.eval('LEVEL_TEST.game.world.chests.length'); let got = 0; const c0 = await g.eval('LEVEL_TEST.game.world.coins'); let want = 0;
      for (let i = 0; i < n; i++) { want += await g.eval(`(() => { const W = LEVEL_TEST.game.world, c = W.chests[${i}], p = c.m.position; c.m.visible = true; T_.by(p.x, p.z, p.y, 1.25); return ({ coins: 5, coins10: 10 })[c.holds] || 0; })()`); await g.run(14); const a = await st(g); if (a.prompt === 'Open') { await g.eval('LEVEL_TEST.HUD.act()'); await g.run(2); } if (await g.eval(`LEVEL_TEST.game.world.chests[${i}].opened`)) got++; else console.log('   chest', i, a.prompt); }
      const c1 = await g.eval('LEVEL_TEST.game.world.coins'); ok(got === n && c1 - c0 >= want, `${N}: ${got} of ${n} chests opened, ${c1 - c0} coins`); }
    // pins, the X
    if (flags) { const pins = JSON.parse(await g.eval('JSON.stringify(LEVEL_TEST.FINDS.pins)')); let set = 0;
      for (const p of pins) { await g.eval(`LEVEL_TEST.game.world.zones.forEach(z => z.in = false); T_.at(${p.x + .4}, ${p.z + .4}, ${p.y})`); await g.run(3); const a = await st(g); if (a.pin !== null) set++; await g.run(290); if ((await st(g)).pin !== null) console.log('   the moment did not end'); }
      ok(set === pins.length && pins.length === 3, `${N}: ${set} of 3 pins planted`); if (pins.length) { ok(await g.eval(`LEVEL_TEST.J.get('pins.${pins[0].level}')`) === 3, `${N}: the journey counts three`);
        const d = JSON.parse(await g.eval('JSON.stringify(LEVEL_TEST.FINDS.digs.map(d => [d.x, d.z, d.y])[0])')); await g.eval(`T_.at(${d[0]}, ${d[1] + .9}, ${d[2]})`); await g.run(20); const a = await st(g); if (a.prompt === 'Dig') await g.eval('LEVEL_TEST.HUD.act()'); await g.run(3); ok(a.prompt === 'Dig' && await g.eval(`LEVEL_TEST.J.has('fragment.${pins[0].level}')`), `${N}: the X is dug (${a.prompt})`); } }
    ok(!g.errs.length, `${N}: no errors ${g.errs.join(' | ').slice(0, 300)}`); await g.close();
  };
  const q = levels.slice(); await Promise.all([1, 2, 3].map(async () => { while (q.length) await one(q.shift()); }));

  // the shop, and what lasts: a real save (no flags in the address), left and come back to
  { const ctx = await s.browser.newContext({ viewport: { width: 412, height: 915 }, hasTouch: true, isMobile: true }), errs = [];
    const page = async (url, init) => { const pg = await ctx.newPage(); pg.on('pageerror', e => errs.push(String(e))); await pg.addInitScript(`(() => { let t = 0; const q = []; window.requestAnimationFrame = cb => { q.push(cb); if (!window.__manual) setTimeout(() => { if (!window.__manual) window.__frame(); }, 0); return q.length; }; window.__frame = () => { t += 1000 / 60; for (const cb of q.splice(0)) cb(t); }; })()`); if (init) await pg.addInitScript(init); await pg.goto(`http://127.0.0.1:${s.port}/${url}`); await pg.waitForFunction('window.LEVEL_TEST && LEVEL_TEST.game.world', null, { polling: 100, timeout: 90000 }); await pg.evaluate('window.__manual = true; LEVEL_TEST.game.world.intro = 1'); await pg.evaluate(IN); return pg; };
    const run = (pg, n) => pg.evaluate(`(() => { window.__noRender = true; for (let i = 0; i < ${n}; i++) __frame(); window.__noRender = false; })()`);
    const old = `if (!localStorage.getItem('pip.journey.v1')) localStorage.setItem('pip.journey.v1', JSON.stringify({ 'met.vellum': true, 'item.spyglass': true, 'pins.rise': 1, 'pin.rise.1': true, 'chest.rise.1': true, 'chest.cove.0': true }));`;
    let pg = await page('index.html#play', old);
    ok(await pg.evaluate('LEVEL_TEST.game.world.coins') === 10, 'an old save loads, and the two chests it had opened pay their 10 coins');
    ok(await pg.evaluate('LEVEL_TEST.game.world.chests[1].opened && !LEVEL_TEST.game.world.chests[0].opened'), 'its opened chest is still open');
    // pick up ten coins by walking over them
    await run(pg, 5); for (let i = 0; i < 10; i++) { await pg.evaluate(`(() => { const it = LEVEL_TEST.game.world.items[${i * 3}]; T_.at(it.m.position.x, it.m.position.z, it.m.userData.y0); })()`); await run(pg, 3); }
    const c0 = await pg.evaluate('LEVEL_TEST.game.world.coins'), taken = await pg.evaluate('LEVEL_TEST.game.world.items.filter(i => i.got).length'); ok(c0 >= 20 && taken === c0 - 10, `${taken} coins picked up, ${c0} held`);
    // buy everything once
    await pg.evaluate('LEVEL_TEST.game.world.coins = 400; LEVEL_TEST.SHOP.open(LEVEL_TEST.game.world.npcs.find(n => n.id === "bramble"))'); await run(pg, 4);
    const wares = await pg.evaluate('LEVEL_TEST.SHOP.wares(LEVEL_TEST.game.world).map(w => [w.k, w.price, w.gone])'); let spent = 0; await pg.evaluate('LEVEL_TEST.game.world.hearts = 1');
    for (const [k, price] of [wares.find(w => w[0] === 'bun'), ...wares.filter(w => w[0] !== 'bun')]) { await pg.evaluate(`LEVEL_TEST.SHOP.close(); LEVEL_TEST.SHOP.open(LEVEL_TEST.game.world.npcs.find(n => n.id === "bramble"))`); await run(pg, 2); const a = await pg.evaluate('LEVEL_TEST.game.world.coins'); await pg.waitForTimeout(480); await pg.evaluate(`document.querySelector('.ware[data-k="${k}"] .buy').click()`); await run(pg, 2); const b = await pg.evaluate('LEVEL_TEST.game.world.coins'); spent += a - b; ok(a - b === price, `bought ${k} for ${a - b}`); }
    ok(await pg.evaluate('LEVEL_TEST.game.world.maxHearts') === 4 && await pg.evaluate('LEVEL_TEST.game.world.hearts') === 4, 'four hearts, all full'); ok(await pg.evaluate('LEVEL_TEST.game.world.trailMap === true'), 'the Trail Map is on the compass');
    await pg.evaluate('LEVEL_TEST.SHOP.close()'); await run(pg, 5); const left = 400 - spent; await pg.close({ runBeforeUnload: false });
    pg = await page('index.html#play'); ok(await pg.evaluate('LEVEL_TEST.game.world.coins') === left && await pg.evaluate('LEVEL_TEST.game.world.maxHearts') === 4, `after a reload: ${left} coins and 4 hearts still there`);
    ok(await pg.evaluate('LEVEL_TEST.game.world.items.filter(i => i.got).length') === taken, `after a reload: the ${taken} coins taken stay taken`); await pg.close();
    pg = await page('mirrormere.html#play'); ok(await pg.evaluate('LEVEL_TEST.game.world.coins') === left, 'the coins come along to Mirrormere'); await pg.close();
    pg = await page('index.html'); await pg.evaluate(`document.querySelector('#gMenu [data-a=new]').click()`); await run(pg, 2); await pg.evaluate(`document.querySelector('#gAsk [data-a=yes]').click()`); const j = await pg.evaluate(`localStorage.getItem('pip.journey.v1')`); ok(j === '{}', 'a new journey wipes it all: ' + j); await pg.close();
    ok(!errs.length, 'no errors in the save test ' + errs.join(' | ').slice(0, 300)); await ctx.close(); }
  await s.close(); console.log(bad ? bad + ' FAILED' : 'all passed'); process.exit(bad ? 1 : 0);
})();
