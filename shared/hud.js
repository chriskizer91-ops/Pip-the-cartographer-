/* ======================= shared/hud.js =======================
   Everything drawn on the screen over a level: parchment, brass and ink over the bright world.

   What is always there: hearts and coins top left, the goal pointer top centre, and (on a touch screen) the stick
   bottom left and the round buttons in a thumb's arc bottom right. Everything else comes when it is needed and goes away.

     HUD.mount({ game, wrap })               once, by the page (levels/page.js), before the first level loads
     HUD.update(dt, W, camera)               every frame
     HUD.hud({ hearts, max, coins })         the counters (shared/play.js calls it when they change)
     HUD.say(text, who)                      a short line on a strip of parchment; they queue up, one at a time
     HUD.found(key, name)                    a key item's card: its picture, its name, what it is for
     HUD.talk({ name, id, npc, lines, line, done, sign })
                                             the talking box. line(k) as each line starts, done() after the last.
                                             npc: the W.npcs entry, for the portrait and the camera. sign: a wooden sign
     HUD.prompt(null | { label, act, icon }) the one context button. The game sets it by itself from game.nearby();
                                             a level may set its own, which stays until it is set to null
     HUD.goal(text, target)                  a goal of your own and where it is ({ x, y, z }), until HUD.goal(null). The
                                             journey's own goals (shared/goals.js) use HUD.plan, and wait behind it
     HUD.boss(null | { name, k })            a foe's name and how much of it is left (1 to 0)
     HUD.pin({ level, n, x, y, z, k })       a survey pin planted: the view lifts and the map inks itself in
     HUD.hold(name, on)                      something else is open over the game (the Atlas, the shop)
     HUD.busy()                              true while any of these is open: Pip stands still, foes wait
     HUD.still()                             true while a parchment covers the view: the whole world waits
     HUD.pic(key, px)                        a picture of an item's own 3D model (a canvas), or null until it is ready
     HUD.setPointer(on)                      the goal pointer, from Options

   Keys on a laptop: E or Enter (or J, when no foe is near) presses the context button and turns the page of a talk.
   All its clocks run on the game's own time, given to update(). */
