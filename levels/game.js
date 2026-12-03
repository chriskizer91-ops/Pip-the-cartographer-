/* ======================= levels/game.js =======================
   The game around the levels. Only in the full game (game/build.py sets window.__GAME); a level built alone has none.
   - The title: Windmill Rise itself, live, the camera drifting round Pip on the windmill hill; "Tap to start", then
     Continue · New journey · Atlas · Map table, and the options cog.
   - The Atlas: Pip's parchment world map, ten sheets in the world's layout, each the real level drawn in ink. A sheet
     not yet surveyed is blotted: one blot for each survey pin still to plant. Every pin, the map fragment and the
     teacher's clue earn the gold seal. Tap a sheet for its card and Travel.
   - Roads: walking out of a level's exit draws the route on the Atlas and opens the next level, Pip arriving at the
     matching edge (`#from-e`: he came in by the east edge). A road to a level not built yet says so.
   - In every level: one round map button top right (the Atlas, options, the title); the level's name on arrival;
     the numbers (triangles, draws, fps) only if Options says so.
   - The save: where Pip is, the levels visited and the best chests found, in 'pip.game.v1'; the journey's own flags
     (items, pins, fragments, clues) stay in shared/journey.js. New journey wipes both.
   GAMEUI.inkSheet() draws the level being played as an Atlas sheet; game/build.py --sheets uses it for every level. */
{
  const G = window.__GAME;
  if (G) {
    const $ = id => document.getElementById(id), T = window.LEVEL_TEST, game = T.game, CUR = G.cur, LV = G.levels, ME = LV[CUR];
    const SND = (n, o) => { if (typeof SOUND !== 'undefined') SOUND.ev(n, o); };
    const esc = s => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);
    /* ---- the save ---- */
    const KEY = 'pip.game.v1';
    let SV = {}; try { SV = JSON.parse(localStorage.getItem(KEY) || '{}') || {}; } catch (e) { SV = {}; }
    SV.visited = SV.visited || {}; SV.chests = SV.chests || {}; SV.opt = Object.assign({ numbers: false, sfx: true }, SV.opt || {});
    const save = () => { try { localStorage.setItem(KEY, JSON.stringify(SV)); } catch (e) {} };
    const jid = id => LV[id] && LV[id].journey;
    const pinsOf = id => (jid(id) ? J.get('pins.' + jid(id)) || 0 : 0);
    const sealed = id => jid(id) && pinsOf(id) >= 3 && J.has('fragment.' + jid(id)) && J.has('clue.' + jid(id));
    const isTitle = G.title === CUR && !/^#(play|from-)/.test(location.hash);

    /* ---- the look: parchment and ink, the game's Fredoka buttons, IM Fell for names ---- */
    const css = document.createElement('style'); css.textContent = `
      :root{--paper:#efe0bd;--paper2:#e2cd9f;--ink:#3b2716;--ink2:#6b4a2b;--brass:#c4922e;--seal:#d9a628}
      #stats{display:${SV.opt.numbers ? 'block' : 'none'};right:66px}
      #gMap{position:fixed;right:10px;top:calc(10px + var(--st));width:48px;height:48px;border-radius:50%;background:var(--chip);color:var(--cream);display:grid;place-items:center;z-index:5}
      #gMap svg{width:26px;height:26px}
      body.gTitle #hud,body.gTitle #musBtn,body.gTitle #pad,body.gTitle #stats,body.gTitle #gMap,body.gTitle .pip-stick,body.gTitle #toast{display:none!important}
      .gLayer{position:fixed;inset:0;z-index:20;display:none}.gLayer.on{display:block}
      .paper{background:radial-gradient(120% 90% at 50% 40%,var(--paper) 55%,var(--paper2) 100%);color:var(--ink)}
      .paper::before{content:'';position:absolute;inset:0;pointer-events:none;opacity:.35;background-image:radial-gradient(#7a5a3322 1px,transparent 1.4px);background-size:7px 7px}
      .fell{font-family:'IM Fell English SC',Georgia,serif;font-weight:400}
      .gBtn{display:block;width:100%;min-height:54px;border-radius:999px;background:#fff8ee;color:#3b2016;font-size:19px;font-weight:600;box-shadow:0 4px 0 #0005;padding:0 22px}
      .gBtn.pri{background:var(--or);color:#fff}.gBtn.ghost{background:#1b2417b3;color:var(--cream);box-shadow:none}
      .gBtn:active{transform:translateY(2px);box-shadow:0 2px 0 #0005}
      .gBtn small{display:block;font-size:13px;font-weight:500;opacity:.85;margin-top:-3px}
      .gx{position:absolute;top:calc(10px + var(--st));right:10px;width:48px;height:48px;border-radius:50%;background:#3b271622;color:var(--ink);font-size:26px;line-height:48px;z-index:2}
      /* the title */
      #gTitle{z-index:15;background:linear-gradient(#0000 40%,#1b241766 100%)}
      #gLogo{position:absolute;left:0;right:0;top:calc(9vh + var(--st));text-align:center;pointer-events:none}
      #gLogo b{display:block;font:400 clamp(84px,25vw,150px)/.9 'IM Fell English SC',Georgia,serif;color:#fff4e2;letter-spacing:.04em;text-shadow:0 3px 0 #6b3a14,0 6px 0 #3b2716,0 10px 22px #0007}
      #gLogo span{display:inline-block;margin-top:10px;padding:6px 22px 8px;font:400 clamp(22px,6.4vw,34px)/1 'IM Fell English SC',Georgia,serif;color:var(--ink);background:var(--paper);border-radius:4px;box-shadow:0 4px 0 #3b271655,0 8px 18px #0005;transform:rotate(-1.5deg)}
      #gTap{position:absolute;left:0;right:0;bottom:calc(16vh + var(--sb));text-align:center;font-size:20px;font-weight:600;color:#fff8ec;text-shadow:0 2px 6px #000a;animation:gPulse 1.6s ease-in-out infinite}
      @keyframes gPulse{50%{opacity:.35}}
      #gMenu{position:absolute;left:50%;bottom:calc(5vh + var(--sb));transform:translateX(-50%);width:min(86vw,360px);display:none;flex-direction:column;gap:12px}
      #gMenu .row{display:flex;gap:12px}#gMenu .row .gBtn{flex:1}
      #gTitle.ready #gTap{display:none}#gTitle.ready #gMenu{display:flex}
      #gCog{position:absolute;top:calc(10px + var(--st));right:10px;width:48px;height:48px;border-radius:50%;background:var(--chip);color:var(--cream);display:none;place-items:center}
      #gTitle.ready #gCog{display:grid}#gCog svg{width:24px;height:24px}
      /* the Atlas */
      #gAtlas{overflow-y:auto;-webkit-overflow-scrolling:touch}
      #gAtlas .in{position:relative;max-width:560px;margin:0 auto;padding:calc(16px + var(--st)) 14px calc(28px + var(--sb))}
      #gAtlas h2{margin:4px 0 2px;font-size:34px;text-align:center}
      #gAtlas .sub{text-align:center;font-size:14px;color:var(--ink2);margin-bottom:14px}
      #gGrid{position:relative;display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px}
      #gGrid svg.roads{position:absolute;inset:0;width:100%;height:100%;pointer-events:none;overflow:visible}
      .sh{position:relative;aspect-ratio:1/1.08;border:0;padding:0;background:none;color:var(--ink);text-align:center;font:inherit}
      .sh .pg{position:absolute;inset:0 0 26% 0;background:#f4e8cc;border-radius:3px;box-shadow:0 2px 0 #3b271633,0 3px 10px #3b271630;overflow:hidden;transform:rotate(var(--r,0deg))}
      .sh .pg img{position:absolute;inset:6%;width:88%;height:88%;object-fit:contain;image-rendering:pixelated}
      .sh .pg svg.blot{position:absolute;inset:0;width:100%;height:100%}
      .sh .nm{position:absolute;left:0;right:0;bottom:7%;font-size:15px;line-height:1.05}
      .sh .pins{position:absolute;left:0;right:0;bottom:0;display:flex;gap:4px;justify-content:center}
      .sh .pins i{width:9px;height:9px;border-radius:50%;border:1.5px solid var(--ink2)}.sh .pins i.on{background:var(--brass);border-color:#7a5a16}
      .sh .seal{position:absolute;right:-4px;top:-6px;width:34px;height:34px}
      .sh .here{position:absolute;left:50%;top:-9px;transform:translateX(-50%);background:var(--or);color:#fff;font-size:11px;font-weight:600;padding:2px 8px;border-radius:999px;white-space:nowrap}
      .pg.fog img,.big.fog img{opacity:.38;filter:sepia(.6)}
      .sh.future .pg{background:repeating-linear-gradient(-45deg,#ead9b4 0 6px,#e4d1a8 6px 12px)}
      .sh.future .nm{color:var(--ink2)}
      .sh .q{position:absolute;inset:0;display:grid;place-items:center;font:400 40px 'IM Fell English SC',Georgia,serif;color:#3b271655}
      #gExtra{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;margin-top:22px}
      #gExtra .card{border:2px dashed #6b4a2b66;border-radius:10px;padding:12px;background:#f6ebd3;text-align:left;color:var(--ink);font:inherit}
      #gExtra .card b{display:block;font:400 19px 'IM Fell English SC',Georgia,serif}#gExtra .card span{font-size:13px;color:var(--ink2)}
      #gAtlasBar{display:flex;gap:10px;margin-top:20px}#gAtlasBar .gBtn{flex:1;min-height:48px;font-size:16px}
      /* a sheet's card */
      #gSheet{background:#1b241799}
      #gSheet .card{position:absolute;left:50%;bottom:0;transform:translateX(-50%);width:min(100%,520px);border-radius:18px 18px 0 0;padding:18px 18px calc(18px + var(--sb))}
      #gSheet .big{position:relative;margin:0 auto 10px;width:min(68vw,300px);aspect-ratio:1;background:#f4e8cc;border-radius:4px;box-shadow:0 3px 12px #3b271640;overflow:hidden}
      #gSheet .big img{position:absolute;inset:4%;width:92%;height:92%;object-fit:contain;image-rendering:pixelated}#gSheet .big svg{position:absolute;inset:0;width:100%;height:100%}
      #gSheet h3{margin:0;text-align:center;font-size:30px}#gSheet .s2{text-align:center;color:var(--ink2);font-size:14px;margin-bottom:10px}
      #gSheet ul{list-style:none;padding:0;margin:0 0 14px;display:grid;grid-template-columns:1fr 1fr;gap:4px 12px;font-size:15px}
      #gSheet li b{font-weight:600}#gSheet .acts{display:flex;gap:10px}#gSheet .acts .gBtn{flex:1}
      /* travelling */
      #gTravel{display:none;place-items:center}#gTravel.on{display:grid}
      #gTravel .route{width:min(80vw,380px);aspect-ratio:1}
      #gTravel .to{font-size:clamp(34px,10vw,52px);text-align:center;opacity:0;transition:opacity .8s .9s}#gTravel.go .to{opacity:1}
      #gTravel .from{text-align:center;color:var(--ink2);font-size:15px;margin-bottom:6px}
      #gTravel path.ink{stroke:var(--ink);stroke-width:3;fill:none;stroke-linecap:round;stroke-dasharray:6 7}
      /* options and asking */
      #gOpts .card,#gAsk .card{position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);width:min(90vw,380px);border-radius:16px;padding:20px}
      #gOpts,#gAsk{background:#1b241799}
      #gOpts h3,#gAsk h3{margin:0 0 12px;font-size:28px;text-align:center}
      .opt{display:flex;align-items:center;justify-content:space-between;gap:10px;padding:10px 0;border-bottom:1px solid #3b271622;font-size:17px}
      .opt .seg{display:flex;gap:4px;flex-wrap:wrap;justify-content:flex-end}
      .opt .seg button{min-width:36px;height:36px;border-radius:999px;background:#fff8ee;color:var(--ink);font-size:15px;box-shadow:0 2px 0 #3b271633}
      .opt .seg button.on{background:var(--ink);color:var(--paper)}
      #gOpts .bar,#gAsk .bar{display:flex;flex-direction:column;gap:10px;margin-top:16px}
      #gAsk p{margin:0 0 6px;text-align:center;font-size:16px}
      /* the level's name on arrival */
      #gCard{position:fixed;left:0;right:0;top:24vh;text-align:center;pointer-events:none;z-index:4;opacity:0;transition:opacity 1s}
      #gCard.on{opacity:1}#gCard b{display:block;font:400 clamp(40px,12vw,66px)/1 'IM Fell English SC',Georgia,serif;color:#fff4e2;text-shadow:0 3px 0 #3b2716,0 6px 16px #000a}
      #gCard span{display:inline-block;margin-top:8px;font-size:16px;color:#fff4e2;background:#1b2417b3;padding:3px 12px;border-radius:999px}
      @media (prefers-reduced-motion:reduce){#gTap{animation:none}#gTravel .to,#gCard{transition:none}}`;
    document.head.append(css);

    /* ---- pictures drawn in code: the map icon, the cog, a blot, the seal ---- */
    const ICON_MAP = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"><path d="M3 6l6-2 6 2 6-2v14l-6 2-6-2-6 2z"/><path d="M9 4v14M15 6v14"/></svg>';
    const ICON_COG = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="3.2"/><path d="M12 2.5v3M12 18.5v3M2.5 12h3M18.5 12h3M5.3 5.3l2.1 2.1M16.6 16.6l2.1 2.1M5.3 18.7l2.1-2.1M16.6 7.4l2.1-2.1"/></svg>';
    const rnd = seed => () => (seed = (seed * 1664525 + 1013904223) >>> 0) / 4294967296;
    const hashS = s => [...s].reduce((h, c) => (h * 31 + c.charCodeAt(0)) >>> 0, 7);
    function blobPath(r, cx, cy, R) { const n = 11, pts = []; for (let i = 0; i < n; i++) { const a = i / n * Math.PI * 2, k = R * (.72 + r() * .5); pts.push([cx + Math.cos(a) * k, cy + Math.sin(a) * k]); }
      let d = ''; for (let i = 0; i < n; i++) { const p = pts[i], q = pts[(i + 1) % n], m = [(p[0] + q[0]) / 2, (p[1] + q[1]) / 2]; d += (i ? ' Q' : 'M' + ((pts[n - 1][0] + p[0]) / 2) + ' ' + ((pts[n - 1][1] + p[1]) / 2) + ' Q') + p[0].toFixed(1) + ' ' + p[1].toFixed(1) + ' ' + m[0].toFixed(1) + ' ' + m[1].toFixed(1); }
      return d + 'Z'; }
    // the blots over a sheet: one for each pin still to plant; a sheet never visited is mostly ink
    // (a sheet never visited is also faded: the class 'fog' on its page)
    function blots(id) { const r = rnd(hashS(id)), left = SV.visited[id] ? 3 - pinsOf(id) : 3; let out = '';
      const spots = [[30, 32], [70, 50], [38, 74]];
      for (let i = 0; i < left; i++) { const [x, y] = spots[i]; out += `<path d="${blobPath(r, x, y, 13)}" fill="#20160c" opacity=".82"/><circle cx="${x + 13}" cy="${y + 11}" r="${1.5 + r() * 2}" fill="#20160c" opacity=".75"/><circle cx="${x - 12}" cy="${y + 9}" r="${1 + r() * 1.5}" fill="#20160c" opacity=".7"/>`; }
      return out ? `<svg class="blot" viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">${out}</svg>` : ''; }
    const SEAL = '<svg class="seal" viewBox="0 0 40 40" aria-label="Sealed: every pin, the fragment and the clue"><circle cx="20" cy="20" r="17" fill="#d9a628" stroke="#7a5a16" stroke-width="2"/><circle cx="20" cy="20" r="11.5" fill="none" stroke="#7a5a16" stroke-width="1.4" stroke-dasharray="2 2"/><path d="M20 11l2.6 5.6 6 .6-4.5 4 1.3 6-5.4-3.1-5.4 3.1 1.3-6-4.5-4 6-.6z" fill="#fff1c4" stroke="#7a5a16"/></svg>';

    /* ---- the layers ---- */
    const layer = (id, cls, html) => { const d = document.createElement('div'); d.id = id; d.className = 'gLayer ' + cls; d.innerHTML = html; document.body.append(d); return d; };
    const mapBtn = document.createElement('button'); mapBtn.id = 'gMap'; mapBtn.setAttribute('aria-label', 'The Atlas and options'); mapBtn.innerHTML = ICON_MAP; document.body.append(mapBtn);
    const card = document.createElement('div'); card.id = 'gCard'; card.setAttribute('aria-live', 'polite'); document.body.append(card);
    const atlas = layer('gAtlas', 'paper', `<button class="gx" aria-label="Close the Atlas">×</button><div class="in"><h2 class="fell">The Great Atlas</h2><div class="sub" id="gAtSub"></div><div id="gGrid"></div><div id="gExtra"></div><div id="gAtlasBar"></div></div>`);
    const sheet = layer('gSheet', '', `<div class="card paper"></div>`);
    const travel = layer('gTravel', 'paper', '');
    const opts = layer('gOpts', '', `<div class="card paper"></div>`);
    const ask = layer('gAsk', '', `<div class="card paper"></div>`);
    const open = (el, on = true) => { el.classList.toggle('on', on); paused(); };
    const paused = () => { const any = [atlas, sheet, opts, ask, travel].some(e => e.classList.contains('on')); game.setStick(0, 0); if (any) game.world.target = null; };
    mapBtn.addEventListener('click', () => { drawAtlas(); open(atlas); SND('map_open'); });
    atlas.querySelector('.gx').addEventListener('click', () => open(atlas, false));
    sheet.addEventListener('click', e => { if (e.target === sheet) open(sheet, false); });
    opts.addEventListener('click', e => { if (e.target === opts) open(opts, false); });
    ask.addEventListener('click', e => { if (e.target === ask) open(ask, false); });
    // while a parchment is open, the keys don't walk Pip behind it
    document.addEventListener('keydown', e => { if (document.body.classList.contains('gTitle') || [atlas, sheet, opts, ask, travel].some(x => x.classList.contains('on'))) { if (e.key === 'Escape') { for (const x of [ask, opts, sheet, atlas]) if (x.classList.contains('on')) { open(x, false); break; } } e.stopPropagation(); } }, true);

    /* ---- the Atlas ---- */
    const ORDER = Object.keys(LV).filter(id => LV[id].grid);
    function drawAtlas() {
      const n = ORDER.filter(id => LV[id].file).length, seals = ORDER.filter(sealed).length, vis = ORDER.filter(id => SV.visited[id]).length;
      $('gAtSub').textContent = `${vis} of ${ORDER.length} sheets surveyed` + (seals ? ` · ${seals} sealed` : '');
      const cells = []; for (let r = 0; r < 4; r++) for (let c = 0; c < 3; c++) cells.push(ORDER.find(id => LV[id].grid[0] === r && LV[id].grid[1] === c) || null);
      $('gGrid').innerHTML = cells.map((id, i) => {
        if (!id) return '<div aria-hidden="true"></div>';
        const L = LV[id], img = G.sheets && G.sheets[id], fut = !L.file, tilt = ((hashS(id) % 7) - 3) * .5;
        const pins = L.journey && L.file ? `<div class="pins" aria-label="${pinsOf(id)} of 3 survey pins">${[0, 1, 2].map(k => `<i class="${k < pinsOf(id) ? 'on' : ''}"></i>`).join('')}</div>` : '';
        return `<button class="sh${fut ? ' future' : ''}" data-id="${id}" style="--r:${tilt}deg" aria-label="${esc(L.name)}${fut ? ', not surveyed yet' : ''}">
          <div class="pg${!fut && !SV.visited[id] ? ' fog' : ''}">${img && !fut ? `<img src="${img}" alt="">` : ''}${fut ? (L.blank ? '' : '<div class="q">?</div>') : blots(id)}</div>
          ${id === CUR && !isTitleUp() ? '<span class="here">You are here</span>' : ''}${sealed(id) ? SEAL : ''}
          <div class="nm fell">${esc(L.name)}</div>${pins}</button>`; }).join('');
      // the roads between neighbouring sheets, in faint ink
      requestAnimationFrame(() => { const g = $('gGrid'), gr = g.getBoundingClientRect(), pos = {};
        g.querySelectorAll('.sh').forEach(b => { const r = b.querySelector('.pg').getBoundingClientRect(); pos[b.dataset.id] = [r.left - gr.left + r.width / 2, r.top - gr.top + r.height / 2]; });
        let d = ''; const seen = new Set();
        for (const id of ORDER) for (const k in (LV[id].links || {})) { const to = LV[id].links[k].to, key = [id, to].sort().join('|'); if (!pos[to] || seen.has(key)) continue; seen.add(key); d += `M${pos[id][0]} ${pos[id][1]}L${pos[to][0]} ${pos[to][1]}`; }
        g.insertAdjacentHTML('afterbegin', `<svg class="roads" aria-hidden="true"><path d="${d}" stroke="#6b4a2b" stroke-width="2" stroke-dasharray="3 5" fill="none" opacity=".55"/></svg>`); });
      $('gGrid').querySelectorAll('.sh').forEach(b => b.addEventListener('click', () => showSheet(b.dataset.id)));
      const extra = Object.keys(LV).filter(id => LV[id].card);
      $('gExtra').innerHTML = extra.map(id => `<button class="card" data-id="${id}"><b>${esc(LV[id].name)}</b><span>${esc(LV[id].sub || '')}</span></button>`).join('') +
        `<button class="card" data-act="table"><b>The map table</b><span>Build your own levels</span></button>`;
      $('gExtra').querySelectorAll('[data-id]').forEach(b => b.addEventListener('click', () => showSheet(b.dataset.id)));
      $('gExtra').querySelector('[data-act=table]').addEventListener('click', () => go(G.builder));
      $('gAtlasBar').innerHTML = (isTitleUp() ? '' : `<button class="gBtn ghost" id="gAtTitle">Title</button>`) + `<button class="gBtn ghost" id="gAtOpts">Options</button>`;
      $('gAtTitle')?.addEventListener('click', () => { open(atlas, false); go(LV[G.title].file + '#title'); });
      $('gAtOpts').addEventListener('click', () => { drawOpts(); open(opts); });
    }
    function showSheet(id) {
      const L = LV[id], img = G.sheets && G.sheets[id], j = L.journey, fut = !L.file;
      const chests = SV.chests[id], rows = fut ? [] : [
        ['Survey pins', `${pinsOf(id)} of 3`], ['Map fragment', j && J.has('fragment.' + j) ? 'found' : '–'],
        ["Teacher's clue", j && J.has('clue.' + j) ? 'found' : '–'], ['Chests', chests ? `${chests[0]} of ${chests[1]}` : '–']];
      const here = id === CUR && !isTitleUp();
      sheet.firstElementChild.innerHTML = `<div class="big${!fut && !SV.visited[id] ? ' fog' : ''}">${img && !fut ? `<img src="${img}" alt="${esc(L.name)}, drawn as a map">` : ''}${fut ? '' : blots(id)}</div>
        <h3 class="fell">${esc(L.name)}</h3><div class="s2">${esc(fut ? 'Not surveyed yet. This sheet is still to come.' : (L.sub || ''))}</div>
        ${rows.length ? `<ul>${rows.map(([a, b]) => `<li>${a}: <b>${b}</b></li>`).join('')}</ul>` : ''}
        <div class="acts"><button class="gBtn ghost" data-a="back" style="background:#3b27161f;color:var(--ink)">Back</button>${fut ? '' : `<button class="gBtn pri" data-a="go">${here ? 'Stay here' : SV.visited[id] ? 'Travel' : 'Travel there'}</button>`}</div>`;
      sheet.querySelector('[data-a=back]').addEventListener('click', () => open(sheet, false));
      sheet.querySelector('[data-a=go]')?.addEventListener('click', () => { open(sheet, false); if (here) { open(atlas, false); return; } open(atlas, false); travelTo(id, null); });
      open(sheet); SND('map_pin');
    }

    /* ---- going places ---- */
    function go(href) { SV.at = SV.at || CUR; save(); location.href = href; }
    function travelTo(to, arrive) {
      const L = LV[to]; SV.at = to; save(); SND('map_draw');
      const a = LV[CUR].grid || [3, 1], b = L.grid || [3, 1], P = g => [60 + g[1] * 120, 40 + g[0] * 100];
      const [x0, y0] = P(a), [x1, y1] = P(b), mx = (x0 + x1) / 2 + (y1 - y0) * .25, my = (y0 + y1) / 2 - (x1 - x0) * .25;
      const dots = ORDER.map(id => { const [x, y] = P(LV[id].grid), im = LV[id].file && G.sheets && G.sheets[id];
        return `<rect x="${x - 40}" y="${y - 40}" width="80" height="80" rx="2" fill="${LV[id].file ? '#f4e8cc' : '#e4d1a8'}" stroke="#6b4a2b55"/>` +
          (im ? `<image href="${im}" x="${x - 36}" y="${y - 36}" width="72" height="72" opacity="${id === to || id === CUR ? 1 : .45}" preserveAspectRatio="xMidYMid meet"/>` : ''); }).join('');
      travel.innerHTML = `<div><div class="from">${isTitleUp() ? 'Setting out' : 'Leaving ' + esc(LV[CUR].name)}</div>
        <svg class="route" viewBox="0 0 360 400" aria-hidden="true">${dots}<path class="ink" id="gRoute" d="M${x0} ${y0}Q${mx} ${my} ${x1} ${y1}"/><circle cx="${x1}" cy="${y1}" r="7" fill="#c4922e" stroke="#3b2716" stroke-width="2"/></svg>
        <div class="to fell">${esc(L.name)}</div></div>`;
      open(travel); const p = $('gRoute'), len = p.getTotalLength(); p.style.strokeDasharray = len; p.style.strokeDashoffset = len;
      p.animate([{ strokeDashoffset: len }, { strokeDashoffset: 0 }], { duration: 1400, easing: 'ease-in-out', fill: 'forwards' });
      requestAnimationFrame(() => travel.classList.add('go'));
      setTimeout(() => { location.href = L.file + (arrive ? '#from-' + arrive : '#play'); }, 2300);
    }
    // a road out of this level: where it goes, or why Pip can't go yet
    function leave(side) {
      const k = (ME.links || {})[side]; if (!k) return false;
      if (k.needs && !J.has(k.needs)) return k.shut || 'The way is shut.';
      const to = LV[k.to]; if (!to || !to.file) return `The road to ${to ? to.name : 'there'} isn't on any map yet.`;
      setTimeout(() => travelTo(k.to, k.arrive || null), 250); return true;
    }

    /* ---- options ---- */
    function drawOpts() {
      const S = typeof SOUND !== 'undefined' && SOUND.on ? SOUND : null, lv = S ? S.level() : 0;
      opts.firstElementChild.innerHTML = `<h3 class="fell">Options</h3>
        ${S ? `<div class="opt"><span>Music</span><div class="seg">${[0, 1, 2, 3, 4, 5, 6].map(n => `<button data-m="${n}" class="${n === lv ? 'on' : ''}" aria-label="${n ? 'Music ' + n : 'Music off'}">${n || 'Off'}</button>`).join('')}</div></div>
        <div class="opt"><span>Sound effects</span><div class="seg"><button data-s="1" class="${SV.opt.sfx ? 'on' : ''}">On</button><button data-s="0" class="${SV.opt.sfx ? '' : 'on'}">Off</button></div></div>` : ''}
        <div class="opt"><span>Show the numbers</span><div class="seg"><button data-n="1" class="${SV.opt.numbers ? 'on' : ''}">On</button><button data-n="0" class="${SV.opt.numbers ? '' : 'on'}">Off</button></div></div>
        <div class="bar"><button class="gBtn" data-a="done">Done</button><button class="gBtn ghost" data-a="new" style="background:#9a2a1a;color:#fff">New journey…</button></div>`;
      opts.querySelectorAll('[data-m]').forEach(b => b.addEventListener('click', () => { S.unlock(); S.setLevel(+b.dataset.m); drawOpts(); }));
      opts.querySelectorAll('[data-s]').forEach(b => b.addEventListener('click', () => { SV.opt.sfx = b.dataset.s === '1'; save(); applyOpts(); drawOpts(); }));
      opts.querySelectorAll('[data-n]').forEach(b => b.addEventListener('click', () => { SV.opt.numbers = b.dataset.n === '1'; save(); applyOpts(); drawOpts(); }));
      opts.querySelector('[data-a=done]').addEventListener('click', () => open(opts, false));
      opts.querySelector('[data-a=new]').addEventListener('click', () => { open(opts, false); askNew(); });
    }
    function applyOpts() { $('stats').style.display = SV.opt.numbers ? 'block' : 'none';
      if (typeof SOUND !== 'undefined' && SOUND.on) SOUND.api.sfxGain(SV.opt.sfx ? 1 : 0); }
    function askNew() {
      ask.firstElementChild.innerHTML = `<h3 class="fell">A new journey?</h3><p>The Atlas is wiped clean: every pin, item, chest and clue is forgotten, and Pip begins again at the first lesson.</p>
        <div class="bar"><button class="gBtn" data-a="no">Keep my journey</button><button class="gBtn pri" data-a="yes" style="background:#9a2a1a">Start again</button></div>`;
      ask.querySelector('[data-a=no]').addEventListener('click', () => open(ask, false));
      ask.querySelector('[data-a=yes]').addEventListener('click', () => { try { localStorage.removeItem('pip.journey.v1'); localStorage.removeItem(KEY); } catch (e) {}
        J.reset?.(); SV = { visited: {}, chests: {}, opt: SV.opt, at: G.first }; save(); open(ask, false); travelTo(G.first, null); });
      open(ask);
    }

    /* ---- arriving in a level ---- */
    if (!isTitle) { SV.visited[CUR] = true; SV.at = CUR; save(); }
    const arrive = (location.hash.match(/^#from-([nsew])$/) || [])[1];
    if (arrive) { const W = game.world, e = (W.exits || []).find(x => x.side === arrive);
      if (e) { const [sw, sd] = W.size, m = e.at + e.w / 2, IN = 6, x = arrive === 'e' ? sw - IN : arrive === 'w' ? IN : m, z = arrive === 's' ? sd - IN : arrive === 'n' ? IN : m;
        const face = { e: -Math.PI / 2, w: Math.PI / 2, n: 0, s: Math.PI }[arrive];
        if (!W.wetAt(x, z)) { const p = W.pip; p.position.set(x, 0, z); p.rotation.y = face; W.py = W.surfAt(x, z); p.position.y = W.py; W.camPos.copy(p.position); W.exitCool = 2.5; game.cam.yaw = face + Math.PI; } } }
    function nameCard() { card.innerHTML = `<b>${esc(ME.name)}</b>${ME.sub ? `<span>${esc(ME.sub)}</span>` : ''}`; card.classList.add('on'); setTimeout(() => card.classList.remove('on'), 2800); }
    // the best chest count for this level, kept for the Atlas
    setInterval(() => { const W = game.world; if (!W || !W.chests) return; const got = W.chests.filter(c => c.opened).length, tot = W.chests.length, old = SV.chests[CUR];
      if (!old || got > old[0] || tot !== old[1]) { SV.chests[CUR] = [Math.max(got, old && old[1] === tot ? old[0] : 0), tot]; save(); } }, 2000);

    /* ---- the title: Windmill Rise, live ---- */
    let titleUp = false, TITLE_SPOT = null; function isTitleUp() { return titleUp; }
    if (isTitle) {
      titleUp = true; document.body.classList.add('gTitle');
      const W = game.world; let spot, lk;
      // where Pip stands, where the camera swings round him (r metres out, h up, a0 the middle of its sway) and what it looks at
      const place = o => { spot = Object.assign({ x: W.start.x, z: W.start.z, look: [W.start.x, 0, W.start.z - 20], r: 10, h: 3, a0: 0, sway: .35 }, o);
        const p = W.pip; p.position.set(spot.x, 0, spot.z); p.rotation.y = spot.face ?? spot.a0; W.py = W.surfAt(spot.x, spot.z); p.position.y = W.py; W.camPos.copy(p.position);
        lk = new THREE.Vector3(spot.look[0], spot.look[1] || W.surfAt(spot.look[0], spot.look[2]) + 8, spot.look[2]); };
      place(G.titleSpot); TITLE_SPOT = place;
      const base = game.renderer.render.bind(game.renderer); let t0 = performance.now();
      game.renderer.render = (s, c) => { if (titleUp) { const t = (performance.now() - t0) / 1000, a = spot.a0 + Math.sin(t * .09) * spot.sway;   // a slow sway, about a minute each way
          const P = game.world.pip.position; const cx = P.x + Math.sin(a) * spot.r, cz = P.z + Math.cos(a) * spot.r; c.position.set(cx, Math.max(P.y + spot.h, game.world.surfAt(cx, cz) + 1.2), cz); c.lookAt(lk); c.updateProjectionMatrix();
          const fn = s.fog.near, ff = s.fog.far; s.fog.near = 60; s.fog.far = 340; base(s, c); s.fog.near = fn; s.fog.far = ff; } else base(s, c); };
      const tl = layer('gTitle', 'on', `<div id="gLogo"><b>Pip</b><span>the Cartographer</span></div><div id="gTap">Tap to start</div>
        <div id="gMenu"></div><button id="gCog" aria-label="Options">${ICON_COG}</button>`);
      const cont = SV.at && LV[SV.at] && LV[SV.at].file ? SV.at : null;
      $('gMenu').innerHTML = (cont ? `<button class="gBtn pri" data-a="cont">Continue<small>${esc(LV[cont].name)}</small></button>` : '') +
        `<button class="gBtn${cont ? '' : ' pri'}" data-a="new">${cont ? 'New journey' : 'Begin the journey'}</button><div class="row"><button class="gBtn" data-a="atlas">Atlas</button><button class="gBtn" data-a="table">Map table</button></div>`;
      const ready = () => { if (tl.classList.contains('ready')) return; tl.classList.add('ready'); if (typeof SOUND !== 'undefined') SOUND.unlock(); };
      tl.addEventListener('pointerdown', e => { if (!tl.classList.contains('ready')) { e.preventDefault(); ready(); } });
      document.addEventListener('keydown', e => { if (titleUp && (e.key === 'Enter' || e.key === ' ')) ready(); }, true);
      const close = () => { SV.visited[CUR] = true; SV.at = CUR; save(); titleUp = false; tl.classList.remove('on'); document.body.classList.remove('gTitle'); game.resetCam?.(); nameCard(); };
      $('gMenu').addEventListener('click', e => { const a = e.target.closest('[data-a]')?.dataset.a; if (!a) return;
        if (a === 'cont') { if (cont === CUR) { SV.at = CUR; save(); close(); } else travelTo(cont, null); }
        if (a === 'new') { if (cont || Object.keys(SV.visited).length > 1) askNew(); else { SV.at = G.first; save(); travelTo(G.first, null); } }
        if (a === 'atlas') { drawAtlas(); open(atlas); }
        if (a === 'table') go(G.builder); });
      $('gCog').addEventListener('click', () => { drawOpts(); open(opts); });
    } else setTimeout(nameCard, 600);
    applyOpts();

    /* ---- the level as an Atlas sheet (game/build.py --sheets draws every level with this) ---- */
    function inkSheet(maxPx = 300) {
      const W = game.world, [SW, SD] = W.size, s = Math.max(SW, SD) / maxPx, w = Math.round(SW / s), h = Math.round(SD / s);
      const H = new Float32Array(w * h), WT = new Uint8Array(w * h), GK = new Array(w * h);
      for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) { const x = (i + .5) * s, z = (j + .5) * s, k = j * w + i; WT[k] = W.wetAt(x, z) ? 1 : 0; H[k] = W.surfAt(x, z); GK[k] = W.groundAt ? W.groundAt(x, z) : 'grass'; }
      const c = document.createElement('canvas'); c.width = w; c.height = h; const g = c.getContext('2d'), img = g.createImageData(w, h), d = img.data, r = rnd(hashS(W.id || 'x'));
      const at = (i, j) => H[Math.max(0, Math.min(h - 1, j)) * w + Math.max(0, Math.min(w - 1, i))];
      const mix = (a, b, t) => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t];
      const PAPER = [238, 224, 190], INK = [52, 34, 18], SEPIA = [140, 104, 62], WASH = [152, 182, 176], RIP = [72, 104, 108], SANDW = [232, 206, 146], WOOD = [122, 86, 50];
      const L = [-.55, .62, -.55];   // the light, from the north-west and above
      for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) {
        const k = j * w + i, hh = H[k]; let col = PAPER.slice(); const n = (r() - .5) * 10; col = col.map(v => v + n);
        if (WT[k]) { col = mix(col, WASH, .58); if ((j % 4 === 0) && ((i + (j >> 2) * 3) % 9 < 4)) col = mix(col, RIP, .45); }
        else {
          if (GK[k] === 'sand') col = mix(col, SANDW, .45); else if (GK[k] === 'wood') col = mix(col, WOOD, .7); else if (GK[k] === 'stone') col = mix(col, [176, 160, 132], .4);
          const dx = (at(i + 1, j) - at(i - 1, j)) / (2 * s), dz = (at(i, j + 1) - at(i, j - 1)) / (2 * s), nl = Math.hypot(dx, 1, dz), lit = (-dx * L[0] + L[1] - dz * L[2]) / nl;
          col = mix(col, SEPIA, Math.max(0, Math.min(.55, (.9 - lit) * .55)));
          const c0 = Math.floor(hh / 3); if (Math.floor(at(i + 1, j) / 3) !== c0 || Math.floor(at(i, j + 1) / 3) !== c0) col = mix(col, INK, .32);
          const drop = Math.max(Math.abs(at(i + 1, j) - hh), Math.abs(at(i - 1, j) - hh), Math.abs(at(i, j + 1) - hh), Math.abs(at(i, j - 1) - hh));
          if (drop > 1.8 * Math.max(1, s)) col = mix(col, INK, .85);
        }
        const wN = j > 0 ? WT[k - w] : WT[k], wW = i > 0 ? WT[k - 1] : WT[k]; if (wN !== WT[k] || wW !== WT[k]) col = mix(col, [44, 64, 70], .8);   // the shoreline
        d[k * 4] = col[0]; d[k * 4 + 1] = col[1]; d[k * 4 + 2] = col[2]; d[k * 4 + 3] = 255; }
      g.putImageData(img, 0, 0);
      // the survey pins: brass rings with a dot, as on a surveyor's sheet
      for (const p of FINDS.pins) { const x = p.x / s, y = p.z / s; g.beginPath(); g.arc(x, y, 4.5, 0, Math.PI * 2); g.fillStyle = '#c4922e'; g.fill(); g.lineWidth = 1.6; g.strokeStyle = '#3b2716'; g.stroke(); g.beginPath(); g.arc(x, y, 1.3, 0, Math.PI * 2); g.fillStyle = '#3b2716'; g.fill(); }
      // the roads out: a little arrow at each exit
      g.fillStyle = '#3b2716';
      for (const e of W.exits || []) { const m = (e.at + e.w / 2) / s, [x, y, a] = e.side === 'n' ? [m, 5, -Math.PI / 2] : e.side === 's' ? [m, h - 5, Math.PI / 2] : e.side === 'w' ? [5, m, Math.PI] : [w - 5, m, 0];
        g.save(); g.translate(x, y); g.rotate(a); g.beginPath(); g.moveTo(5, 0); g.lineTo(-4, -5); g.lineTo(-4, 5); g.closePath(); g.fill(); g.restore(); }
      g.strokeStyle = '#3b2716'; g.lineWidth = 2; g.strokeRect(1, 1, w - 2, h - 2); g.lineWidth = 1; g.strokeRect(4.5, 4.5, w - 9, h - 9);
      return c.toDataURL('image/png');
    }
    window.GAMEUI = { leave, inkSheet, travelTo, save: () => SV, atlas: () => { drawAtlas(); open(atlas); }, title: () => titleUp, titleSpot: o => TITLE_SPOT && TITLE_SPOT(o) };
  }
}
