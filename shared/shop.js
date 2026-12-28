/* ======================= shared/shop.js =======================
   Bramble the badger's pack: what coins are for. SHOP.open(npc) lays his wares out on a sheet of parchment, each one a
   small 3D model turning on the spot, with what it does and what it costs. shared/play.js offers it on the context
   button once Bramble has said his lines.

     Heart Honey   one more heart for good (3 up to 8): 40, 80, 140, 220, 320 coins
     Clover Bun    every heart full again
     Trail Map     every chest still shut in this level shows as a gold mark on the goal compass, for this visit
     the blades    BLADES (shared/cast.js): [{ k, name, price, power, reach, make, line }]; COMBAT.setBlade(k) puts one in
                   Pip's paw. Bought blades are kept (blade.<k> in the journey) and can be swapped here for nothing.
                   SHOP.arm(W) puts the one he carries back in his paw as each level opens.

   What there is to spend: the levels hold about 800 coins lying about and in chests (Windmill Rise 124, Conch Cove 189,
   Mirrormere 162, Amberfall 323), and foes drop a few each. The five hearts cost 800 and the blades more again, so the
   first heart comes within one level, a blade or two by Mirrormere, and the last heart only to someone who really looks.
   The models are photographed as they turn (24 small pictures each, a couple a frame), so an open shop costs nothing to draw. */
