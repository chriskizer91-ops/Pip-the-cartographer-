/* ======================= levels/game.js =======================
   The game around the levels. Only in the full game (game/build.py sets window.__GAME); a level built alone has none.
   - The title: Windmill Rise itself, live, the camera drifting round Pip on the windmill hill; "Tap to start", then
     Continue · New journey · Atlas · Map table, and the options cog.
   - The Atlas: Pip's parchment world map, ten sheets in the world's layout, each the real level drawn in ink. A sheet
     not yet surveyed is blotted: one blot for each survey pin still to plant. Every pin, the map fragment and the
     teacher's clue earn the gold seal. Tap a sheet for its card and Travel.
   - Roads: walking out of a level's exit draws the route on the Atlas and opens the next level, Pip arriving at the
     matching edge (`#from-e`: he came in by the east edge). A road to a level not built yet says so.
   - In every level: one round map button top right (the Atlas, options, the title); the level's name on arrival.
   - Options: the picture, the camera, the goal pointer, music, sound effects, the numbers (triangles, draws, fps);
     kept in 'pip.game.v1' and put to work as each page opens.
   - The save: where Pip is, the levels visited and the best chests found, in 'pip.game.v1'; the journey's own flags
     (items, pins, fragments, clues) stay in shared/journey.js. New journey wipes both.
   GAMEUI.inkSheet() draws the level being played as an Atlas sheet (shared/hud.js); game/build.py --sheets uses it for every level. */
{
  const G = window.__GAME;
  if (G) {
    const $ = id => document.getElementById(id), T = window.LEVEL_TEST, game = T.game, CUR = G.cur, LV = G.levels, ME = LV[CUR];
    const SND = (n, o) => { if (typeof SOUND !== 'undefined') SOUND.ev(n, o); };
    const esc = s => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);
    /* ---- the save ---- */
    const KEY = 'pip.game.v1';
    let SV = {}; try { SV = JSON.parse(localStorage.getItem(KEY) || '{}') || {}; } catch (e) { SV = {}; }
    SV.visited = SV.visited || {}; SV.chests = SV.chests || {}; SV.opt = Object.assign({ numbers: false, sfx: true, picture: 'auto', cam: 'follow', pointer: true }, SV.opt || {});
    const save = () => { try { localStorage.setItem(KEY, JSON.stringify(SV)); } catch (e) {} };
    const jid = id => LV[id] && LV[id].journey;
    const pinsOf = id => (jid(id) ? J.get('pins.' + jid(id)) || 0 : 0);
    const sealed = id => jid(id) && pinsOf(id) >= 3 && J.has('fragment.' + jid(id)) && J.has('clue.' + jid(id));
    let titleUp = false, gone = false;   // the title is showing; this page is on its way out
    const isTitle = G.title === CUR && !/^#(play|back|from-)/.test(location.hash);

    /* ---- the look: parchment and ink, the game's Fredoka buttons, IM Fell for names ---- */
    const css = document.createElement('style'); css.textContent = `
      :root{--seal:#d9a628}
      #stats{display:${SV.opt.numbers ? 'block' : 'none'}}
      .gRound{position:fixed;right:calc(12px + var(--sr));top:calc(12px + var(--st));width:56px;height:56px;padding:0;background:none;z-index:5;filter:drop-shadow(0 3px 3px #1b120866)}
      .gRound svg{position:absolute;inset:0;width:100%;height:100%}.gRound svg.ic{inset:22%;width:56%;height:56%}.gRound:active{transform:scale(.92)}
      body.still #gMap,body.gTitle #stats,body.gTitle #gMap,body.gTitle .pip-stick{display:none!important}
      .gLayer{position:fixed;inset:0;z-index:20;display:none}.gLayer.on{display:block}
      .paper{background:radial-gradient(120% 90% at 50% 40%,var(--paper) 55%,var(--paper2) 100%);color:var(--ink);font-family:Fredoka,ui-rounded,system-ui,sans-serif}
      .paper::before{content:'';position:absolute;inset:0;pointer-events:none;opacity:.35;background-image:radial-gradient(#7a5a3322 1px,transparent 1.4px);background-size:7px 7px}
      .fell{font-family:'IM Fell English SC',Georgia,serif;font-weight:400}
      .gBtn{display:block;width:100%;min-height:56px;color:var(--ink);font-size:20px;font-weight:600;line-height:1.1;padding:4px 22px;background:linear-gradient(172deg,#fbf1d6 50%,#ead7ab 50.5%);clip-path:polygon(11px 0,calc(100% - 11px) 0,100% 50%,calc(100% - 11px) 100%,11px 100%,0 50%)}
      .gBtn.pri{background:linear-gradient(172deg,#ef8630 50%,#d9621a 50.5%);color:#fff8ea;text-shadow:0 1px 0 #7a2f08}.gBtn.ghost{background:linear-gradient(172deg,#46311d 50%,#35240f 50.5%);color:#f8ecce}.gBtn.red{background:linear-gradient(172deg,#b23a28 50%,#952a1b 50.5%);color:#fff3e2}
      .gBtn:active{transform:translateY(2px)}.gBtn:focus-visible{outline:3px solid #2f9c8c;outline-offset:-4px}
      .gBtn small{display:block;font-size:15px;font-weight:500;opacity:.95;margin-top:2px}
      .gx{position:fixed;top:calc(12px + var(--st));right:calc(12px + var(--sr));width:56px;height:56px;padding:0;background:none;z-index:3;filter:drop-shadow(0 2px 2px #1b120855)}.gx svg{position:absolute;inset:0;width:100%;height:100%}
      /* the title */
      #gTitle{z-index:15;background:linear-gradient(#0000 40%,#1b241766 100%)}
      #gLogo{position:absolute;left:0;right:0;top:calc(9vh + var(--st));text-align:center;pointer-events:none}
      #gLogo b{display:block;font:400 clamp(84px,25vw,150px)/.9 'IM Fell English SC',Georgia,serif;color:#fff4e2;letter-spacing:.04em;text-shadow:0 3px 0 #6b3a14,0 6px 0 #3b2716,0 10px 22px #0007}
      #gLogo span{display:inline-block;margin-top:10px;padding:6px 22px 8px;font:400 clamp(22px,6.4vw,34px)/1 'IM Fell English SC',Georgia,serif;color:var(--ink);background:var(--paper);border-radius:4px;box-shadow:0 4px 0 #3b271655,0 8px 18px #0005;transform:rotate(-1.5deg)}
      #gTap{position:absolute;left:0;right:0;bottom:calc(16vh + var(--sb));text-align:center;font-size:23px;font-weight:600;color:#fff8ec;text-shadow:0 2px 6px #000a;animation:gPulse 1.6s ease-in-out infinite}
      @keyframes gPulse{50%{opacity:.35}}
      #gMenu{position:absolute;left:50%;bottom:calc(5vh + var(--sb));transform:translateX(-50%);width:min(86vw,360px);display:none;flex-direction:column;gap:12px;filter:drop-shadow(0 3px 0 #2f1d10aa) drop-shadow(0 6px 8px #1b120855)}
      #gMenu .row{display:flex;gap:12px}#gMenu .row .gBtn{flex:1}
      #gTitle.ready #gTap{display:none}#gTitle.ready #gMenu{display:flex}
      #gCog{display:none}#gTitle.ready #gCog{display:block}
      @media (max-height:520px){#gLogo{right:46%;top:16vh}#gMenu{left:auto;right:calc(5vw + var(--sr));transform:none;width:min(40vw,360px);bottom:50%;transform:translateY(50%)}#gTap{left:54%}}
      /* the Atlas */
      #gAtlas{overflow-y:auto;-webkit-overflow-scrolling:touch}
      #gAtlas .in{position:relative;max-width:560px;margin:0 auto;padding:calc(16px + var(--st)) 14px calc(28px + var(--sb))}
      #gAtlas h2{margin:4px 0 2px;font-size:34px;text-align:center}
      #gAtlas .sub{text-align:center;font-size:17px;color:var(--ink2);margin-bottom:14px}
      #gGrid{position:relative;display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px}
      #gGrid svg.roads{position:absolute;inset:0;width:100%;height:100%;pointer-events:none;overflow:visible}
      .sh{position:relative;aspect-ratio:1/1.08;border:0;padding:0;background:none;color:var(--ink);text-align:center;font:inherit}
      .sh .pg{position:absolute;inset:0 0 26% 0;background:#f4e8cc;border-radius:3px;box-shadow:0 2px 0 #3b271633,0 3px 10px #3b271630;overflow:hidden;transform:rotate(var(--r,0deg))}
      .sh .pg img{position:absolute;inset:6%;width:88%;height:88%;object-fit:contain}
      .sh .pg svg.blot{position:absolute;inset:0;width:100%;height:100%}
      .sh .nm{position:absolute;left:-4px;right:-4px;top:calc(74% + 5px);font-size:17px;line-height:1}
      .sh .pins{position:absolute;left:0;right:0;bottom:0;display:flex;gap:4px;justify-content:center}
      .sh .pins i{width:11px;height:11px;border-radius:50%;border:1.5px solid var(--ink2)}.sh .pins i.on{background:var(--brass);border-color:#7a5a16}
      .sh .seal{position:absolute;right:-4px;top:-6px;width:34px;height:34px}
      .sh .here{position:absolute;left:50%;top:-13px;transform:translateX(-50%);background:#c2540f;color:#fff;font-size:15px;line-height:1.1;font-weight:600;padding:4px 11px 5px;clip-path:polygon(6px 0,calc(100% - 6px) 0,100% 50%,calc(100% - 6px) 100%,6px 100%,0 50%);white-space:nowrap;z-index:1}
      .pg.fog img,.big.fog img{opacity:.38;filter:sepia(.6)}
      .sh.future .pg{background:repeating-linear-gradient(-45deg,#ead9b4 0 6px,#e4d1a8 6px 12px)}
      .sh.future .nm{color:var(--ink2)}
      .sh .q{position:absolute;inset:0;display:grid;place-items:center;font:400 40px 'IM Fell English SC',Georgia,serif;color:#3b271655}
      #gExtra{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;margin-top:22px}
      #gExtra .card{border:2px dashed #6b4a2b66;border-radius:10px;padding:12px;background:#f6ebd3;text-align:left;color:var(--ink);font:inherit}
      #gExtra .card b{display:block;font:400 22px 'IM Fell English SC',Georgia,serif}#gExtra .card span{font-size:16px;color:var(--ink2)}
      #gAtlasBar{display:flex;gap:10px;margin-top:20px}#gAtlasBar .gBtn{flex:1;font-size:18px}
      @media (orientation:landscape) and (min-width:760px){#gAtlas .in{max-width:930px;display:grid;grid-template-columns:minmax(0,1fr) minmax(0,340px);column-gap:44px;align-content:start}#gAtlas h2,#gAtlas .sub{grid-column:2;text-align:left}#gAtlas{overflow:hidden}#gAtlas .in{padding-top:0;padding-bottom:0}#gAtlas h2{font-size:clamp(33px,3.4vw,44px);line-height:1;margin-top:clamp(16px,9vh,80px)}#gGrid{grid-column:1;grid-row:1/9;align-content:start;max-width:max(420px,calc((100vh - 60px)*.72));width:100%;margin:0 0 0 auto;padding:22px 6px 26px;max-height:100vh;overflow-y:auto;scrollbar-width:none}#gExtra{grid-column:2;grid-template-columns:1fr;gap:10px;margin-top:0}#gAtlasBar{grid-column:2;margin-top:14px}}
      /* a sheet's card */
      #gSheet{background:#1b241799}
      #gSheet .card{position:absolute;left:50%;bottom:0;transform:translateX(-50%);width:min(100%,520px);border-radius:18px 18px 0 0;padding:18px 18px calc(18px + var(--sb))}
      #gSheet .big{position:relative;margin:0 auto 10px;width:min(68vw,300px);aspect-ratio:1;background:#f4e8cc;border-radius:4px;box-shadow:0 3px 12px #3b271640;overflow:hidden}
      #gSheet .big img{position:absolute;inset:4%;width:92%;height:92%;object-fit:contain}#gSheet .big svg{position:absolute;inset:0;width:100%;height:100%}
      #gSheet h3{margin:0;text-align:center;font-size:30px}#gSheet .s2{text-align:center;color:var(--ink2);font-size:17px;margin-bottom:10px}
      #gSheet ul{list-style:none;padding:0;margin:0 0 14px;display:grid;grid-template-columns:1fr 1fr;gap:4px 12px;font-size:17px}
      #gSheet li b{font-weight:600}#gSheet .acts{display:flex;gap:10px}#gSheet .acts .gBtn{flex:1}
      @media (max-height:560px){#gSheet .card{width:min(100%,780px);display:grid;grid-template-columns:auto 1fr;grid-template-rows:auto auto 1fr auto;column-gap:24px;align-items:start}#gSheet .big{grid-row:1/5;width:min(74vh,300px);margin:0}#gSheet .acts{align-self:end}}
      /* travelling */
      #gTravel{display:none;place-items:center}#gTravel.on{display:grid}
      #gTravel .route{width:min(80vw,380px);aspect-ratio:1}
      #gTravel .to{font-size:clamp(34px,10vw,52px);text-align:center;opacity:0;transition:opacity .8s .9s}#gTravel.go .to{opacity:1}
      #gTravel .from{text-align:center;color:var(--ink2);font-size:18px;margin-bottom:6px}
      #gTravel path.ink{stroke:var(--ink);stroke-width:3;fill:none;stroke-linecap:round;stroke-dasharray:6 7}
      /* options and asking */
      #gOpts,#gAsk{background:#1b120899}
      #gOpts .card,#gAsk .card{position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);width:min(94vw,430px);max-height:calc(100% - 20px);background:none;padding:22px 20px 20px;display:flex;flex-direction:column}
      #gOpts .card.paper::before,#gAsk .card.paper::before{z-index:-1;opacity:1;background:var(--sheet);clip-path:var(--torn);inset:0;background-size:auto}
      #gAsk .card{padding:26px 26px 24px}
      #gOpts h3,#gAsk h3{margin:0 0 6px;font-size:32px;line-height:1;text-align:center}
      #gOpts .rows{overflow-y:auto;overscroll-behavior:contain;margin:0 -6px;padding:0 6px}
      .opt{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:2px 10px;padding:7px 0;border-bottom:1.5px solid #3b271622;font-size:18px;font-weight:500}.opt:last-child{border:0}
      .opt .seg{display:flex;gap:5px;flex-wrap:wrap}.opt.wide .seg{width:100%}.opt.wide .seg button{flex:1 1 0}
      .opt .seg button{min-width:58px;min-height:48px;padding:2px 10px;background:#fdf5e0;color:var(--ink);font-size:17px;clip-path:polygon(7px 0,calc(100% - 7px) 0,100% 50%,calc(100% - 7px) 100%,7px 100%,0 50%)}
      .opt.wide .seg button{min-width:0}
      .opt .seg button.on{background:linear-gradient(172deg,#46311d 50%,#35240f 50.5%);color:#fbeecb}.opt .seg button:focus-visible{outline:3px solid #2f9c8c;outline-offset:-4px}
      .vol{display:flex;align-items:center;gap:6px}.vol button{min-width:48px;min-height:48px}.vol .bars{display:flex;align-items:flex-end;gap:4px;height:30px;width:92px;justify-content:center}.vol .bars i{width:11px;background:#d9c495;clip-path:polygon(0 3px,100% 0,100% 100%,0 100%)}.vol .bars i.on{background:#d9621a}
      #gOpts .bar,#gAsk .bar{display:flex;gap:10px;margin-top:12px;flex:none}#gAsk .bar{flex-direction:column}#gOpts .bar .gBtn{font-size:18px;padding:4px 12px}
      @media (max-height:520px){#gOpts .card{width:min(96vw,760px)}#gOpts .rows{display:grid;grid-template-columns:1fr 1fr;column-gap:26px;align-content:start}.opt.wide{grid-column:1/3;display:grid;grid-template-columns:auto 1fr;gap:20px}.opt{padding:5px 0}#gOpts h3{font-size:27px}#gAsk .card{width:min(94vw,560px)}#gAsk .bar{flex-direction:row}}
      #gAsk p{margin:0 0 6px;text-align:center;font-size:18px;line-height:1.35}
      /* the level's name on arrival */
      #gCard{position:fixed;left:0;right:0;top:24vh;text-align:center;pointer-events:none;z-index:4;opacity:0;transition:opacity 1s}
      #gCard.on{opacity:1}#gCard b{display:block;font:400 clamp(40px,12vw,66px)/1 'IM Fell English SC',Georgia,serif;color:#fff4e2;text-shadow:0 3px 0 #3b2716,0 6px 16px #000a}
      #gCard span{display:inline-block;margin-top:8px;font-size:18px;color:var(--ink);background:var(--paper);padding:4px 18px 5px;clip-path:polygon(8px 0,calc(100% - 8px) 0,100% 50%,calc(100% - 8px) 100%,8px 100%,0 50%)}
      @media (prefers-reduced-motion:reduce){#gTap{animation:none}#gTravel .to,#gCard{transition:none}}`;
    document.head.append(css);

    /* ---- pictures drawn in code: the map icon, the cog, a blot, the seal ---- */
    const BTN = (id, ic, label) => `<button id="${id}" class="gRound" aria-label="${label}">${HUD.seal('paper')}${HUD.icon(ic)}</button>`;
    const CLOSE = `${HUD.seal('paper')}<svg viewBox="0 0 48 48" aria-hidden="true"><path d="M17 17l14 14M31 17L17 31" stroke="#2f1d10" stroke-width="4.5" stroke-linecap="round"/></svg>`;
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
    document.body.insertAdjacentHTML('beforeend', BTN('gMap', 'map', 'The Atlas and options')); const mapBtn = $('gMap');
    const card = document.createElement('div'); card.id = 'gCard'; card.setAttribute('aria-live', 'polite'); document.body.append(card);
    const atlas = layer('gAtlas', 'paper', `<button class="gx" aria-label="Close the Atlas">${CLOSE}</button><div class="in"><h2 class="fell">The Great Atlas</h2><div class="sub" id="gAtSub"></div><div id="gGrid"></div><div id="gExtra"></div><div id="gAtlasBar"></div></div>`);
    const sheet = layer('gSheet', '', `<div class="card paper"></div>`);
    const travel = layer('gTravel', 'paper', '');
    const opts = layer('gOpts', '', `<div class="card paper" style="--sheet:${HUD.PAPER};--torn:${HUD.torn(61, 18, 26, 5)};filter:drop-shadow(0 6px 10px #1b120888)"></div>`);
    const ask = layer('gAsk', '', `<div class="card paper" style="--sheet:${HUD.PAPER};--torn:${HUD.torn(67, 18, 14, 5)};filter:drop-shadow(0 6px 10px #1b120888)"></div>`);
    const open = (el, on = true) => { el.classList.toggle('on', on); paused(); };
    const paused = () => { const any = [atlas, sheet, opts, ask, travel].some(e => e.classList.contains('on')); HUD.hold('game', any || titleUp); };   // Pip stands still and foes wait while a parchment is open
    mapBtn.addEventListener('click', () => { mapBtn.blur(); if (HUD.busy()) return; drawAtlas(); open(atlas); SND('map_open'); });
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
      requestAnimationFrame(() => { const g = $('gGrid'); (g.querySelector('.here')?.parentElement || g.querySelector('[data-id=windmill-rise]')).scrollIntoView({ block: 'center' });
        const gr = g.getBoundingClientRect(), pos = {};
        g.querySelectorAll('.sh').forEach(b => { const r = b.querySelector('.pg').getBoundingClientRect(); pos[b.dataset.id] = [r.left - gr.left + r.width / 2, r.top - gr.top + g.scrollTop + r.height / 2]; });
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
      if (SKYRACE.card(id)) rows.push(['Sky race', SKYRACE.card(id)]);
      const here = id === CUR && !isTitleUp();
      sheet.firstElementChild.innerHTML = `<div class="big${!fut && !SV.visited[id] ? ' fog' : ''}">${img && !fut ? `<img src="${img}" alt="${esc(L.name)}, drawn as a map">` : ''}${fut ? '' : blots(id)}</div>
        <h3 class="fell">${esc(L.name)}</h3><div class="s2">${esc(fut ? 'Not surveyed yet. This sheet is still to come.' : (L.sub || ''))}</div>
        ${rows.length ? `<ul>${rows.map(([a, b]) => `<li>${a}: <b>${b}</b></li>`).join('')}</ul>` : ''}
        <div class="acts"><button class="gBtn ghost" data-a="back" >Back</button>${fut ? '' : `<button class="gBtn pri" data-a="go">${here ? 'Stay here' : SV.visited[id] ? 'Travel' : 'Travel there'}</button>`}</div>`;
      sheet.querySelector('[data-a=back]').addEventListener('click', () => open(sheet, false));
      sheet.querySelector('[data-a=go]')?.addEventListener('click', () => { open(sheet, false); if (here) { open(atlas, false); return; } open(atlas, false); travelTo(id, null); });
      open(sheet); SND('map_pin');
    }

    /* ---- going places ---- */
    function go(href) { SV.at = SV.at || CUR; save(); visit(href); }
    // opens a page of the game. (The page Pip is already on would only change the bit after #, so it is opened afresh.)
    function visit(href) { const to = new URL(href, location.href), same = to.pathname === location.pathname && to.search === location.search; location.href = href; if (same) location.reload(); }
    // the phone's Back button can bring an old page back just as it was left, behind its travelling parchment: open it afresh
    addEventListener('pageshow', e => { if (e.persisted) location.reload(); });
    function travelTo(to, arrive) {
      const L = LV[to]; keepPlace(); if (arrive !== 'back') delete SV.place; gone = true; SV.at = to; save(); J.flush(); SND('map_draw');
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
      setTimeout(() => { visit(L.file + (arrive === 'back' ? '#back' : arrive ? '#from-' + arrive : '#play')); }, 2300);
    }
    // a road out of this level: where it goes, or why Pip can't go yet
    function leave(side) {
      const k = (ME.links || {})[side]; if (!k) return false;
      if (k.needs && !J.has(k.needs)) return k.shut || 'The way is shut.';
      const to = LV[k.to]; if (!to || !to.file) return `The road to ${to ? to.name : 'there'} isn't on any map yet.`;
      setTimeout(() => travelTo(k.to, k.arrive || null), 250); return true;
    }

    /* ---- options ---- */
    const PICTURES = [['auto', 'Auto'], ['high', 'High'], ['light', 'Light'], ['retro', 'Retro']];
    function drawOpts() {
      const S = typeof SOUND !== 'undefined' && SOUND.on ? SOUND : null, lv = S ? S.level() : 0, O = SV.opt;
      const seg = (key, list) => `<div class="seg">${list.map(([v, t]) => `<button data-o="${key}" data-v="${v}" class="${String(O[key]) === String(v) ? 'on' : ''}" aria-pressed="${String(O[key]) === String(v)}">${t}</button>`).join('')}</div>`, ONOFF = [[true, 'On'], [false, 'Off']];
      const rows = opts.querySelector('.rows'), at = rows ? rows.scrollTop : 0;
      opts.firstElementChild.innerHTML = `<h3 class="fell">Options</h3><div class="rows">
        <div class="opt wide"><span>Picture</span>${seg('picture', PICTURES)}</div>
        <div class="opt"><span>Camera</span>${seg('cam', [['follow', 'Follow'], ['free', 'Free']])}</div>
        <div class="opt"><span>Goal pointer</span>${seg('pointer', ONOFF)}</div>
        ${S ? `<div class="opt"><span>Music</span><div class="seg vol"><button data-m="${Math.max(0, lv - 1)}" aria-label="Music quieter">−</button><div class="bars" role="img" aria-label="${lv ? 'Music ' + lv + ' of 6' : 'Music off'}">${[1, 2, 3, 4, 5, 6].map(n => `<i class="${n <= lv ? 'on' : ''}" style="height:${8 + n * 3.6}px"></i>`).join('')}</div><button data-m="${Math.min(6, lv + 1)}" aria-label="Music louder">+</button></div></div>
        <div class="opt"><span>Sound effects</span>${seg('sfx', ONOFF)}</div>` : ''}
        <div class="opt"><span>Show the numbers</span>${seg('numbers', ONOFF)}</div></div>
        <div class="bar"><button class="gBtn red" data-a="new">New journey</button><button class="gBtn pri" data-a="done">Done</button></div>`;
      opts.querySelector('.rows').scrollTop = at;
      opts.querySelectorAll('[data-m]').forEach(b => b.addEventListener('click', () => { S.unlock(); S.setLevel(+b.dataset.m); drawOpts(); }));
      opts.querySelectorAll('[data-o]').forEach(b => b.addEventListener('click', () => { const v = b.dataset.v; O[b.dataset.o] = v === 'true' ? true : v === 'false' ? false : v; save(); applyOpts(b.dataset.o); drawOpts(); }));
      opts.querySelector('[data-a=done]').addEventListener('click', () => open(opts, false));
      opts.querySelector('[data-a=new]').addEventListener('click', () => { open(opts, false); askNew(); });
    }
    // what each choice does; with no key, all of them (as the page opens)
    function applyOpts(key) { const O = SV.opt, want = k => !key || key === k;
      if (want('numbers')) $('stats').style.display = O.numbers ? 'block' : 'none';
      if (want('sfx') && typeof SOUND !== 'undefined' && SOUND.on) SOUND.api.sfxGain(O.sfx ? 1 : 0);
      if (want('picture') && typeof LOOK !== 'undefined') LOOK.setQuality?.(O.picture);
      if (want('cam')) game.setCamMode?.(O.cam);
      if (want('pointer')) HUD.setPointer(O.pointer); }
    function askNew() {
      ask.firstElementChild.innerHTML = `<h3 class="fell">A new journey?</h3><p>The Atlas is wiped clean: every pin, coin, heart, blade and clue is forgotten, and Pip begins again at the first lesson.</p>
        <div class="bar"><button class="gBtn pri" data-a="no">Keep my journey</button><button class="gBtn red" data-a="yes">Start again</button></div>`;
      ask.querySelector('[data-a=no]').addEventListener('click', () => open(ask, false));
      ask.querySelector('[data-a=yes]').addEventListener('click', () => { try { localStorage.removeItem(KEY); } catch (e) {}
        J.reset(true); SV = { visited: {}, chests: {}, opt: SV.opt, at: G.first }; gone = true; save(); open(ask, false); travelTo(G.first, null); });
      open(ask);
    }

    /* ---- arriving in a level ---- */
    if (!isTitle) { SV.visited[CUR] = true; SV.at = CUR; save(); }
    /* where Pip stands is kept as the page is left or hidden (a phone may close a page it can't see): Continue, and opening
       the page again, put him back on the last good ground he stood on. Travelling always arrives by the road or the start. */
    const keepPlace = () => { const W = game.world, s = W && !titleUp && !W.leaving && !gone && J.saving() && W.lastSafe; if (s) { SV.place = { id: CUR, x: +s.x.toFixed(2), y: +s.y.toFixed(2), z: +s.z.toFixed(2), face: +W.pip.rotation.y.toFixed(2) }; save(); } };
    const backTo = () => { const p = SV.place; return !!p && p.id === CUR && game.placeAt(p.x, p.z, p.face, p.y); };   // (y: which of the floors over each other he stood on)
    addEventListener('pagehide', keepPlace); document.addEventListener('visibilitychange', () => { if (document.hidden) keepPlace(); });
    const again = document.wasDiscarded || (performance.getEntriesByType?.('navigation')[0] || {}).type === 'reload';
    const arrive = (location.hash.match(/^#from-([nsew])$/) || [])[1];
    if (!isTitle && J.saving() && (location.hash === '#back' || again) && backTo()) { /* he is back where he was */ }
    else if (arrive) { const W = game.world, e = (W.exits || []).find(x => x.side === arrive);
      if (e) { const [sw, sd] = W.size, m = e.at + e.w / 2, IN = 6, x = arrive === 'e' ? sw - IN : arrive === 'w' ? IN : m, z = arrive === 's' ? sd - IN : arrive === 'n' ? IN : m;
        const face = e.face !== undefined ? e.face * Math.PI / 180 : { e: -Math.PI / 2, w: Math.PI / 2, n: 0, s: Math.PI }[arrive];   // (a level may turn him toward its best view)
        // the middle of the road, a few steps in; if something stands there, the nearest clear spot beside it
        const inX = arrive === 'e' ? -1 : arrive === 'w' ? 1 : 0, inZ = arrive === 's' ? -1 : arrive === 'n' ? 1 : 0; let ok = false;
        for (const [a, b] of [[0, 0], [2, 0], [0, 1.5], [0, -1.5], [4, 0], [2, 2], [2, -2], [-2, 0], [6, 0], [6, 3], [6, -3]]) if ((ok = game.placeAt(x + inX * a + inZ * b, z + inZ * a + inX * b, face))) break;
        if (ok) { game.cam.pitch = e.pitch ?? .3; game.world.openView = e.pitch !== undefined; } } }
    function nameCard() { card.innerHTML = `<b>${esc(ME.name)}</b>${ME.sub ? `<span>${esc(ME.sub)}</span>` : ''}`; card.classList.add('on'); setTimeout(() => card.classList.remove('on'), 2800); }
    // the best chest count for this level, kept for the Atlas
    setInterval(() => { const W = game.world; if (!W || !W.chests || !J.saving()) return; const got = W.chests.filter(c => c.opened).length, tot = W.chests.length, old = SV.chests[CUR];
      if (!old || got > old[0] || tot !== old[1]) { SV.chests[CUR] = [Math.max(got, old && old[1] === tot ? old[0] : 0), tot]; save(); } }, 2000);

    /* ---- the title: Windmill Rise, live ---- */
    let TITLE_SPOT = null; function isTitleUp() { return titleUp; }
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
        <div id="gMenu"></div>${BTN('gCog', 'cog', 'Options')}`); HUD.hold('game', true);
      const cont = SV.at && LV[SV.at] && LV[SV.at].file ? SV.at : null;
      $('gMenu').innerHTML = (cont ? `<button class="gBtn pri" data-a="cont">Continue<small>${esc(LV[cont].name)}</small></button>` : '') +
        `<button class="gBtn${cont ? '' : ' pri'}" data-a="new">${cont ? 'New journey' : 'Begin the journey'}</button><div class="row"><button class="gBtn" data-a="atlas">Atlas</button><button class="gBtn" data-a="table">Map table</button></div>`;
      const ready = () => { if (tl.classList.contains('ready')) return; tl.classList.add('ready'); if (typeof SOUND !== 'undefined') SOUND.unlock(); };
      tl.addEventListener('pointerdown', e => { if (!tl.classList.contains('ready')) { e.preventDefault(); ready(); } });
      document.addEventListener('keydown', e => { if (titleUp && (e.key === 'Enter' || e.key === ' ')) ready(); }, true);
      const close = () => { SV.visited[CUR] = true; SV.at = CUR; save(); titleUp = false; HUD.hold('game', false); tl.classList.remove('on'); document.body.classList.remove('gTitle'); game.resetCam?.(); backTo(); nameCard(); };
      $('gMenu').addEventListener('click', e => { const a = e.target.closest('[data-a]')?.dataset.a; if (!a) return;
        if (a === 'cont') { if (cont === CUR) { SV.at = CUR; save(); close(); } else travelTo(cont, SV.place && SV.place.id === cont ? 'back' : null); }
        if (a === 'new') { if (cont || Object.keys(SV.visited).length > 1) askNew(); else { SV.at = G.first; save(); travelTo(G.first, null); } }
        if (a === 'atlas') { drawAtlas(); open(atlas); }
        if (a === 'table') go(G.builder); });
      $('gCog').addEventListener('click', () => { drawOpts(); open(opts); });
    } else setTimeout(nameCard, 600);
    applyOpts();

    /* ---- the level as an Atlas sheet (game/build.py --sheets draws every level with this) ---- */
    const inkSheet = px => HUD.inkSheet(game.world, px);
    window.GAMEUI = { leave, inkSheet, travelTo, save: () => SV, atlas: () => { drawAtlas(); open(atlas); }, title: () => titleUp, titleSpot: o => TITLE_SPOT && TITLE_SPOT(o) };
  }
}