const HUD = (() => {
  const V3 = THREE.Vector3, clamp = (v, a, b) => Math.max(a, Math.min(b, v)), smooth = x => { x = clamp(x, 0, 1); return x * x * (3 - 2 * x); };
  const $ = id => document.getElementById(id);
  const SND = (n, o) => { if (typeof SOUND !== 'undefined') SOUND.ev(n, o); };
  const has = f => typeof J !== 'undefined' && J.has(f);
  let game = null, root = null, clock = 0;

  /* ---------- drawn by hand: every picture on a button ----------
     Flat facets with an ink line round them, in a 48 box. `i` is the ink, `a` the lit side, `b` the shaded side. */
  const K = { i: '#2b1b0e', cream: '#fff4dc', shade: '#d8c096', steel: '#eef3f4', steelD: '#a9bcc6', teal: '#2f9c8c', tealD: '#1c6f66', red: '#d8402e', gold: '#f2c14a', goldD: '#b57a1c', wood: '#a5672f', woodD: '#6f3f1a' };
  const ink = (d, w = 2.4, more = '') => `<path d="${d}" fill="none" stroke="${K.i}" stroke-width="${w}" stroke-linecap="round" stroke-linejoin="round" ${more}/>`;
  const fill = (d, c) => `<path d="${d}" fill="${c}"/>`;
  const ICON = {
    sword: fill('M41 6L39.5 16 22.5 33 18.5 29z', K.steelD) + fill('M41 6L18.5 29 14.5 25 31.5 8.2z', K.steel) + ink('M41 6L39.5 16 22.5 33 14.5 25 31.5 8.2z') + fill('M10.5 22.5l15 15-3.2 3.2-15-15z', K.gold) + ink('M10.5 22.5l15 15-3.2 3.2-15-15z') + ink('M14.5 33.5L8.8 39.2', 6) + `<path d="M14.5 33.5L9 39" stroke="${K.teal}" stroke-width="2.6" stroke-linecap="round"/>` + fill('M7 37.4l3.8 3.7-3.8 3.7-3.7-3.7z', K.gold) + ink('M7 37.4l3.8 3.7-3.8 3.7-3.7-3.7z', 2),
    jump: fill('M24 5L37 20H29.5V32H24z', K.tealD) + fill('M24 5L11 20h7.5V32H24z', K.teal) + ink('M24 5L37 20H29.5V32H18.5V20H11z') + ink('M12 41h24M17 36.5l-3 1.5M31 36.5l3 1.5', 2.8),
    roll: `<path d="M35.5 33.5A15.5 15.5 0 1 1 38.5 19" fill="none" stroke="${K.i}" stroke-width="9.6" stroke-linecap="round"/><path d="M35.5 33.5A15.5 15.5 0 1 1 38.5 19" fill="none" stroke="#e9741f" stroke-width="5" stroke-linecap="round"/><path d="M35.5 33.5A15.5 15.5 0 0 1 21 38.7" fill="none" stroke="${K.cream}" stroke-width="5" stroke-linecap="round"/>` + fill('M31 20.5L45.5 22.5 43.5 8.5z', '#e9741f') + ink('M31 20.5L45.5 22.5 43.5 8.5z') + ink('M21 24.5q3-3.5 6 0', 2.6),
    dash: fill('M18 10l16 14H24.5z', K.gold) + fill('M18 38l16-14H24.5z', K.goldD) + ink('M18 10L34 24 18 38 24.5 24z') + fill('M30 10l14 14h-7.5z', K.gold) + fill('M30 38l14-14h-7.5z', K.goldD) + ink('M30 10L44 24 30 38 36.5 24z') + ink('M4 16h9M3 24h12M4 32h9', 3),
    item: fill('M8 19h32l-3 22H11z', K.wood) + fill('M24 19h16l-3 22H24z', K.woodD) + ink('M8 19h32l-3 22H11z') + ink('M16 19q0-13 8-13t8 13') + fill('M8 19h32l-6 10H14z', '#c98a4a') + ink('M8 19h32l-6 10H14z') + fill('M20.5 25.5h7v7h-7z', K.gold) + ink('M20.5 25.5h7v7h-7z', 2),
    talk: fill('M6 8h36v24H25l-9 9v-9H6z', K.cream) + fill('M42 8v24H25l-9 9v-9z', '#ead6ac') + ink('M6 8h36v24H25l-9 9v-9H6z') + ink('M13.5 16h21M13.5 23.5h13', 2.8),
    read: fill('M22 34h5v11h-5z', K.woodD) + ink('M22 34h5v11h-5z') + fill('M5 9h31l8 9-8 9H5z', '#c98a4a') + fill('M5 18h39l-8 9H5z', K.wood) + ink('M5 9h31l8 9-8 9H5z') + ink('M12 15h17M12 21h13', 2.6),
    open: fill('M6 22h36v19H6z', K.wood) + fill('M24 22h18v19H24z', K.woodD) + ink('M6 22h36v19H6z') + fill('M6 18l5-10h26l5 10z', '#c98a4a') + ink('M6 18l5-10h26l5 10z') + fill('M20 18.5h8v9h-8z', K.gold) + ink('M20 18.5h8v9h-8z', 2),
    shop: fill('M15 17h18l7 14-6 11H14L8 31z', '#c98a4a') + fill('M24 17h9l7 14-6 11H24z', K.wood) + ink('M15 17h18l7 14-6 11H14L8 31z') + fill('M13 7l5 3 6-4 6 4 5-3-3.5 10h-15z', '#e0a964') + ink('M13 7l5 3 6-4 6 4 5-3-3.5 10h-15z') + `<circle cx="24" cy="30" r="6.8" fill="${K.gold}" stroke="${K.i}" stroke-width="2.2"/>` + fill('M24 25.6l1.3 2.8 3 .3-2.3 2 .7 3-2.7-1.6-2.7 1.6.7-3-2.3-2 3-.3z', '#fff1c4'),
    dig: ink('M10 10l28 28M38 10L10 38', 9) + `<path d="M10 10l28 28M38 10L10 38" stroke="${K.red}" stroke-width="4.8" stroke-linecap="round"/>`,
    horn: fill('M43 10L42 34 28 30 12 35 6 41 5 36 10 27 24 18z', '#f8d3c8') + fill('M42 34L28 30 12 35 6 41 5 36 26 26z', '#e39c92') + ink('M43 10L42 34 28 30 12 35 6 41 5 36 10 27 24 18z') + ink('M24 18l4 12M16 23l3 9.5M43 10q-8 10-1 24', 2.2),
    race: fill('M12 6h4v38h-4z', K.wood) + ink('M12 6h4v38h-4z') + fill('M16 8l24 4-7 7 7 8-24 2z', '#f08a35') + fill('M16 18l17 1 7 8-24 2z', '#d9621a') + ink('M16 8l24 4-7 7 7 8-24 2z'),
    'dye scarf': fill('M24 5Q38 22 38 30a14 14 0 0 1-28 0Q10 22 24 5z', K.teal) + fill('M24 5Q38 22 38 30a14 14 0 0 1-14 14z', K.tealD) + ink('M24 5Q38 22 38 30a14 14 0 0 1-28 0Q10 22 24 5z') + ink('M17 30q1 6 6 7', 2.6, 'style="stroke:#fff4dc"'),
    turn: `<path d="M24 24L24 9" stroke="${K.i}" stroke-width="8" stroke-linecap="round"/><path d="M24 24L24 9" stroke="${K.gold}" stroke-width="3.8" stroke-linecap="round"/><polygon points="${STICK.poly(8, 28, .5).split(' ').map(p => p.split(',').map(v => (24 + (v - 50) * .3).toFixed(1)).join(',')).join(' ')}" fill="${K.wood}" stroke="${K.i}" stroke-width="2.4"/>` + ink('M39 15A17.5 17.5 0 1 1 34 9.5', 3) + fill('M31 4l9 3-6 7z', K.i),
    use: fill('M15 25V11q0-3 3-3t3 3V8q0-3 3-3t3 3v4q0-3 3-3t3 3v5q0-2.5 2.5-2.5T38 17v13q0 13-13 13-8 0-11-7l-5-9q2-4 6-2z', K.cream) + ink('M15 27V11q0-3 3-3t3 3v11M21 14V8q0-3 3-3t3 3v13M27 12q0-3 3-3t3 3v10M33 17q0-2.5 2.5-2.5T38 17v13q0 13-13 13-8 0-11-7l-5-9q2-4 6 0'),
    map: fill('M5 12l12-5v29L5 41z', K.cream) + fill('M17 7l14 6v29l-14-6z', '#e3cc9c') + fill('M31 13l12-5v29l-12 5z', K.cream) + ink('M5 12l12-5 14 6 12-5v29l-12 5-14-6-12 5zM17 7v29M31 13v29') + `<path d="M10 31q4-9 10-5t12-7" fill="none" stroke="${K.red}" stroke-width="2.6" stroke-dasharray="3.2 3.2" stroke-linecap="round"/>` + ink('M34.5 17.5l4 4M38.5 17.5l-4 4', 2.4),
    cog: `<polygon points="${Array.from({ length: 32 }, (_, i) => { const a = (i + .5) / 32 * Math.PI * 2, r = i % 4 < 2 ? 20 : 14.5; return (24 + Math.cos(a) * r).toFixed(1) + ',' + (24 + Math.sin(a) * r).toFixed(1); }).join(' ')}" fill="${K.gold}" stroke="${K.i}" stroke-width="2.4" stroke-linejoin="round"/><circle cx="24" cy="24" r="6" fill="${K.i}"/>`,
    coin: null
  };
  const svg = (inner, cls = '') => `<svg class="ic ${cls}" viewBox="0 0 48 48" aria-hidden="true">${inner}</svg>`;
  const icon = (k, cls) => svg(ICON[k] || ICON.use, cls);
  // the round button's face: ink edge, brass facets, a parchment (or coloured) seal in two tones
  const FACE = { paper: ['#f8ecce', '#e9d6aa'], or: ['#f08a35', '#d9621a'], teal: ['#9fe3d0', '#6cc4b0'], dark: ['#3d2b1a', '#2b1b0e'] };
  const seal = (kind, n = 16, rim = 39) => { const [a, b] = FACE[kind];
    return `<svg class="seal" viewBox="0 0 100 100" aria-hidden="true"><polygon points="${STICK.poly(n, 50, .5)}" fill="${K.i}"/>${STICK.bezel(n, rim, 47, .5)}<polygon points="${STICK.poly(n, rim, .5)}" fill="${b}"/><path d="${(() => { const p = STICK.poly(n, rim, .5).split(' ').map(s => s.split(',').map(Number)).filter(([x, y]) => x + y < 112); return 'M' + p.map(q => q.join(' ')).join('L') + 'Z'; })()}" fill="${a}"/></svg>`; };
  // a torn edge for a sheet of parchment, as a clip path: the same for the same seed
  function torn(seed, w = 14, h = 6, d = 3) { let r = seed * 7919 + 13; const R = () => (r = (r * 16807) % 2147483647) / 2147483647, P = [];
    for (let i = 0; i <= w; i++) P.push(`${(i / w * 100).toFixed(1)}% ${(R() * d).toFixed(1)}px`);
    for (let i = 1; i < h; i++) P.push(`calc(100% - ${(R() * d).toFixed(1)}px) ${(i / h * 100).toFixed(1)}%`);
    for (let i = w; i >= 0; i--) P.push(`${(i / w * 100).toFixed(1)}% calc(100% - ${(R() * d).toFixed(1)}px)`);
    for (let i = h - 1; i > 0; i--) P.push(`${(R() * d).toFixed(1)}px ${(i / h * 100).toFixed(1)}%`);
    return `polygon(${P.join(',')})`; }

  /* ---------- hearts, cut like a gem ---------- */
  const HP = [[16, 7.5], [11, 2.5], [5.5, 3], [2, 8], [3.5, 15], [16, 28], [28.5, 15], [30, 8], [26.5, 3], [21, 2.5]], HC = [16, 14];
  const HCOL = ['#ff9d86', '#ffb39c', '#ff8a72', '#f2604c', '#d8402e', '#a8261f', '#c4342a', '#e4523f', '#f97a62', '#ff8f78'];
  const heartSvg = on => `<svg viewBox="-1.5 -.5 35 31.5" aria-hidden="true"><path d="M${HP.map(p => p.join(' ')).join('L')}Z" fill="${on ? '#a8261f' : '#2b1b0e'}" fill-opacity="${on ? 1 : .55}" stroke="${on ? K.i : '#f8ecce'}" stroke-opacity="${on ? 1 : .85}" stroke-width="${on ? 3 : 1.8}" stroke-linejoin="round" paint-order="stroke"/>${on ? HP.map((p, i) => { const q = HP[(i + 1) % HP.length]; return `<path d="M${HC.join(' ')}L${p.join(' ')}L${q.join(' ')}Z" fill="${HCOL[i]}" stroke="${HCOL[i]}" stroke-width=".4"/>`; }).join('') : ''}</svg>`;

  const PAPER = `radial-gradient(130% 110% at 40% 20%,#f9eed2 40%,#ecd9ae 85%,#dfc58f 100%)`;
  const CSS = `
:root{--paper:#f6e8c8;--paper2:#e6d1a2;--ink:#2f1d10;--ink2:#6b4a2b;--brass:#c4922e;--or:#e9741f;--sb:env(safe-area-inset-bottom,0px);--st:env(safe-area-inset-top,0px);--sl:env(safe-area-inset-left,0px);--sr:env(safe-area-inset-right,0px)}
#pipHud{position:fixed;inset:0;pointer-events:none;z-index:3;color:var(--ink);font-family:Fredoka,ui-rounded,system-ui,sans-serif}
body.gTitle #pipHud,body.still #pipHud{display:none}
#pipHud button{pointer-events:auto;border:0;background:none;padding:0;color:inherit;touch-action:none;position:absolute}
#pipHud .seal{position:absolute;inset:0;width:100%;height:100%;display:block}
#pipHud .ic{position:absolute;left:50%;top:50%;width:52%;height:52%;transform:translate(-50%,-50%)}
#pad .ic{width:57%;height:57%}
.parch{position:relative;filter:drop-shadow(0 2px 0 #7a5a3399) drop-shadow(0 5px 8px #1b12085c)}
.parch::before{content:'';position:absolute;inset:0;z-index:-1;background:${PAPER};clip-path:var(--torn,${torn(3)})}
/* top left */
#pipTL{position:absolute;left:calc(12px + var(--sl));top:calc(12px + var(--st))}
#hearts{display:grid;grid-template-columns:repeat(4,28px);gap:3px 3px}
#hearts i{position:relative;display:block;width:28px;height:26px;filter:drop-shadow(0 2px 2px #1b120870)}#hearts svg{position:absolute;inset:0;width:100%;height:100%}
#hearts i.gain{animation:hGain .5s cubic-bezier(.2,1.6,.4,1)}#hearts i.lost::after{content:'';position:absolute;inset:-4px;background:var(--hsvg) center/contain no-repeat;animation:hLost .55s ease-out forwards}
#hearts.last i.on{animation:hBeat .8s ease-in-out infinite}
@keyframes hGain{0%{transform:scale(.2) rotate(-20deg)}60%{transform:scale(1.35)}100%{transform:none}}
@keyframes hLost{0%{transform:scale(1);opacity:1}100%{transform:scale(1.9) rotate(14deg);opacity:0}}
@keyframes hBeat{50%{transform:scale(1.16)}}
#coinBox{position:relative;display:inline-flex;align-items:center;gap:7px;margin-top:7px;height:28px}
#coinBox .pipCoin{width:26px;height:26px}
.pipCoin{display:inline-block;width:22px;height:22px;border-radius:50%;background-size:200% 100%;background-position:0 0;box-shadow:0 0 0 2px #2b1b0e;flex:none;vertical-align:-4px}
#coinBox.bump .pipCoin{animation:cBump .3s}@keyframes cBump{40%{transform:scale(1.25) translateY(-2px)}}
#coins{font-size:22px;font-weight:600;line-height:1;color:#fff6e0;-webkit-text-stroke:5px #2b1b0e;paint-order:stroke fill;font-variant-numeric:tabular-nums}
#coinPlus{font-size:18px;font-weight:600;color:#ffe27a;-webkit-text-stroke:5px #2b1b0e;paint-order:stroke fill;opacity:0;transition:opacity .25s}#coinPlus.on{opacity:1}
/* the goal: a small compass that points one way only */
#pipGoal{position:absolute;left:50%;top:calc(8px + var(--st));transform:translateX(-50%);display:flex;flex-direction:column;align-items:center;transition:opacity .3s}
#pipGoal[hidden]{display:none}
#goalDial{position:relative!important;width:58px;height:58px;filter:drop-shadow(0 3px 3px #1b120866)}
#goalDial svg{position:absolute;inset:0;width:100%;height:100%}
#goalDial .tick{fill:none;stroke:#8a6236;stroke-width:2.5}
#goalDist{margin-top:-8px;z-index:1;font-size:15px;font-weight:600;line-height:22px;height:22px;padding:0 9px;color:var(--paper);background:#2b1b0e;border-radius:4px;display:flex;align-items:center;gap:4px;font-variant-numeric:tabular-nums;white-space:nowrap}
#goalDist svg{width:9px;height:9px;fill:#ffb15c}
#goalText{margin-top:7px;width:max-content;max-width:min(76vw,420px);padding:8px 18px 9px;font-size:17px;font-weight:500;line-height:1.25;text-align:center;text-wrap:balance;opacity:0;transform:translateY(-6px);transition:opacity .35s,transform .35s;--torn:${torn(11, 12, 3)}}
#goalText.on{opacity:1;transform:none}
/* a foe with a name */
#pipBoss{position:absolute;left:50%;top:calc(96px + var(--st));transform:translateX(-50%);width:min(62vw,360px);text-align:center}#pipBoss[hidden]{display:none}
#pipBoss b{display:block;font:400 22px/1.1 'IM Fell English SC',Georgia,serif;color:#fff6e0;-webkit-text-stroke:5px #2b1b0e;paint-order:stroke fill;margin-bottom:4px}
#pipBoss div{height:16px;background:#2b1b0e;padding:3px;clip-path:polygon(6px 0,calc(100% - 6px) 0,100% 50%,calc(100% - 6px) 100%,6px 100%,0 50%)}
#pipBoss i{display:block;height:100%;background:linear-gradient(#ff8a72 50%,#c4342a 50%);transform-origin:0 0;transition:transform .25s}
/* a foe about to strike from out of sight */
#pipHud .edge{position:absolute;left:-26px;top:-26px;width:52px;height:52px;display:none;filter:drop-shadow(0 2px 3px #1b1208aa)}#pipHud .edge svg{width:100%;height:100%;animation:eB .22s ease-in-out infinite alternate}@keyframes eB{to{transform:translateY(-6px) scale(1.12)}}
/* the thumb's arc */
#pad{position:absolute;right:var(--sr);bottom:var(--sb);width:0;height:0;display:none;transition:opacity .2s}body.touch #pad{display:block}
#pad button{width:var(--s);height:var(--s);right:calc(var(--x) - var(--s)/2);bottom:calc(var(--y) - var(--s)/2);filter:drop-shadow(0 4px 2px #1b120873)}
#pad button::before{content:'';position:absolute;inset:-5px;border-radius:50%}
#pad button.down{transform:scale(.9);filter:drop-shadow(0 1px 1px #1b120873)}
#pad button.shut .ic,#pad button.shut canvas{opacity:.38}
#atkBtn{--s:92px;--x:62px;--y:68px}#jumpBtn{--s:70px;--x:158px;--y:46px}#rollBtn{--s:62px;--x:150px;--y:120px}#dashBtn{--s:62px;--x:96px;--y:163px}#itemBtn{--s:62px;--x:40px;--y:199px}
#pad #atkBtn .ic{width:61%;height:61%}
#pad em{position:absolute;left:50%;bottom:-7px;transform:translateX(-50%);font-style:normal;font-size:15px;font-weight:600;line-height:1;color:#fff6e0;-webkit-text-stroke:4px #2b1b0e;paint-order:stroke fill;opacity:0;transition:opacity .8s;pointer-events:none}
#pipHud.hints #pad em,#pipHud.tell #pad em{opacity:1}   /* (tell: a sky race is telling him which buttons) */
#itemBtn canvas,.ringIt canvas{position:absolute;left:50%;top:50%;width:66%;height:66%;transform:translate(-50%,-50%)}
#itemBtn::after{content:'';position:absolute;inset:11%;border-radius:50%;background:conic-gradient(#2b1b0e8c var(--cool,0%),#0000 0);pointer-events:none}#itemBtn.live .seal{filter:brightness(1.12) saturate(1.3)}#itemBtn[hidden]{display:none}#itemBtn .more{position:absolute;right:1px;top:1px;width:20px;height:20px;border-radius:50%;background:#2b1b0e;color:#fff6e0;font-size:15px;font-weight:600;line-height:20px;text-align:center}
#itemRing{position:absolute;inset:0;z-index:4;pointer-events:auto;display:none;background:#1b120855}#itemRing.on{display:block}
#pipHud .ringIt{width:76px;height:76px;animation:rIn .22s cubic-bezier(.2,1.5,.4,1) backwards;filter:drop-shadow(0 4px 3px #1b120880)}
#pipHud .ringIt span{position:absolute;top:calc(100% - 3px);left:50%;transform:translateX(-50%);font-size:17px;font-weight:600;white-space:nowrap;color:#fff6e0;-webkit-text-stroke:4px #2b1b0e;paint-order:stroke fill}
@keyframes rIn{0%{transform:scale(.2);opacity:0}}
/* the one context button */
#pipHud #promptBtn{right:calc(12px + var(--sr));bottom:calc(242px + var(--sb));min-height:58px;display:flex;align-items:center;gap:9px;padding:6px 24px 6px 10px;font-size:21px;font-weight:600;color:var(--ink);--torn:${torn(5, 8, 4)};transition:opacity .16s,transform .16s;opacity:0;transform:translateY(8px) scale(.92);visibility:hidden}
#pipHud #promptBtn.on{opacity:1;transform:none;visibility:visible;animation:pBob 1.5s ease-in-out infinite .3s}
#promptBtn .rnd{position:relative;width:50px;height:50px;flex:none}#pipHud #promptBtn .ic{width:60%;height:60%}
@keyframes pBob{50%{transform:translateY(-4px)}}
body:not(.touch) #pipHud #promptBtn{right:auto;left:50%;bottom:64px;margin-left:-70px}
kbd{font:600 15px/1 Fredoka,system-ui,sans-serif;display:inline-block;min-width:25px;padding:5px 7px;text-align:center;border-radius:5px;background:#2f1d10;color:#fff4dc;box-shadow:0 2px 0 #0006}
body.touch #promptBtn kbd{display:none}
/* short lines */
#toast{position:absolute;left:50%;bottom:calc(312px + var(--sb));transform:translate(-50%,8px);max-width:min(86vw,480px);width:max-content;padding:11px 22px 12px;font-size:18px;font-weight:500;line-height:1.3;text-align:center;text-wrap:balance;opacity:0;transition:opacity .22s,transform .22s;--torn:${torn(9, 14, 4)}}
#toast.on{opacity:1;transform:translate(-50%,0)}#toast b{display:block;font:400 19px 'IM Fell English SC',Georgia,serif;color:#9a4b12}
body:not(.touch) #toast{bottom:136px}
/* a key item found */
#pipFound{position:absolute;left:50%;top:calc(17vh + var(--st));width:min(84vw,380px);transform:translate(-50%,-14px) scale(.94);padding:18px 22px 20px;text-align:center;opacity:0;transition:opacity .3s,transform .3s;--torn:${torn(21, 16, 9, 4)}}
#pipFound.on{opacity:1;transform:translate(-50%,0)}#pipFound .pic{height:132px;position:relative}#pipFound .pic canvas{height:100%;animation:fBob 2.4s ease-in-out infinite}@keyframes fBob{50%{transform:translateY(-6px)}}
#pipFound .pic::before{content:'';position:absolute;left:50%;top:50%;width:170px;height:170px;transform:translate(-50%,-50%);background:repeating-conic-gradient(#f2c14a66 0 10deg,#0000 0 30deg);border-radius:50%;animation:fSpin 14s linear infinite;-webkit-mask:radial-gradient(#000 30%,#0000 70%);mask:radial-gradient(#000 30%,#0000 70%)}@keyframes fSpin{to{transform:translate(-50%,-50%) rotate(360deg)}}
#pipFound canvas{position:relative}
#pipFound b{display:block;font:400 28px/1.1 'IM Fell English SC',Georgia,serif;margin-top:4px}#pipFound span{display:block;font-size:17px;line-height:1.35;margin-top:5px;color:#4a3018;text-wrap:balance}
/* the talking box */
#pipTalk{position:absolute;inset:0;pointer-events:auto;display:none;touch-action:none;cursor:pointer}#pipTalk.on{display:block}
#pipTalk .box{position:absolute;left:50%;bottom:calc(16px + var(--sb));width:min(calc(100vw - 20px),680px);margin-left:calc(min(calc(100vw - 20px),680px)/-2);min-height:148px;padding:34px 24px 26px;--torn:${torn(31, 22, 7, 5)};animation:tUp .24s cubic-bezier(.2,1.2,.4,1)}
@keyframes tUp{0%{transform:translateY(40px);opacity:0}}
#pipTalk .box::after{content:'';position:absolute;inset:9px 10px 10px;border:1.5px solid #8a623677;border-radius:3px;pointer-events:none}
#pipTalk .face{position:absolute;left:14px;bottom:calc(100% - 26px);width:112px;height:112px;z-index:2;filter:drop-shadow(0 3px 3px #1b120866)}
#pipTalk .face .hills,#pipTalk .face canvas{position:absolute;inset:11%;width:78%;height:78%;clip-path:polygon(${STICK.poly(16, 50, .5).split(' ').map(p => p.split(',').map(v => v + '%').join(' ')).join(',')})}
#pipTalk .who{position:absolute;left:134px;top:-17px;z-index:2;padding:5px 20px 6px;font:400 24px/1.1 'IM Fell English SC',Georgia,serif;color:#fff1d2;background:#2f1d10;clip-path:polygon(0 0,100% 0,calc(100% - 9px) 50%,100% 100%,0 100%)}
#pipTalk .txt{margin:0;font-size:20px;font-weight:500;line-height:1.36;min-height:2.720em;color:var(--ink);text-wrap:pretty}#pipTalk .txt s{text-decoration:none;visibility:hidden}
#pipTalk .next{position:absolute;right:20px;bottom:16px;width:22px;height:16px;opacity:0;z-index:2}#pipTalk .next.on{opacity:1;animation:nBob .8s ease-in-out infinite}@keyframes nBob{50%{transform:translateY(4px)}}
#pipTalk .dots{position:absolute;left:0;right:0;bottom:17px;display:flex;justify-content:center;gap:7px}#pipTalk .dots i{width:7px;height:7px;transform:rotate(45deg);border:1.5px solid #8a6236}#pipTalk .dots i.on{background:#8a6236}
#pipTalk.sign .face,#pipTalk.sign .who{display:none}#pipTalk.sign .box{width:min(calc(100vw - 44px),520px);margin-left:calc(min(calc(100vw - 44px),520px)/-2);text-align:center;min-height:0;padding:26px 30px 34px;filter:drop-shadow(0 3px 0 #4a2a10) drop-shadow(0 6px 9px #1b12085c)}
#pipTalk.sign .box::before{background:repeating-linear-gradient(178deg,#e2b06c 0 26px,#d6a05a 26px 52px)}#pipTalk.sign .box::after{border-color:#5d351688}#pipTalk.sign .txt{font:400 24px/1.3 'IM Fell English SC',Georgia,serif;min-height:0;color:#2b1608}
/* a pin planted */
#pipPin{position:absolute;inset:0;pointer-events:auto;display:none}#pipPin.on{display:block}
#pipPin .card{position:absolute;left:50%;bottom:calc(26px + var(--sb));width:min(76vw,310px);margin-left:calc(min(76vw,310px)/-2);padding:16px 16px 16px;text-align:center;--torn:${torn(41, 16, 18, 5)}}
#pipPin canvas{display:block;margin:0 auto;max-width:100%;max-height:min(42vh,320px)}
#pipPin .n{display:flex;justify-content:center;align-items:center;gap:8px;margin-top:10px;font:400 25px/1 'IM Fell English SC',Georgia,serif}
#pipPin .n i{width:17px;height:17px;border-radius:50%;border:2.5px solid #6b4a2b}#pipPin .n i.on{background:radial-gradient(circle at 50% 50%,#2f1d10 0 22%,#e0aa3a 26%);border-color:#7a5a16}#pipPin .n i.new{animation:hGain .5s cubic-bezier(.2,1.6,.4,1)}
#pipPin p{margin:7px 0 0;font-size:17px;font-weight:500;line-height:1.3}
/* a laptop's keys, for the first minute */
#pipKeys{position:absolute;left:0;right:0;bottom:18px;display:none;justify-content:center;gap:16px;font-size:16px;font-weight:600;color:#fff6e0;opacity:0;transition:opacity .8s}
#pipKeys span{-webkit-text-stroke:4px #2b1b0e;paint-order:stroke fill}#pipKeys kbd{-webkit-text-stroke:0;margin-right:5px}body:not(.touch) #pipKeys{display:flex}#pipHud.hints #pipKeys{opacity:1}
/* out of the way while someone talks */
#pipHud.ringing #toast,#pipHud.ringing #promptBtn,#pipHud.ringing #pipGoal,#pipHud.ringing #pipBoss{opacity:0!important}
#pipHud.quiet #pad,#pipHud.quiet #promptBtn,#pipHud.quiet #pipGoal,#pipHud.quiet #pipKeys,#pipHud.quiet #toast{opacity:0!important;pointer-events:none;visibility:hidden}
#pipHud.quiet button:not(.live){pointer-events:none}body.quiet .pip-stick{opacity:0;pointer-events:none}
#gMap{transition:opacity .2s}body.quiet #gMap,body.quiet #gCard{opacity:0!important;pointer-events:none}body.quiet #gCard{transition:opacity .2s!important}
@media (max-width:359px){#pad{transform:scale(.88);transform-origin:100% 100%}}
@media (max-height:520px){#toast{bottom:calc(14px + var(--sb));max-width:min(calc(100vw - 480px),480px)}#pipHud #promptBtn{right:calc(80px + var(--sr));bottom:calc(208px + var(--sb))}
#pipFound{top:calc(10px + var(--st));padding:10px 18px 14px}#pipFound .pic{height:96px}
#pipTalk .box{min-height:122px;padding:26px 30px 24px 146px}#pipTalk .face{bottom:12px;left:18px;width:118px;height:118px}#pipTalk .who{left:142px}#pipTalk.sign .box{padding:24px 30px 34px}
}
@media (orientation:landscape){#pipPin .card{left:auto;right:calc(4vw + var(--sr));bottom:50%;transform:translateY(50%);width:min(34vw,400px);margin:0;padding:3vh 20px}#pipPin canvas{max-height:56vh;height:56vh;width:auto}}
@media (prefers-reduced-motion:reduce){#pipHud *{animation:none!important}}`;

  /* ---------- putting it on the page ---------- */
  let hudWas = null, coinShown = 0, coinT = 0, plusN = 0, plusT = 0;
  function mount(o) {
    game = o.game;
    const st = document.createElement('style'); st.id = 'pip-hud-css'; st.textContent = CSS + (typeof COIN_ART !== 'undefined' ? `.pipCoin{background-image:url(${COIN_ART})}` : '.pipCoin{background:#f2c14a}'); document.head.append(st);
    root = document.createElement('div'); root.id = 'pipHud';
    const btn = (id, face, ic, name, word) => `<button id="${id}" aria-label="${name}">${seal(face)}${icon(ic)}<em>${word}</em></button>`;
    root.innerHTML = `<div id="pipTL"><div id="hearts" role="img"></div><div id="coinBox"><i class="pipCoin"></i><span id="coins" aria-label="Coins">0</span><span id="coinPlus"></span></div></div>
<div id="pipGoal" hidden><button id="goalDial" aria-label="Your goal">${dialSvg()}</button><div id="goalDist"></div><div id="goalText" class="parch" role="status"></div></div>
<div id="pipBoss" hidden><b></b><div><i></i></div></div>
<div id="pipKeys">${[['W A S D', 'move'], ['Shift', 'run'], ['Space', 'jump'], ['J', 'sword'], ['K', 'roll'], ['L', 'dash'], ['E', 'item']].map(([k, t]) => `<div${t === 'item' ? ' id="keyItem" hidden' : ''}><kbd>${k}</kbd><span>${t}</span></div>`).join('')}</div>
<div id="toast" class="parch" role="status"></div><div id="pipFound" class="parch" role="status"><div class="pic"></div><b></b><span></span></div>
<div id="pad">${btn('atkBtn', 'or', 'sword', 'Attack', 'Attack')}${btn('jumpBtn', 'paper', 'jump', 'Jump', 'Jump')}${btn('rollBtn', 'paper', 'roll', 'Roll', 'Roll')}${btn('dashBtn', 'paper', 'dash', 'Dash', 'Dash')}
<button id="itemBtn" aria-label="Use item. Flick up to choose another" hidden>${seal('teal')}<span class="pic">${icon('item')}</span><span class="more" hidden></span></button></div>
<button id="promptBtn" class="parch" tabindex="-1"></button>
<div id="itemRing"></div>
<div id="pipTalk"><div class="box parch"><div class="face"></div><div class="who fell"></div><p class="txt" aria-live="polite"></p><div class="dots"></div><svg class="next" viewBox="0 0 22 16"><path d="M1 1h20L11 15z" fill="#d9621a" stroke="#2f1d10" stroke-width="2" stroke-linejoin="round"/></svg></div></div>
<div id="pipPin"><div class="card parch"><canvas></canvas><div class="n"></div><p></p></div></div>`;
    document.body.append(root);
    root.style.setProperty('--hsvg', `url("data:image/svg+xml,${encodeURIComponent(heartSvg(true).replace('<svg', '<svg xmlns="http://www.w3.org/2000/svg"'))}")`);
    hints = typeof J !== 'undefined' ? J.val('hints', 0) : 0;
    controls();
  }

  /* ---------- hearts and coins ---------- */
  function hud(h) {
    const el = $('hearts'); if (!el) return; const max = h.max || h.maxHearts || 3, was = hudWas || h;
    if (el.children.length !== max) { el.innerHTML = Array.from({ length: max }, () => '<i></i>').join(''); [...el.children].forEach(c => { c._on = undefined; }); }
    [...el.children].forEach((c, i) => { const on = i < h.hearts; if (c._on === on) return; const first = c._on === undefined; c._on = on; c.innerHTML = heartSvg(on); c.className = on ? 'on' : '';
      if (hudWas && (!first || i >= (was.max || 3))) { void c.offsetWidth; c.classList.add(on ? 'gain' : 'lost'); } });
    el.classList.toggle('last', h.hearts === 1 && max > 1); el.setAttribute('aria-label', h.hearts + ' of ' + max + ' hearts');
    if (hudWas && h.coins !== hudWas.coins) { const d = h.coins - hudWas.coins; plusN = plusT > 0 && Math.sign(d) === Math.sign(plusN) ? plusN + d : d; plusT = 1.4;
      if (Math.abs(plusN) > 1) { $('coinPlus').textContent = (plusN > 0 ? '+' : '−') + Math.abs(plusN); $('coinPlus').classList.add('on'); }
      const b = $('coinBox'); b.classList.remove('bump'); void b.offsetWidth; b.classList.add('bump'); }
    if (!hudWas) { coinShown = h.coins; $('coins').textContent = h.coins; }
    hudWas = { ...h, max };
    if (typeof J !== 'undefined' && h.coins >= 40 && !J.has('told.shop') && has('met.bramble')) { J.set('told.shop'); say('That\'s 40 coins. Bramble\'s pack is worth a look!'); }
  }
  function counters(dt) {
    if (!hudWas) return;
    if (coinShown !== hudWas.coins) { coinT += dt * Math.max(14, Math.abs(hudWas.coins - coinShown) * 3); const n = Math.floor(coinT); if (n) { coinT -= n; const d = hudWas.coins - coinShown; coinShown += Math.sign(d) * Math.min(n, Math.abs(d)); $('coins').textContent = coinShown; } }
    if (plusT > 0 && (plusT -= dt) <= 0) $('coinPlus').classList.remove('on');
  }

  /* ---------- the buttons ---------- */
  const down = (el, fn, up) => { el.addEventListener('pointerdown', e => { e.preventDefault(); if (busy()) return; try { el.setPointerCapture(e.pointerId); } catch (x) { /* a pointer that is already gone */ } el.classList.add('down'); fn(e); });
    const end = e => { if (!el.classList.contains('down')) return; el.classList.remove('down'); up?.(e); }; el.addEventListener('pointerup', end); el.addEventListener('pointercancel', end); el.addEventListener('lostpointercapture', end); el.addEventListener('contextmenu', e => e.preventDefault()); };
  const foeNear = () => { const W = game.world, p = W.pip.position; for (const f of W.foes) if (f.m.visible && f.poof === undefined && Math.hypot(f.m.position.x - p.x, f.m.position.z - p.z) < 5 && Math.abs(f.m.position.y - p.y) < 3) return true; return false; };
  // Attack talks, reads and opens too, when there is nobody to fight. (A chest or a post is worked by the swing itself.)
  const talkFirst = () => prompt && /^(Talk|Read|Shop)$/.test(prompt.label) && !foeNear() && act();
  const HOLD = new Set(['thistle_shield', 'gale_feather']);   // items that work for as long as the button is held
  let itemDown = null, items = [], cur = null, itemT = 0;
  function controls() {
    down($('atkBtn'), () => { if (!talkFirst()) game.attack(); });
    down($('jumpBtn'), () => game.jump(), () => game.jumpEnd?.()); down($('rollBtn'), () => game.roll()); down($('dashBtn'), () => game.dash());
    // the item button: hold-items start at once and stop on release; the others go on a quick tap. A flick upward (or a
    // long press, for an item that isn't held) opens the ring of everything Pip owns
    const ib = $('itemBtn');
    down(ib, e => { itemDown = { x: e.clientX, y: e.clientY, t: 0, at: e.timeStamp, hold: cur && HOLD.has(cur.k), done: false }; if (itemDown.hold) game.use?.(); }, () => { const d = itemDown; itemDown = null; if (!d || d.done) return; if (d.hold) game.useEnd?.(); else { game.use?.(); game.useEnd?.(); } });
    ib.addEventListener('pointermove', e => { const d = itemDown; if (!d || d.done) return; const up = d.y - e.clientY; if (up > 34 && up > Math.abs(e.clientX - d.x) && (!d.hold || e.timeStamp - d.at < 350)) openRing(); });   // (a thumb that drifts while it holds the feather or the shield keeps holding)
    $('itemRing').addEventListener('pointerdown', e => { e.preventDefault(); const b = e.target.closest('.ringIt'); if (b) pick(b.dataset.k); closeRing(); });
    $('promptBtn').addEventListener('pointerdown', e => { e.preventDefault(); e.stopPropagation(); act(); });
    $('goalDial').addEventListener('pointerdown', e => { e.preventDefault(); if (goalNow) goalT = 5; });
    $('pipTalk').addEventListener('pointerdown', e => { e.preventDefault(); nextLine(); });
    $('pipPin').addEventListener('pointerdown', e => { e.preventDefault(); skipPin(); });
    document.addEventListener('keydown', e => {
      if (document.body.classList.contains('gTitle') || holds.size && !talk && !pinS) return; const k = e.key.toLowerCase(), go = k === 'e' || k === 'enter', stop = () => { e.preventDefault(); e.stopPropagation(); };
      if (e.target.closest?.('button') && k === 'enter') return;
      if (talk) { stop(); if (!e.repeat && (go || k === ' ' || k === 'j' || k === 'escape')) nextLine(); return; }
      if (pinS) { stop(); if (!e.repeat) skipPin(); return; }
      if ($('itemRing').classList.contains('on')) { const n = +k; if (n >= 1 && n <= items.length) { stop(); pick(items[n - 1].k); closeRing(); } else if (k === 'escape') { stop(); closeRing(); } return; }
      if (e.repeat) return;
      if (go && prompt) { stop(); act(); } else if (k === 'j' && prompt && talkFirst()) stop();
    }, true);
  }
  function openRing() { if (items.length < 2) return; const d = itemDown; if (d) { d.done = true; if (d.hold) game.useEnd?.(); } $('itemBtn').classList.remove('down');
    // a ring round Pip, in the middle of the view, clear of both thumbs
    const r = $('itemRing'), n = items.length, w = innerWidth, h = innerHeight, R = Math.min(150, w * .32, h * .3), sz = 76;
    r.innerHTML = items.map((it, i) => { const a = i / n * Math.PI * 2 - Math.PI / 2; return `<button class="ringIt live" data-k="${it.k}" aria-label="${it.name}" style="left:${(w / 2 + Math.cos(a) * R * (w > h ? 1.35 : 1) - sz / 2).toFixed(0)}px;top:${(h * .46 + Math.sin(a) * R - sz / 2).toFixed(0)}px;animation-delay:${i * 35}ms">${seal(cur && it.k === cur.k ? 'or' : 'paper')}<i data-pic="${it.k}"></i><span>${it.name}</span></button>`; }).join('');
    r.classList.add('on'); root.classList.add('ringing'); fillPics(); }
  function closeRing() { $('itemRing').classList.remove('on'); root.classList.remove('ringing'); }
  function pick(k) { if (typeof COMBAT !== 'undefined') COMBAT.equip?.(k); itemT = 0; SND('sign', { gain: .6 }); }
  function itemTick(dt) {
    if (itemDown && !itemDown.done && !itemDown.hold && (itemDown.t += dt) > .45) openRing();
    if ((itemT -= dt) > 0) return; itemT = .2;
    items = typeof COMBAT !== 'undefined' && COMBAT.items ? COMBAT.items() || [] : []; const b = $('itemBtn');
    const e = items.length ? items.find(i => i.on) || items[0] : null, was = cur; cur = e;
    b.hidden = $('keyItem').hidden = !e; if (!e) return; b.classList.toggle('shut', e.ready === false); b.classList.toggle('live', !!e.active); b.style.setProperty('--cool', Math.round((e.cool || 0) * 100) + '%');
    if (!was || was.k !== e.k) { b.querySelector('.pic').dataset.pic = e.k; b.querySelector('.pic').innerHTML = icon('item'); b.setAttribute('aria-label', 'Use the ' + e.name + '. Flick up to choose another'); fillPics(); }
    const m = b.querySelector('.more'); m.hidden = items.length < 2; m.textContent = items.length;
    if (items.length > 1 && typeof J !== 'undefined' && !J.has('told.ring')) { J.set('told.ring'); say(document.body.classList.contains('touch') ? 'Flick up from the item button to choose another item.' : 'Press R to change the item in hand.'); }
  }

  /* ---------- the context button ---------- */
  let prompt = null, own = null, promptT = 0;
  function showPrompt(p) { const b = $('promptBtn'), was = prompt; prompt = p;
    if (p && (!was || was.label !== p.label)) b.innerHTML = `<i class="rnd">${seal('or')}${icon(p.icon || p.label.toLowerCase())}</i>` + `<span>${p.label}</span><kbd>E</kbd>`;
    if (!!was !== !!p) b.classList.toggle('on', !!p); }
  function act() { if (!prompt || busy()) return false; const p = prompt; showPrompt(null); promptT = .25; p.act(); return true; }

  /* ---------- short lines ---------- */
  const Q = []; let toastT = 0, toastGap = 0;
  function say(text, who) { text = String(text); if (Q.some(q => q.text === text) || (toastT > 0 && $('toast').dataset.t === text)) return; if (Q.length > 3) Q.shift(); Q.push({ text, who }); }
  function toasts(dt) {
    if (toastT > 0) { toastT -= dt * (Q.length > 1 ? 1.6 : 1); if (toastT <= 0) { $('toast').classList.remove('on'); toastGap = .25; } return; }
    if ((toastGap -= dt) > 0 || !Q.length || busy() || foundT > 0 || (typeof SKYRACE !== 'undefined' && SKYRACE.on)) return; const { text, who } = Q.shift(), t = $('toast'); t.dataset.t = text; t.textContent = '';
    if (who) { const b = document.createElement('b'); b.textContent = who; t.append(b); } t.append(text); t.classList.add('on'); toastT = 1.9 + text.length * .042; }

  /* ---------- a key item ---------- */
  const WHAT = { spyglass: 'It fits the brass survey pins on every high place.', conch_horn: 'It calls down the drawbridge, and wakes what sleeps.', thistle_shield: 'It turns away spit, spikes and falling water.', gale_feather: 'It lets Pip float down on the wind.',
    map_fragment: 'A torn corner of the old Atlas, with one star on it.', ember_acorn: 'It keeps a small fire inside.', glowcap_lantern: 'It shows what is drawn only in light.', star_compass: 'It points at things no map shows.' };
  let foundT = 0; const FQ = [];
  function found(k, name) { FQ.push([k, name]); }
  function foundTick(dt) {
    const el = $('pipFound');
    if (foundT > 0) { if ((foundT -= dt) <= 0) { el.classList.remove('on'); toastGap = .3; const it = items.find(i => i.k === el.querySelector('.pic').dataset.pic); if (it && it.hint) say(it.hint); } return; }
    if (!FQ.length || busy()) return; const [k, name] = FQ.shift(); el.querySelector('.pic').innerHTML = ''; el.querySelector('.pic').dataset.pic = k; el.querySelector('b').textContent = name; el.querySelector('span').textContent = WHAT[k] || ''; fillPics(); el.classList.add('on'); foundT = 4.2; }

  /* ---------- pictures of items, from their own 3D models ---------- */
  const PICS = {}, MODEL = {};
  // a model's picture can be taken once the pictures painted on it have loaded
  const loaded = m => { let ok = true; m.traverse(o => { for (const mt of [].concat(o.material || [])) for (const t of [mt.map, mt.emissiveMap]) if (t && !(t.image && (t.image.width || t.image.videoWidth) && t.image.complete !== false)) ok = false; }); return ok; };
  function shoot(m, o = {}) { const b = new THREE.Box3().setFromObject(m), s = b.getSize(new V3()), c = b.getCenter(new V3()); return game.snapshot(m, { px: 192, smooth: true, half: Math.max(s.x, s.y, s.z * .6) * .56, lookX: c.x, lookY: c.y, tilt: 12, ...o }); }
  function pic(k) { if (PICS[k]) return PICS[k]; if (MODEL[k] === null) return null;
    try { const m = MODEL[k] ||= (() => { const real = MODELS['make' + k.replace(/(^|_)(\w)/g, (_, a, c) => c.toUpperCase())]; let m = null; try { m = real && real(); } catch (e) { /* this page does not carry its paint: the simple one, then */ } m ||= PIECES.MAKE[k](); m.rotation.y = -.5; return m; })(); if (!loaded(m)) return null; return PICS[k] = shoot(m); } catch (e) { MODEL[k] = null; return null; } }
  const copy = c => { const d = document.createElement('canvas'); d.width = c.width; d.height = c.height; d.getContext('2d').drawImage(c, 0, 0); return d; };
  let picWait = [];
  function fillPics() { picWait = [...document.querySelectorAll('[data-pic]')].filter(el => { if (el.dataset.pic === el._pic && el.querySelector('canvas')) return false; const c = pic(el.dataset.pic); if (!c) return MODEL[el.dataset.pic] !== null; el.innerHTML = ''; el.append(copy(c)); el._pic = el.dataset.pic; return false; }); }

  /* ---------- the talking box ---------- */
  // where a head is, for someone who does not stand upright: how far down from the top of the model the picture's middle is and
  // half its height (in parts of the model's height), the turn, and how far forward the head reaches (in parts of its length)
  const HEAD = { shellback: { at: .66, half: .4, turn: .7, fwd: .78 }, callisto: { at: .2, half: .17 }, europa: { at: .17, half: .17 } };
  const FACES = {};
  const HILLS = `<svg class="hills" viewBox="0 0 100 100"><polygon points="${STICK.poly(16, 50, .5)}" fill="#8fd3e0"/><path d="M0 0h100L60 34z" fill="#a9e0e6"/><path d="M4 62L26 40 44 58 70 34 96 62V74L50 80 4 74z" fill="#5fae9c"/><path d="M26 40L44 58 30 70 4 62z" fill="#7cc4a4"/><path d="M4 70L40 60 96 72 84 90 50 100 16 90z" fill="#7fae3f"/><path d="M40 60L96 72 84 90 50 100z" fill="#5f9234"/></svg>`;
  function portrait(n) {
    if (FACES[n.id]) return FACES[n.id]; const m = n.m; if (!loaded(m)) return null;
    const r = m.rotation.y; m.rotation.y = 0; m.updateMatrixWorld(true); const b = new THREE.Box3().setFromObject(m); m.rotation.y = r; const h = b.max.y - b.min.y, H = HEAD[String(n.id).split('.')[0]] || {}, half = h * (H.half ?? .27);
    const tn = H.turn ?? .42, c = game.snapshot(m, { px: 256, smooth: true, live: true, half, lookX: H.fwd ? Math.sin(tn) * (b.max.z - m.position.z) * H.fwd : 0, lookY: b.max.y - m.position.y - h * (H.at ?? .27), tilt: 6, turn: tn }); return FACES[n.id] = c;
  }
  let talk = null;
  function talkOpen(o) {
    if (!o.lines || !o.lines.length) { o.done?.(); return; }
    talk = { ...o, k: -1, n: 0, t: 0, open: clock, shot: 0 }; quiet(true); showPrompt(null); closeRing(); $('goalText').classList.remove('on');
    const el = $('pipTalk'); el.classList.add('on'); el.classList.toggle('sign', !!o.sign);
    el.querySelector('.who').textContent = o.name || ''; const f = el.querySelector('.face'); f.innerHTML = '';
    if (!o.sign) { f.innerHTML = `<svg viewBox="0 0 100 100" style="position:absolute;inset:0"><polygon points="${STICK.poly(16, 50, .5)}" fill="${K.i}"/>${STICK.bezel(16, 39, 47, .5)}</svg>${HILLS}`; const c = o.npc && portrait(o.npc); if (c) f.append(copy(c)); else if (o.npc) talk.face = f; }
    turn();
  }
  function turn() { const T = talk; T.k++; T.n = 0; T.t = 0; T.text = T.lines[T.k]; T.line?.(T.k); $('pipTalk').querySelector('.next').classList.remove('on');
    $('pipTalk').querySelector('.dots').innerHTML = T.lines.length > 1 ? T.lines.map((_, i) => `<i class="${i <= T.k ? 'on' : ''}"></i>`).join('') : ''; type(0); }
  function type(n) { const p = $('pipTalk').querySelector('.txt'), T = talk; p.textContent = T.text.slice(0, n); if (n < T.text.length) { const s = document.createElement('s'); s.textContent = T.text.slice(n); p.append(s); } }
  function nextLine() { const T = talk; if (!T || clock - T.open < .18) return; if (T.n < T.text.length) { T.n = T.text.length; type(T.n); $('pipTalk').querySelector('.next').classList.add('on'); return; }
    if (T.k < T.lines.length - 1) { turn(); return; } talk = null; $('pipTalk').classList.remove('on'); quiet(false); promptT = .7; T.done?.(); }   // (a moment before the button comes back, so mashing it does not start the talk again)
  const CPS = 46, shotP = new V3(), shotL = new V3(), shot = { pos: shotP, look: shotL, k: 0, fog: 0 };
  function talkTick(dt, W, cam) {
    const T = talk;
    if (T) { if (T.face && T.npc) { const c = portrait(T.npc); if (c) { T.face.append(copy(c)); T.face = null; } }
      if (T.n < T.text.length) { T.t += dt * CPS; let n = T.n; while (T.t >= 1 && n < T.text.length) { const ch = T.text[n++]; T.t -= /[.!?]/.test(ch) ? 9 : ch === ',' ? 5 : 1; } if (n !== T.n) { T.n = n; type(n); if (n >= T.text.length) $('pipTalk').querySelector('.next').classList.add('on'); } } }
    // the camera leans in a little on the two of them, and back out again; they stand in the upper half, clear of the box
    if (pinS) return; const on = T && T.npc ? 1 : 0; if (on) shotNpc = T.npc; shot.k0 = clamp((shot.k0 || 0) + (on ? dt / .7 : -dt / .5), 0, 1);
    if (shot.k0 <= 0 || !shotNpc) { if (W.shotCam === shot) { W.shotCam = null; const sw = W.pip.userData.J.sword; if (sw) sw.visible = true; } return; }
    const p = W.pip.position, q = shotNpc.m.position, e = cam.matrixWorld.elements, l = Math.hypot(e[8], e[10]) || 1, mx = (p.x + q.x) / 2, mz = (p.z + q.z) / 2, my = Math.max(W.py, q.y), tall = innerHeight > innerWidth;
    if (on && !shot.dir) sideOf(W, p, q, mx, my, mz, [e[8] / l, e[10] / l], tall); const [dx, dz, far] = shot.dir || [0, 1, 8], up = .62;
    shotP.set(mx + dx * far, my + 1.3 + far * .2 * up, mz + dz * far); { const g = W.surfAt(clamp(shotP.x, 0, W.size[0] - .01), clamp(shotP.z, 0, W.size[1] - .01)); if (g < 90) shotP.y = Math.max(shotP.y, g + 1); }
    // they turn to each other, and Pip puts his sword away
    { const sw = W.pip.userData.J.sword; if (sw) sw.visible = !on; }
    if (on) { const y = Math.atan2(q.x - p.x, q.z - p.z), r = W.pip.rotation; r.y += Math.atan2(Math.sin(y - r.y), Math.cos(y - r.y)) * Math.min(1, dt * 9); }
    shotL.set(mx, my + (tall ? .1 : .5), mz); shot.k = smooth(shot.k0); shot.fog = 0; shot.who = on ? shotNpc.m.position : null; W.shotCam = shot; if (!on && shot.k0 <= .01) shot.dir = null;
  }
  let shotNpc = null;
  /* where to stand to see both of them: past Pip's shoulder, to whichever side is open and nearest to where the camera
     already was. A side is open when neither land nor anything built stands between it and either face (shared/view.js);
     leaves in the way melt, as they always do. */
  function sideOf(W, p, q, mx, my, mz, now, tall) {
    const ax = p.x - q.x, az = p.z - q.z, base = Math.atan2(ax, az);
    let best = null; const R = tall ? 8.6 : 6.6;
    for (const f of [1, .78, .6]) { for (const t of [.85, -.85, 1.15, -1.15, .5, -.5, 1.5, -1.5]) { const a = base + t, dx = Math.sin(a), dz = Math.cos(a), far = R * f, x = mx + dx * far, y = my + 1.3 + far * .124, z = mz + dz * far; let open = 2;
        if (x < 1 || z < 1 || x > W.size[0] - 1 || z > W.size[1] - 1) continue;
        for (const t2 of [1, .75, .5, .3]) { const g = W.surfAt(mx + dx * far * t2, mz + dz * far * t2); if (g > my + 1.1 + far * t2 * .124) open = 0; } if (!open) continue;
        if (!VIEW.sees(W, x, y, z, p.x, W.py + 1.9, p.z)) open--; if (!VIEW.sees(W, x, y, z, q.x, q.y + 1.9, q.z)) open--;
        const score = open * 10 + (dx * now[0] + dz * now[1]) * 1.2 - Math.abs(Math.abs(t) - .85) * 1.5; if (!best || score > best[0]) best = [score, dx, dz, far, open]; }
      if (best && best[4] === 2) break; }
    shot.dir = best ? best.slice(1, 4) : [...now, R * .6];
  }
  const quiet = on => { root.classList.toggle('quiet', on); document.body.classList.toggle('quiet', on); game.setStick(0, 0); };

  /* ---------- a hail: a small golden "!" over someone Pip has not spoken to yet ---------- */
  let hail = null, hailT = 0, hailN = null;
  function hailTick(dt, W) {
    if ((hailT -= dt) <= 0) { hailT = .3; hailN = null; let bd = 22; const p = W.pip.position;
      for (const n of W.npcs || []) { const d = Math.hypot(n.m.position.x - p.x, n.m.position.z - p.z); n.m.userData.must = d < 16;   // (someone this close is always drawn, however full the picture is)
        if (!n.lines.length || !n.m.visible) continue;
        if (d < 8 && n.hello && !n.waved) { n.waved = true; n.m.userData.play?.(n.hello); }
        const st = n.when && typeof J !== 'undefined' ? J.linesFor(n).key : 'first', fresh = n.told !== st && !(st === 'first' && has('met.' + n.id)); if (d < bd && fresh && Math.abs(n.m.position.y - W.py) < 14) { bd = d; hailN = n; } } }
    const on = hailN && !busy(); if (!on) { if (hail) hail.visible = false; return; }
    if (!hail || hail.userData.W !== W) { const b = new MODELS.B(9), gold = (c, n) => n.x < -.2 || n.y > .7 ? 0xffe58a : n.x > .4 ? 0xd08a18 : 0xf7bd30; b.add(new THREE.CylinderGeometry(.17, .085, .52, 6), 0xf7bd30, { pos: [0, .5, 0], shade: gold, vary: 0 }); b.add(new THREE.OctahedronGeometry(.13), 0xf7bd30, { pos: [0, .06, 0], shade: gold, vary: 0 });
      hail = b.mesh(new THREE.MeshBasicMaterial({ vertexColors: true })); hail.userData.W = W; W.group.add(hail); }
    const n = hailN; if (n.top === undefined) { const b = new THREE.Box3().setFromObject(n.m); n.top = clamp(b.max.y - n.m.position.y, 1, 6); }
    hail.visible = true; hail.position.set(n.m.position.x, n.m.position.y + n.top + .25 + Math.abs(Math.sin(clock * 3)) * .22, n.m.position.z); hail.rotation.y = clock * 1.8;
  }

  /* ---------- a foe about to strike from outside the picture: a red mark at the edge, on its side ---------- */
  const EDGE = [null, null], vEdge = new V3();
  function edgeTick(W, cam) {
    let k = 0; if (!busy()) for (const f of W.foes) { if (k > 1) break; if (!f.commit || !f.m.visible || !(f.unseen > 0) || f.poof !== undefined) continue;
      vEdge.copy(f.m.position); vEdge.y += 1; vEdge.applyMatrix4(cam.matrixWorldInverse); const w = innerWidth, h = innerHeight, tall = h > w; let x = vEdge.x, y = tall ? vEdge.y * .4 : vEdge.y; if (vEdge.z > 0) y = -Math.abs(vEdge.z) * .5; const X = w / 2 - 34, up = h * .3, dn = h * (tall ? .16 : .3), l = Math.max(Math.abs(x) / X, y > 0 ? y / up : -y / dn) || 1; x /= l; y /= l;
      const el = EDGE[k] ||= (() => { const d = document.createElement('div'); d.className = 'edge'; d.innerHTML = '<svg viewBox="0 0 48 48"><path d="M24 3l17 30-17-7-17 7z" fill="#e2341f" stroke="#fff3e2" stroke-width="4" stroke-linejoin="round" paint-order="stroke"/></svg>'; root.append(d); return d; })();
      el.style.transform = `translate(${(w / 2 + x).toFixed(0)}px,${(h * .44 - y).toFixed(0)}px) rotate(${Math.atan2(x, y).toFixed(2)}rad)`; if (!el._on) { el._on = true; el.style.display = 'block'; } k++; }
    for (; k < 2; k++) if (EDGE[k] && EDGE[k]._on) { EDGE[k]._on = false; EDGE[k].style.display = 'none'; } }

  /* ---------- the goal pointer ---------- */
  function dialSvg() { return `<svg viewBox="0 0 100 100"><polygon points="${STICK.poly(16, 50, .5)}" fill="${K.i}"/>${STICK.bezel(16, 40, 47.5, .5)}<polygon points="${STICK.poly(16, 40, .5)}" fill="#f6e8c8"/><path d="M50 12v7M50 81v7M12 50h7M81 50h7" stroke="#8a6236" stroke-width="3"/><g id="goalChests"></g>
<g id="goalNeedle"><path d="M50 17L62 58 50 50z" fill="#a8261f"/><path d="M50 17L38 58 50 50z" fill="#ea5a3c"/><path d="M50 17L62 58 50 50 38 58z" fill="none" stroke="${K.i}" stroke-width="3.2" stroke-linejoin="round"/></g><circle cx="50" cy="52" r="4.5" fill="${K.gold}" stroke="${K.i}" stroke-width="2"/></svg>`; }
  let goalNow = null, goalT = 0, pointer = true, ang = 0, distT = 0, chestsOn = false;
  let ownGoal = false;
  // someone else's goal (a race, a level's own moment) stands in front of the journey's until it is taken away again
  function goal(text, target) { if (!text) { ownGoal = false; if (typeof GOALS !== 'undefined') GOALS.again(); else plan(null); return; } ownGoal = true; plan(text, target); }
  function plan(text, target) { if (!text) { goalNow = null; $('pipGoal').hidden = true; return; } const was = goalNow; goalNow = { text, target: target || null };
    if (!was || was.text !== text) { $('goalText').textContent = text; goalT = 6; if (was) SND('map_pin', { gain: .5 }); } $('pipGoal').hidden = !pointer; }
  const TRI = up => `<svg viewBox="0 0 10 10" aria-label="${up ? 'above' : 'below'}"><path d="${up ? 'M5 1l4.5 8h-9z' : 'M5 9L.5 1h9z'}"/></svg>`;
  const bearing = (cam, dx, dz) => { const e = cam.matrixWorld.elements, l = Math.hypot(e[8], e[10]) || 1; return Math.atan2(dx * e[0] + dz * e[2], -(dx * e[8] + dz * e[10]) / l); };
  function goalTick(dt, W, cam) {
    const el = $('goalText'), show = goalT > 0 && goalNow && $('pipBoss').hidden && pointer && !busy() && foundT <= 0; if (show) goalT -= dt; if (el.classList.contains('on') !== !!show) el.classList.toggle('on', !!show);
    if (!goalNow || !pointer) return; const p = W.pip.position, T = goalNow.target, nd = $('goalNeedle');
    if (T) { const a = bearing(cam, T.x - p.x, T.z - p.z), near = Math.hypot(T.x - p.x, T.z - p.z) < 2.5; const want = near ? ang + dt * 3 : a; ang += Math.atan2(Math.sin(want - ang), Math.cos(want - ang)) * Math.min(1, dt * 9); nd.setAttribute('transform', `rotate(${(ang * 57.2958).toFixed(1)} 50 50)`); }
    if ((distT -= dt) > 0) return; distT = .2; nd.style.display = T ? '' : 'none'; const D = $('goalDist'); D.style.display = T ? '' : 'none';
    if (T) { const d = Math.hypot(T.x - p.x, T.z - p.z), dy = (T.y ?? W.py) - W.py, s = Math.round(d) + ' m' + (d < 60 && Math.abs(dy) > 3 ? (dy > 0 ? 'u' : 'd') : ''); if (D._s !== s) { D._s = s; D.innerHTML = (d < 2.5 && Math.abs(dy) < 3 ? 'here' : Math.round(d) + ' m') + (d < 60 && Math.abs(dy) > 3 ? TRI(dy > 0) : ''); } }
    // with the Trail Map from Bramble's shop, every chest still shut is a gold mark on the rim (hidden ones too)
    const G = $('goalChests'), list = W.trailMap ? W.chests.filter(c => !c.opened) : []; if (list.length || chestsOn) { chestsOn = list.length > 0;
      G.innerHTML = list.map(c => { const a = bearing(cam, c.m.position.x - p.x, c.m.position.z - p.z), d = Math.hypot(c.m.position.x - p.x, c.m.position.z - p.z), r = d < 30 ? 9 : 6; return `<rect x="${50 - r / 2}" y="${9 - r / 2}" width="${r}" height="${r}" fill="${K.gold}" stroke="${K.i}" stroke-width="2" transform="rotate(${(a * 57.2958).toFixed(0)} 50 50)"/>`; }).join(''); }
  }
  function boss(b) { const el = $('pipBoss'); el.hidden = !b; if (!b) return; if (el.firstElementChild.textContent !== b.name) el.firstElementChild.textContent = b.name; el.querySelector('i').style.transform = `scaleX(${clamp(b.k, 0, 1)})`; }

  /* ---------- a survey pin planted: this is what a cartographer is for ----------
     Pip sets the spyglass; the view climbs high over the level; on a sheet of parchment the part of the map round this
     pin draws itself in; a third of three stamps on. A tap ends it early. */
  let pinS = null; const PIN_T = 4.3, PIN_OUT = .7;
  function pin(o) {
    const c = $('pipPin').querySelector('canvas'), g = c.getContext('2d'), W = game.world, level = o.level, all = (typeof FINDS !== 'undefined' ? FINDS.pins : []).filter(p => p.level === level);
    pinS = { ...o, t: 0, T: 0, all, W, drawn: -1, sheet: null, stamped: false }; quiet(true); showPrompt(null); goalT = 0;
    if (typeof MODELS !== 'undefined') MODELS.pipPlay(W.pip, 'plant'); SND('map_pin');
    const L = window.__GAME && window.__GAME.cur, url = window.__GAME && window.__GAME.sheets && window.__GAME.sheets[L], im = new Image(), S = pinS;
    c.width = 300; c.height = 300; g.clearRect(0, 0, 300, 300);
    im.onload = () => { if (pinS !== S) return; S.sheet = im; c.width = im.width; c.height = im.height; inkMask(S, im); }; im.src = url || inkSheet(W, 300);
    const el = $('pipPin'); el.querySelector('.n').innerHTML = [1, 2, 3].map(i => `<i class="${i < o.k ? 'on' : ''}"></i>`).join('') + `<span>${o.k} of 3</span>`;
    el.querySelector('p').textContent = o.k >= 3 ? 'The blot wipes away, and an X marks a spot.' : 'The map inks in all round.';
    S.pos = new V3(); S.look = new V3(); S.dir = null;
  }
  // when each dot of the sheet is inked: 0 already (round a pin planted before), .05 to 1 as this pin's ink spreads, 9 not yet
  function inkMask(S, im) {
    const w = im.width, h = im.height, sx = S.W.size[0] / w, sz = S.W.size[1] / h, a = new Float32Array(w * h), c = document.createElement('canvas'); c.width = w; c.height = h; const g = c.getContext('2d', { willReadFrequently: true }); g.drawImage(im, 0, 0);
    const all = S.all.length ? S.all : [{ x: S.x, z: S.z, n: S.n }], me = all.findIndex(p => p.n === S.n), done = all.map((p, i) => i !== me && has(p.flag)); let far = 1;
    const wob = (i, j) => Math.sin(i * .11 + Math.sin(j * .07) * 2) * 5 + Math.sin(j * .13 + Math.sin(i * .09) * 2) * 5 + Math.sin((i + j) * .31) * 1.5;
    for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) { let b = 1e9, bi = 0; for (let k = 0; k < all.length; k++) { const d = Math.hypot((i + .5) - all[k].x / sx, (j + .5) - all[k].z / sz) + wob(i + k * 31, j - k * 17) * .5; if (d < b) { b = d; bi = k; } }
      const v = bi === me ? Math.max(1, Math.hypot(i - S.x / sx, j - S.z / sz) + wob(i, j)) : done[bi] ? 0 : -1; a[j * w + i] = v; if (v > far) far = v; }
    for (let i = 0; i < a.length; i++) a[i] = a[i] < 0 ? 9 : a[i] / far; S.mask = a; S.src = g.getImageData(0, 0, w, h); S.out = g.createImageData(w, h); S.px = [S.x / sx, S.z / sz]; S.X = S.k >= 3 && typeof FINDS !== 'undefined' ? FINDS.digs.filter(d => d.level === S.level).map(d => [d.x / sx, d.z / sz])[0] : null;
  }
  function inkDraw(S, q) {
    const { mask, src, out } = S, s = src.data, d = out.data, w = out.width, P = [240, 226, 192], IN = [44, 28, 14];
    for (let i = 0, k = 0; i < mask.length; i++, k += 4) { const m = mask[i], e = (q - m) * 14; let r, g, b;
      if (m === 0 || e > 1) { r = s[k]; g = s[k + 1]; b = s[k + 2]; }
      else if (e > 0) { const wet = 1 - e, dark = s[k] + s[k + 1] + s[k + 2] < 330 ? 0 : wet * .42; r = s[k] + (IN[0] - s[k]) * dark; g = s[k + 1] + (IN[1] - s[k + 1]) * dark; b = s[k + 2] + (IN[2] - s[k + 2]) * dark; if (e < .16) { r = 62; g = 40; b = 22; } }   // the wet front of the ink, dark at its edge
      else { const n = (Math.imul(i + 11, 2654435761) >>> 29) - 4; r = P[0] + n; g = P[1] + n; b = P[2] + n; }
      d[k] = r; d[k + 1] = g; d[k + 2] = b; d[k + 3] = 255; }
    const c = $('pipPin').querySelector('canvas'), g = c.getContext('2d'); g.putImageData(out, 0, 0);
    g.strokeStyle = '#3b2716'; g.lineWidth = 2; g.strokeRect(1, 1, w - 2, out.height - 2);
    // the pin itself lands with a ring; the third one shows the X
    const u = clamp(q * 4, 0, 1); g.beginPath(); g.arc(S.px[0], S.px[1], 6 + (1 - u) * 26, 0, 7); g.strokeStyle = `rgba(168,38,31,${u})`; g.lineWidth = 3; g.stroke();
    if (S.X && q > .82) { const v = clamp((q - .82) / .18, 0, 1), [x, y] = S.X, r = 9; g.strokeStyle = '#a8261f'; g.lineWidth = 5; g.lineCap = 'round'; g.beginPath(); g.moveTo(x - r, y - r); g.lineTo(x - r + 2 * r * Math.min(1, v * 2), y - r + 2 * r * Math.min(1, v * 2)); if (v > .5) { g.moveTo(x + r, y - r); g.lineTo(x + r - 2 * r * (v * 2 - 1), y - r + 2 * r * (v * 2 - 1)); } g.stroke(); }
  }
  function skipPin() { if (pinS && pinS.t > .4 && pinS.t < PIN_T - PIN_OUT) pinS.t = PIN_T - PIN_OUT; }
  function pinTick(dt, W, cam) {
    const S = pinS; if (!S) return; if (S.W !== W) { endPin(); return; }
    S.t += dt; const t = S.t, k = smooth((t - .35) / 1) * (1 - smooth((t - (PIN_T - PIN_OUT)) / PIN_OUT));
    if (!S.dir) { const e = cam.matrixWorld.elements, l = Math.hypot(e[8], e[10]) || 1; S.a0 = Math.atan2(e[8] / l, e[10] / l); S.dir = true;
      // swing round so the level lies ahead, not its edge (at most a third of a turn, so the view never spins)
      const to = Math.atan2(S.x - W.size[0] / 2, S.z - W.size[1] / 2) - S.a0; S.turn = clamp(Math.atan2(Math.sin(to), Math.cos(to)), -2.1, 2.1); }
    // high over the level, turning slowly; the pin sits in the part of the screen the parchment leaves free
    const tall = innerHeight > innerWidth, big = Math.max(...W.size), up = clamp(big * .3, 46, 84), out = up * .95, a = S.a0 + S.turn * smooth((t - .3) / 1.3) + (t - 1) * .08, sx = Math.sin(a), cz = Math.cos(a);
    S.pos.set(clamp(S.x + sx * out, 5, W.size[0] - 5), S.y + up, clamp(S.z + cz * out, 5, W.size[1] - 5));   // (inside the level, so the woods round it never stand in the way)
    const g = W.surfAt(S.pos.x, S.pos.z); if (g < 90) S.pos.y = Math.max(S.pos.y, g + 26);
    const on1 = tall ? -.14 : .3, side = tall ? 0 : .34; S.look.set(S.x - sx * up * on1 + cz * up * side, S.y, S.z - cz * up * on1 - sx * up * side);
    S.k_ = k; S.cam ||= { pos: S.pos, look: S.look, k: 0, fog: Math.max(260, big * 1.5) }; S.cam.k = k; W.shotCam = S.cam;
    const el = $('pipPin'), on = t > .75 && t < PIN_T - PIN_OUT * .7; if (on !== el.classList.contains('on')) { el.classList.toggle('on', on); if (on) SND('map_draw'); }
    if (S.mask && on) { const q = clamp((t - 1) / 1.9, 0, 1), f = Math.floor(q * 60); if (f !== S.drawn) { S.drawn = f; inkDraw(S, q); } }
    if (!S.stamped && t > 2.5) { S.stamped = true; el.querySelectorAll('.n i')[S.k - 1]?.classList.add('on', 'new'); SND(S.k >= 3 ? 'room_done' : 'map_pin'); }
    if (t >= PIN_T) endPin();
  }
  function endPin() { const S = pinS; pinS = null; if (!S) return; if (S.W.shotCam === S.cam) S.W.shotCam = null; $('pipPin').classList.remove('on'); quiet(false); S.after?.(); }

  /* ---------- a level drawn as a surveyor's sheet, in ink: the Atlas uses the same drawing (levels/game.js) ---------- */
  function inkSheet(W, maxPx = 300) {
    const [SW, SD] = W.size, s = Math.max(SW, SD) / maxPx, w = Math.round(SW / s), h = Math.round(SD / s), u = maxPx / 300; let seed = 7; for (const c of W.id || 'x') seed = (seed * 31 + c.charCodeAt(0)) >>> 0;
    const r = () => (seed = (seed * 1664525 + 1013904223) >>> 0) / 4294967296;
    const H = new Float32Array(w * h), WT = new Uint8Array(w * h), GK = new Array(w * h);
    for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) { const x = (i + .5) * s, z = (j + .5) * s, k = j * w + i; WT[k] = W.wetAt(x, z) ? 1 : 0; H[k] = W.surfAt(x, z); GK[k] = W.groundAt ? W.groundAt(x, z) : 'grass'; }
    const c = document.createElement('canvas'); c.width = w; c.height = h; const g = c.getContext('2d'), img = g.createImageData(w, h), d = img.data;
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
    for (const p of FINDS.pins) { const x = p.x / s, y = p.z / s; g.beginPath(); g.arc(x, y, 4.5 * u, 0, Math.PI * 2); g.fillStyle = '#c4922e'; g.fill(); g.lineWidth = 1.6 * u; g.strokeStyle = '#3b2716'; g.stroke(); g.beginPath(); g.arc(x, y, 1.3 * u, 0, Math.PI * 2); g.fillStyle = '#3b2716'; g.fill(); }
    // the roads out: a little arrow at each exit
    g.fillStyle = '#3b2716';
    for (const e of W.exits || []) { const m = (e.at + e.w / 2) / s, [x, y, a] = e.side === 'n' ? [m, 5 * u, -Math.PI / 2] : e.side === 's' ? [m, h - 5 * u, Math.PI / 2] : e.side === 'w' ? [5 * u, m, Math.PI] : [w - 5 * u, m, 0];
      g.save(); g.translate(x, y); g.rotate(a); g.scale(u, u); g.beginPath(); g.moveTo(5, 0); g.lineTo(-4, -5); g.lineTo(-4, 5); g.closePath(); g.fill(); g.restore(); }
    g.strokeStyle = '#3b2716'; g.lineWidth = 2 * u; g.strokeRect(u, u, w - 2 * u, h - 2 * u); g.lineWidth = u; g.strokeRect(4.5 * u, 4.5 * u, w - 9 * u, h - 9 * u);
    return c.toDataURL('image/png');
  }

  /* ---------- every frame ---------- */
  const holds = new Set();
  const busy = () => !!talk || !!pinS || holds.size > 0;
  // a parchment lies over the whole view (the Atlas, the options, the shop): the world itself stands still behind it, lifts, races and all.
  // (Not while someone talks or a pin is planted, and not behind the title: there it goes on living.)
  const still = () => (holds.has('game') && !document.body.classList.contains('gTitle')) || holds.has('shop') || holds.has('draw') || holds.has('dark');
  function hold(name, on) { if (on) holds.add(name); else holds.delete(name); if (on && game) { closeRing(); game.setStick(0, 0); showPrompt(null); } }
  let hints = 0, hintSave = 0, lastW = null;
  function update(dt, W, cam) {
    if (!root || !W) return; clock += dt; if (typeof SKYRACE !== 'undefined') SKYRACE.page(still());
    if (W !== lastW) { lastW = W; goalNow = null; $('pipGoal').hidden = true; own = null; ownGoal = false; if (hail) hail.visible = false; hail = null; if (typeof GOALS !== 'undefined') GOALS.enter(W); if (typeof SHOP !== 'undefined') SHOP.arm(W); }
    if (document.body.classList.contains('gTitle') || document.body.classList.contains('still')) return;
    counters(dt); talkTick(dt, W, cam); pinTick(dt, W, cam); foundTick(dt); toasts(dt); itemTick(dt); hailTick(dt, W); goalTick(dt, W, cam); edgeTick(W, cam);
    if (picWait.length) fillPics();
    if ((promptT -= dt) <= 0) { promptT = .1; const p = busy() ? null : own || game.nearby(); if (p || prompt) showPrompt(p); }
    if (typeof GOALS !== 'undefined' && !busy() && !ownGoal) GOALS.tick(dt, W);
    // the words on the buttons, and a laptop's keys, for the first minute of a journey
    if (hints < 60) { if (!busy()) hints += dt; if ((hintSave += dt) > 5) { hintSave = 0; if (typeof J !== 'undefined') J.put('hints', Math.round(hints)); } } root.classList.toggle('hints', hints < 60);
  }
  function hush() { Q.length = 0; toastT = 0; $('toast')?.classList.remove('on'); }   // what was being said is over
  return { mount, update, hud, say, hush, found, talk: talkOpen, prompt: p => { own = p; promptT = 0; }, goal, plan, boss, pin, hold, busy, still, pic, shoot, loaded, copy, portrait, inkSheet, icon, seal, torn, heartSvg, act, PAPER,
    setPointer(on) { pointer = on; if (root) $('pipGoal').hidden = !on || !goalNow; }, get pointer() { return pointer; },
    get state() { return { talk: talk && { name: talk.name, k: talk.k, n: talk.lines.length, text: talk.text }, prompt: prompt && prompt.label, goal: goalNow, toast: $('toast')?.classList.contains('on') ? $('toast').textContent : null, queue: Q.length, pin: pinS && +pinS.t.toFixed(2), items: items.map(i => i.k), found: foundT > 0 ? $('pipFound').querySelector('b').textContent : null }; } };
})();