const SHOP = (() => {
  const $ = id => document.getElementById(id), V3 = THREE.Vector3, SND = (n, o) => { if (typeof SOUND !== 'undefined') SOUND.ev(n, o); };
  const HONEY = [40, 80, 140, 220, 320], MAX = 8, FR = 24, PX = 168;

  /* ---------- the wares' models: flat facets, painted colour ---------- */
  const kit = f => { const b = new MODELS.B(17); f(b); const g = new THREE.Group(); g.add(b.mesh(MODELS.makeMat({ grain: 26, amt: .1 }))); return g; };
  const heartGeo = (s, d) => { const sh = new THREE.Shape([[0, .78], [.36, 1], [.72, .97], [1, .62], [.9, .12], [0, -.85], [-.9, .12], [-1, .62], [-.72, .97], [-.36, 1]].map(([x, y]) => new THREE.Vector2(x * s, y * s))); return new THREE.ExtrudeGeometry(sh, { depth: d, bevelEnabled: true, bevelSegments: 1, steps: 1, bevelSize: s * .16, bevelThickness: s * .2 }); };
  const MAKE = {
    honey: () => kit(b => {
      const amber = (c, n) => c.y > .5 ? 0xffc64a : n.x < -.3 ? 0xf6a828 : n.x > .5 ? 0xb8620f : 0xe28a1a;
      b.add(new THREE.CylinderGeometry(.4, .33, .2, 9), 0xe28a1a, { pos: [0, .1, 0], shade: amber }); b.add(new THREE.CylinderGeometry(.4, .4, .3, 9), 0xe28a1a, { pos: [0, .35, 0], shade: amber }); b.add(new THREE.CylinderGeometry(.27, .4, .14, 9), 0xe28a1a, { pos: [0, .57, 0], shade: amber });
      b.add(new THREE.CylinderGeometry(.29, .29, .07, 9), 0x7a4a22, { pos: [0, .66, 0] });
      b.add(new THREE.ConeGeometry(.46, .2, 9, 1), 0xf8ecce, { pos: [0, .76, 0], shade: (c, n) => n.x + n.z > .5 ? 0xe2cd9c : null }); b.add(new THREE.CylinderGeometry(.5, .44, .05, 9), 0xd8402e, { pos: [0, .67, 0] });
      b.add(new THREE.IcosahedronGeometry(.08, 0), 0xd8402e, { pos: [0, .9, 0] });
      for (const [z, r] of [[.41, 0], [-.41, Math.PI]]) b.add(heartGeo(.17, .05), 0xe5442f, { pos: [0, .33, z], rot: [0, r, 0], shade: (c, n) => n.y > .5 ? 0xff9d86 : n.y < -.4 ? 0xa8261f : null, vary: .1 }); }),
    bun: () => kit(b => {
      b.add(new THREE.SphereGeometry(.5, 9, 6), 0xd98a34, { pos: [0, .3, 0], scl: [1, .62, 1], jitter: .03, shade: (c, n) => n.y > .75 ? 0xf6bb5e : n.y > .25 ? 0xe39c42 : n.y < -.2 ? 0xf3dcae : null, vary: .1 });
      for (let k = 0; k < 4; k++) { const a = k * Math.PI / 2 + .4; b.add(new THREE.OctahedronGeometry(.16, 0), 0x5fa63a, { pos: [Math.cos(a) * .15, .61, Math.sin(a) * .15], scl: [1, .35, 1], shade: (c, n) => n.y > .4 && n.x < 0 ? 0x9fd25a : null }); }
      for (let k = 0; k < 9; k++) { const a = k * .7 + .2, r = .36; b.add(new THREE.OctahedronGeometry(.03, 0), 0xfff2cc, { pos: [Math.cos(a) * r, .52 + (k % 2) * .02, Math.sin(a) * r], scl: [1.5, .6, 1] }); } }),
    trail: () => kit(b => {
      const paper = (c, n) => n.z > .5 ? (Math.floor((c.x + 2) * 9) % 2 ? 0xf4e4ba : 0xeedaa8) : 0xd8bd82;
      for (let k = 0; k < 6; k++) { const x = -.375 + k * .15; b.add(new THREE.BoxGeometry(.152, .62, .02), 0xf4e4ba, { pos: [x, .42, Math.abs(k - 2.5) * -.018], rot: [0, (k - 2.5) * .05, 0], shade: paper }); }
      for (const x of [-.48, .48]) { b.add(new THREE.CylinderGeometry(.075, .075, .72, 8), 0xe2c88e, { pos: [x, .42, 0] }); for (const y of [.03, .81]) b.add(new THREE.CylinderGeometry(.05, .09, .08, 8), 0xa5672f, { pos: [x, y, 0], rot: [y < .4 ? Math.PI : 0, 0, 0] }); }
      for (const [x, y] of [[-.32, .24], [-.22, .33], [-.1, .36], [.02, .32], [.1, .42]]) for (const z of [.03, -.09]) b.add(new THREE.BoxGeometry(.06, .035, .02), 0x7a3f1a, { pos: [x, y, z], rot: [0, 0, .5] });
      for (const z of [.035, -.09]) for (const a of [.785, -.785]) b.add(new THREE.BoxGeometry(.26, .055, .02), 0xc4342a, { pos: [.24, .56, z], rot: [0, 0, a], vary: 0 }); })
  };
  // a blade stands on its hilt, leaning, as if stuck in the pack
  const lean = m => { const g = new THREE.Group(), h = new THREE.Group(); h.add(m); h.rotation.z = -.62; g.add(h); return g; };

  /* ---------- the list ---------- */
  const blades = () => typeof BLADES !== 'undefined' ? BLADES : typeof CAST !== 'undefined' && CAST.BLADES || [];
  const plain = k => String(k || 'clover').replace(/_blade$/, '');   // (the first blade is 'clover' to one file and 'clover_blade' to another)
  const inHand = () => typeof COMBAT !== 'undefined' && COMBAT.blade ? plain((COMBAT.blade() || {}).k) : plain(null);
  const owns = b => !b.price || J.has('blade.' + b.k);
  // the fight (shared/combat.js) is told of every blade: a reach given as a part of the first blade's is turned into metres
  function arm(W) { if (typeof COMBAT !== 'undefined') for (const b of blades()) if (b.price) COMBAT.addBlade?.({ ...b, reach: b.reach < 2.3 ? b.reach * 2.9 : b.reach }); paw(W, inHand()); }
  const paw = (W, k) => { if (typeof CAST !== 'undefined') CAST.setBlade?.(W.pip, k); };
  function wield(W, b) { if (typeof COMBAT !== 'undefined') { arm(W); if (COMBAT.setBlade?.(b.k) === false) COMBAT.setBlade(b.k + '_blade'); } paw(W, b.k); }
  function wares(W) {
    const out = [], n = W.maxHearts - 3;
    out.push({ k: 'honey', name: 'Heart Honey', line: n < HONEY.length ? 'One more heart, for good.' : 'Pip has every heart there is.', price: HONEY[n], gone: n >= HONEY.length ? 'All yours' : null, make: MAKE.honey,
      buy: () => { W.maxHearts = Math.min(MAX, W.maxHearts + 1); W.hearts = W.maxHearts; SND('heart'); } });
    // two new blades at a time, the cheapest first, so there is always something to save for and never a wall of swords;
    // the ones Pip already has are at the bottom of the pack, to swap
    const B = blades(), fresh = B.filter(b => !owns(b)).slice(0, 2), mine = B.filter(owns);
    const ware = b => { const own = owns(b), held = inHand() === plain(b.k);
      return { k: 'blade.' + b.k, name: b.name, line: b.line || '', price: own ? 0 : b.price, gone: held ? 'In hand' : null, own, blade: b, make: () => lean(typeof b.make === 'function' ? b.make() : MODELS[b.make]()),
        buy: () => { if (b.price) J.set('blade.' + b.k); wield(W, b); SND('find', { k: 'blade' }); MODELS.pipPlay(W.pip, 'victory'); } }; };
    out.push(...fresh.map(ware));
    out.push({ k: 'bun', name: 'Clover Bun', line: 'Fills every heart.', price: 8, gone: W.hearts >= W.maxHearts ? 'Hearts full' : null, make: MAKE.bun, buy: () => { W.hearts = W.maxHearts; SND('heart'); } });
    if (W.chests.length) { const shut = W.chests.filter(c => !c.opened).length; out.push({ k: 'trail', name: 'Trail Map', line: shut ? `Marks the ${shut === 1 ? 'last chest' : shut + ' chests'} still shut here on your compass, for this visit.` : 'Every chest here is open already.', price: 15, gone: W.trailMap ? 'On your compass' : shut ? null : 'None left', make: MAKE.trail, buy: () => { W.trailMap = true; SND('map_draw'); } }); }
    if (mine.length > 1) out.push(...mine.map(ware));
    return out;
  }

  /* ---------- turning pictures ---------- */
  const STRIP = {};   // key -> { c: the 24 pictures in a row, n: how many are taken, m, half, y }
  function strip(w) { return STRIP[w.k] ||= (() => { try { const m = w.make(), b = new THREE.Box3().setFromObject(m), s = b.getSize(new V3()), c = document.createElement('canvas'); c.width = PX * FR; c.height = PX; return { c, n: 0, m, half: Math.max(s.y, Math.hypot(s.x, s.z)) * .53, y: (b.max.y + b.min.y) / 2 }; } catch (e) { return { bad: true, n: 0 }; } })(); }
  // the first picture of each ware first, then the rest, so the shop is never empty while they are taken
  function develop(list, count) { const S = list.map(strip).filter(s => !s.bad && s.n < FR && HUD.loaded(s.m)); S.sort((a, b) => (a.n > 0) - (b.n > 0));
    for (const s of S) { while (count > 0 && s.n < FR) { const p = GAME.snapshot(s.m, { px: PX, smooth: true, half: s.half, lookY: s.y, tilt: 14, turn: s.n / FR * Math.PI * 2 - .5 }); s.c.getContext('2d').drawImage(p, s.n * PX, 0); s.n++; count--; if (s.n === 1) break; } if (count <= 0) return; } }

  /* ---------- the sheet ---------- */
  const CSS = `
#pipShop{position:fixed;inset:0;z-index:16;display:none;background:#1b120899;font-family:Fredoka,ui-rounded,system-ui,sans-serif;color:var(--ink);touch-action:pan-y}#pipShop.on{display:block}
#pipShop .sheet{position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);width:min(calc(100vw - 16px),820px);max-height:calc(100% - 20px - var(--st) - var(--sb));display:flex;flex-direction:column;animation:sIn .26s cubic-bezier(.2,1.2,.4,1)}@keyframes sIn{0%{transform:translate(-50%,-44%) scale(.96);opacity:0}}
#pipShop .top{display:flex;align-items:center;gap:12px;padding:16px 62px 8px 18px;flex:none}
#pipShop .face{position:relative;width:78px;height:78px;flex:none}#pipShop .face svg,#pipShop .face canvas{position:absolute;inset:0;width:100%;height:100%}#pipShop .face .hills,#pipShop .face canvas{inset:11%;width:78%;height:78%}#pipShop .face canvas{clip-path:circle(50%)}
#pipShop h2{margin:0;font:400 30px/1 'IM Fell English SC',Georgia,serif}#pipShop .says{margin:4px 0 0;font-size:17px;line-height:1.25;color:#4a3018}
#pipShop .have{display:flex;align-items:center;gap:16px;padding:2px 20px 10px;font-size:20px;font-weight:600;flex:none}#pipShop .have span{display:flex;align-items:center;gap:7px}#pipShop .have svg{width:26px;height:24px}
#pipShop .x{position:absolute;right:12px;top:12px;width:50px;height:50px;border:0;background:none;padding:0;z-index:2;cursor:pointer}#pipShop .x svg{width:100%;height:100%}
#pipShop .list{overflow-y:auto;-webkit-overflow-scrolling:touch;overscroll-behavior:contain;display:grid;grid-template-columns:repeat(auto-fit,minmax(164px,1fr));gap:12px;padding:4px 16px 20px}
#pipShop .ware{position:relative;display:flex;flex-direction:column;align-items:center;text-align:center;padding:8px 10px 12px;background:#fdf5e0;clip-path:polygon(8px 0,calc(100% - 8px) 0,100% 8px,100% calc(100% - 8px),calc(100% - 8px) 100%,8px 100%,0 calc(100% - 8px),0 8px)}
#pipShop .ware canvas{width:118px;height:118px;display:block}#pipShop .ware .plate{position:absolute;left:50%;top:86px;width:104px;height:30px;margin-left:-52px;background:radial-gradient(closest-side,#7a4a2255,#0000)}#pipShop .ware canvas{position:relative}
#pipShop .ware b{font:400 23px/1.05 'IM Fell English SC',Georgia,serif;margin-top:2px}#pipShop .ware p{margin:4px 0 10px;font-size:16px;line-height:1.25;color:#4a3018;flex:1;text-wrap:balance}
#pipShop .stat{display:grid;grid-template-columns:auto auto;gap:1px 9px;margin:-4px 0 10px;text-align:left;line-height:1.25;font-size:15px;font-weight:600;color:#6b4a2b}#pipShop .stat i{display:inline-block;width:8px;height:12px;margin-left:2px;background:#d8bf8a;clip-path:polygon(50% 0,100% 50%,50% 100%,0 50%)}#pipShop .stat i.on{background:#d9621a}
#pipShop .buy{width:100%;min-height:50px;border:0;cursor:pointer;font:600 20px/1 Fredoka,system-ui,sans-serif;color:#fff8ea;background:linear-gradient(170deg,#ef8630 50%,#d9621a 50%);clip-path:polygon(9px 0,calc(100% - 9px) 0,100% 50%,calc(100% - 9px) 100%,9px 100%,0 50%);display:flex;align-items:center;justify-content:center;gap:8px;text-shadow:0 1px 0 #7a2f08}
#pipShop .buy:active{transform:translateY(2px)}#pipShop .buy:focus-visible,#pipShop .x:focus-visible{outline:3px solid #2f9c8c;outline-offset:-3px}
#pipShop .buy.poor{background:#e3d2a8;color:#6b4a2b;text-shadow:none;font-size:17px;flex-direction:column;gap:3px}#pipShop .buy.poor small{font-size:15px;font-weight:500}#pipShop .buy.poor span{display:flex;align-items:center;gap:6px}
#pipShop .buy.gone{background:#cfe3c4;color:#2e5a2a;text-shadow:none;font-size:18px;cursor:default}#pipShop .buy.take{background:linear-gradient(170deg,#3aa996 50%,#2a8a7a 50%);text-shadow:none}
#pipShop .ware.no{animation:sNo .3s}@keyframes sNo{25%{transform:translateX(-6px)}75%{transform:translateX(6px)}}
#pipShop .ware.got canvas{animation:sGot .8s cubic-bezier(.3,1.5,.5,1)}@keyframes sGot{30%{transform:translateY(-26px) scale(1.28)}60%{transform:translateY(0) scale(1.1,.88)}}
#pipShop .ray{position:absolute;left:50%;top:66px;width:12px;height:12px;margin:-6px;background:#f2c14a;clip-path:polygon(50% 0,62% 38%,100% 50%,62% 62%,50% 100%,38% 62%,0 50%,38% 38%);animation:sRay .7s ease-out forwards;pointer-events:none}@keyframes sRay{0%{transform:rotate(var(--a)) translateY(-14px) scale(.6)}100%{transform:rotate(var(--a)) translateY(-86px) scale(2.2);opacity:0}}
@media (min-width:640px){#pipShop .have{position:absolute;right:78px;top:27px;padding:0}#pipShop .says{max-width:46vw}}
@media (max-height:520px){#pipShop .top{padding:10px 60px 4px 16px}#pipShop .face{width:56px;height:56px}#pipShop h2{font-size:26px;display:inline}#pipShop .have{top:22px}#pipShop .sheet{width:min(calc(100vw - 16px - var(--sl) - var(--sr)),900px)}#pipShop .says{max-width:46vw}}
@media (prefers-reduced-motion:reduce){#pipShop *{animation:none!important}}`;
  let el = null, GAME = null, who = null, list = [], raf = 0, spin = 0, last = 0, shownCoins = 0;
  const BYE = '<svg viewBox="0 0 48 48" aria-hidden="true"><path d="M15 15l18 18M33 15L15 33" stroke="#2f1d10" stroke-width="5" stroke-linecap="round"/></svg>';
  function build() {
    const st = document.createElement('style'); st.textContent = CSS; document.head.append(st);
    el = document.createElement('div'); el.id = 'pipShop'; el.setAttribute('role', 'dialog'); el.setAttribute('aria-label', "Bramble's pack");
    el.innerHTML = `<div class="sheet parch" style="--torn:${HUD.torn(51, 22, 26, 5)}"><button class="x" aria-label="Close the shop">${BYE}</button><div class="top"><div class="face"></div><div><h2>Bramble's Pack</h2><p class="says" role="status"></p></div></div><div class="have"><span class="hh"></span><span><i class="pipCoin"></i><b class="cc"></b></span></div><div class="list"></div></div>`;
    document.body.append(el);
    el.querySelector('.x').addEventListener('click', close); el.addEventListener('pointerdown', e => { if (e.target === el && performance.now() - openedAt > 350) close(); });
    el.querySelector('.list').addEventListener('click', e => { const b = e.target.closest('.buy'); if (b) buy(list[+b.dataset.i], b.closest('.ware')); });
    document.addEventListener('keydown', e => { if (!el.classList.contains('on')) return; if (e.key === 'Escape') { e.preventDefault(); close(); } e.stopPropagation(); }, true);
  }
  const says = t => { el.querySelector('.says').textContent = t; };
  let openedAt = 0, boughtAt = 0;
  function open(n) {
    GAME = window.LEVEL_TEST.game; who = n; if (!el) build(); const W = GAME.world; HUD.hold('shop', true); openedAt = performance.now(); shownCoins = W.coins;
    const f = el.querySelector('.face'); f.innerHTML = `<svg viewBox="0 0 100 100"><polygon points="${STICK.poly(16, 50, .5)}" fill="#2b1b0e"/>${STICK.bezel(16, 39, 47, .5)}<polygon points="${STICK.poly(16, 39, .5)}" fill="#8fd3e0"/></svg>`; const p = HUD.portrait(n); if (p) f.append(HUD.copy(p));
    says(J.has('own.any') ? 'Back again! Good. My back could use a lighter pack.' : 'Have a look, young fox. No charge for looking.'); draw(); el.classList.add('on'); el.querySelector('.list').scrollTop = 0; SND('map_open'); n.m.userData.play?.('wave');
    last = 0; cancelAnimationFrame(raf); raf = requestAnimationFrame(frame);
  }
  function close() { if (!el.classList.contains('on')) return; el.classList.remove('on'); HUD.hold('shop', false); cancelAnimationFrame(raf); J.flush?.(); }
  function draw() {
    const W = GAME.world; list = wares(W); el.querySelector('.hh').innerHTML = HUD.heartSvg(true) + `${W.hearts} of ${W.maxHearts}`; el.querySelector('.cc').textContent = shownCoins;
    const pips = (v, of = 3) => Array.from({ length: of }, (_, i) => `<i class="${i < v ? 'on' : ''}"></i>`).join(''), B = blades(), rank = (b, k) => { const all = [...new Set(B.map(q => q[k]))].sort((x, y) => x - y); return all.length < 2 ? 2 : 1 + Math.round(all.indexOf(b[k]) / (all.length - 1) * 2); };
    const box = el.querySelector('.list'), keep = box.scrollTop;
    box.innerHTML = list.map((w, i) => { const poor = !w.gone && !w.own && w.price > W.coins, cl = w.gone ? 'gone' : poor ? 'poor' : w.own ? 'take' : '';
      const face = w.gone ? w.gone : w.own ? 'Take it up' : poor ? `<span><i class="pipCoin"></i>${w.price}</span><small>${w.price - W.coins} more to go</small>` : `<i class="pipCoin"></i>${w.price}`;
      return `<div class="ware" data-k="${w.k}"><i class="plate"></i><canvas width="${PX}" height="${PX}"></canvas><b>${w.name}</b><p>${w.line}</p>${w.blade ? `<div class="stat"><span>Power</span><span>${pips(rank(w.blade, 'power'))}</span><span>Reach</span><span>${pips(rank(w.blade, 'reach'))}</span></div>` : ''}<button class="buy ${cl}" data-i="${i}" ${w.gone ? 'disabled' : ''} aria-label="${w.gone || (w.own ? 'Take up the ' : 'Buy ') + w.name + (w.own ? '' : ' for ' + w.price + ' coins')}">${face}</button></div>`; }).join('');
    box.scrollTop = keep; paint();
  }
  function buy(w, card) {
    const W = GAME.world, now = performance.now(); if (!w || w.gone || now - boughtAt < 450) return;   // (a double tap buys one)
    if (!w.own && w.price > W.coins) { SND('clink'); card.classList.remove('no'); void card.offsetWidth; card.classList.add('no'); says(`That one wants ${w.price - W.coins} more coins. They're all over, if you look up.`); return; }
    boughtAt = now; if (!w.own) { W.coins -= w.price; J.set('own.any'); SND('coin'); } w.buy(); who.m.userData.play?.('talk');
    says(w.own ? 'That one again? Suits you.' : w.k === 'honey' ? 'My own bees. Good for the heart, that is.' : w.k === 'bun' ? 'Baked this morning. Mostly.' : w.k === 'trail' ? "Follow the gold marks. You didn't hear it from me." : 'Mind the sharp end!');
    game_hud(W); draw(); const c = el.querySelector(`.ware[data-k="${w.k}"]`); if (c) { c.classList.add('got'); for (let i = 0; i < 10; i++) { const r = document.createElement('i'); r.className = 'ray'; r.style.setProperty('--a', i * 36 + 'deg'); c.append(r); r.addEventListener('animationend', () => r.remove()); } }
  }
  const game_hud = W => HUD.hud({ hearts: W.hearts, max: W.maxHearts, coins: W.coins, found: W.found });
  function paint() { el.querySelectorAll('.ware').forEach(d => { const s = STRIP[d.dataset.k]; if (!s || !s.n) return; const g = d.querySelector('canvas').getContext('2d'), f = s.n < FR ? 0 : Math.floor(spin) % FR; g.clearRect(0, 0, PX, PX); g.drawImage(s.c, f * PX, 0, PX, PX, 0, 0, PX, PX); }); }
  function frame(now) {
    if (!el.classList.contains('on')) return; const dt = Math.min(.05, (now - (last || now)) / 1000); last = now; spin += dt * 9; develop(list, 2); paint();
    const c = GAME.world.coins; if (shownCoins !== c) { shownCoins += Math.sign(c - shownCoins) * Math.max(1, Math.min(Math.abs(c - shownCoins), Math.round(Math.abs(c - shownCoins) * .12))); el.querySelector('.cc').textContent = shownCoins; }
    raf = requestAnimationFrame(frame);
  }
  return { open, close, wares, arm, MAKE, get on() { return !!el && el.classList.contains('on'); }, strips: STRIP };
})();
