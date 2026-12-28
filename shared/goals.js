/* ======================= shared/goals.js =======================
   What to do next: picks one sensible goal for the level Pip is in, from the journey's flags and from what the level
   really holds, and gives it to the pointer (HUD.plan). In order:
     1  someone here who has something to give Pip (Aunt Vellum and the spyglass)
     2  the first person of a level, if Pip has never met them
     3  the next survey pin not planted yet
     4  the X, once all three are
     5  the level's own key item, step by step (STORY below; else the item itself, where it stands)
     6  the teacher's clue
     7  the road to the next level that still has something to survey
   Without the spyglass, steps 3 and 4 wait, and the road leads home to fetch it. */
const GOALS = (() => {
  const h = f => J.has(f), pt = (x, z, W, y) => ({ x, z, y: y ?? Math.min(W.surfAt(x, z), 90) });
  const hits = (W, label) => (W.hits || []).filter(q => q.label === label);
  // the steps to a level's key item, where it takes more than walking up to it: a goal, or null to look for the item itself
  const STORY = {
    cove: W => { if (!h('cove.millRunning')) { const q = hits(W, 'Turn')[0]; return q && { text: 'Free the stuck sluice on the west ledge', target: q }; }
      if (!h('cove.clamOpen')) { const p = W.pip.position, q = hits(W, 'Blow'); return q.length && { text: 'Blow the three conches: low, middle, high', target: q.length === 3 ? q[Math.min(2, W.conchAt || 0)] : q[0] }; } return null; },
    mere: W => h('mere.belfryRung') || typeof LEVEL === 'undefined' || !LEVEL.stair ? null : (() => { const it = W.items.find(i => i.k === 'thistle_shield'); return it && { text: "Ring the sunken belfry's bell", target: it.m.position }; })()
  };
  // Amberfall's X lies where Old Rootback sleeps: he has to stand up first
  const BEFORE_X = { amber: W => { const d = FINDS.digs[0]; if (h('amber.hogsChased')) return null;
      if (h('amber.rootbackAwake')) return { text: "Chase the Bramblehogs off Rootback's shell", target: d };
      return h('item.conch_horn') ? { text: 'The X is under a snoring hill. Climb it and blow your horn', target: d } : onward(W, 'The X is under a snoring hill. Find something loud', 'conch-cove-1'); } };
  const ITEM = { conch_horn: 'Take the Conch Horn from the clam', thistle_shield: 'Climb the belfry while the bell hums', gale_feather: 'Climb the Great Amber Tree to the crown' };
  const NEXT = ['windmill-rise', 'conch-cove-1', 'mirrormere', 'amberfall'];

  const G = () => window.__GAME, LV = id => G() && G().levels[id];
  const undone = id => { const j = LV(id) && LV(id).journey; return j && LV(id).file && J.get('pins.' + j) < 3; };
  // the first step of the shortest way over the built roads to another level: which side of this one to leave by
  function road(from, to) { if (!G() || from === to) return null; const seen = new Set([from]), q = [[from, null]];
    while (q.length) { const [id, first] = q.shift(); for (const [side, l] of Object.entries(LV(id).links || {})) { if (seen.has(l.to) || !LV(l.to) || !LV(l.to).file || (l.needs && !h(l.needs))) continue; const f = first || side; if (l.to === to) return f; seen.add(l.to); q.push([l.to, f]); } }
    return null; }
  // (a side may have two ways out: the nearer one)
  function exitAt(W, side) { const p = W.pip.position, [w, d] = W.size; let best = null; for (const e of W.exits || []) { if (e.side !== side) continue; const m = e.at + e.w / 2, [x, z] = side === 'n' ? [m, 1] : side === 's' ? [m, d - 1] : side === 'w' ? [1, m] : [w - 1, m], k = Math.hypot(x - p.x, z - p.z); if (!best || k < best[0]) best = [k, x, z]; } return best && pt(best[1], best[2], W); }
  function onward(W, text, to) { const side = road(cur(W), to), t = side && exitAt(W, side); return t && { text, target: t }; }
  const cur = W => G() ? G().cur : W.id;
  const THE = { 'windmill-rise': 'Windmill Rise', 'conch-cove-1': 'the cove', mirrormere: 'Mirrormere', amberfall: 'Amberfall' };

  function pick(W) {
    if (typeof LEVEL !== 'undefined' && LEVEL.goal) return LEVEL.goal(W, onward);   // the first lesson knows its own next step, and when to say nothing (levels/conch-cove)
    const j = W.journey, folk = (W.npcs || []).filter(n => n.id && n.name && n.lines.length);
    const giver = folk.find(n => n.gives && !h('item.' + n.gives)); if (giver) return { text: 'Talk to ' + giver.name, target: giver.m.position };
    const first = folk.find(n => n.offer === undefined);   // (not someone who is only there for a race or a dye)
    if (first && !h('met.' + first.id)) return { text: 'Talk to ' + first.name, target: first.m.position };
    const pins = typeof FINDS !== 'undefined' ? FINDS.pins.filter(p => p.level === j) : [], left = pins.filter(p => !h(p.flag));
    if (left.length && !h('item.spyglass')) return onward(W, 'The spyglass is at home, with Aunt Vellum', 'windmill-rise');
    if (left.length) return { text: `Plant the ${['first', 'second', 'third'][Math.max(0, 3 - left.length)] || 'next'} survey pin`, target: left[0], pin: true };
    if (pins.length && !h('fragment.' + j)) { const d = FINDS.digs.find(q => q.level === j), b = BEFORE_X[j] && BEFORE_X[j](W); if (b) return b; if (d) return { text: 'Dig where the X is marked', target: d }; }
    const st = STORY[j] && STORY[j](W); if (st) return st;
    const it = W.items.find(i => ITEM[i.k] && !h('item.' + i.k)); if (it) return { text: ITEM[it.k], target: it.m.position };
    const cl = typeof FINDS !== 'undefined' && FINDS.clues.find(c => c.level === j); if (cl && !h('clue.' + j)) return { text: "Find the mark your teacher left here", target: cl };
    if (j === 'rise' && h('item.conch_horn') && !h('rise.bridgeDown')) { const q = hits(W, 'Blow')[0]; if (q) return { text: 'Blow the horn at the drawbridge', target: q }; }
    const to = NEXT.find(id => id !== cur(W) && undone(id)); if (to) { const g = onward(W, 'Take the road to ' + THE[to], to); if (g) return g; }
    if (h('item.conch_horn') && !h('rise.bridgeDown')) { const g = onward(W, 'Bring the horn home to the drawbridge', 'windmill-rise'); if (g) return g; }
    if (h('item.conch_horn') && !h('amber.rootbackAwake')) { const g = j === 'amber' ? null : onward(W, 'Something in Amberfall is still asleep', 'amberfall'); if (g) return g; }
    const shut = W.chests.filter(c => !c.opened).length; return { text: shut ? `This sheet is true. ${shut === 1 ? 'One chest is' : shut + ' chests are'} still shut` : 'This sheet is true, every corner of it' };
  }

  let T = 0, wait = 0, key = '';
  function enter() { T = 0; wait = 4.6; key = ''; }           // (the level's name is on the screen first)
  function tick(dt, W) {
    if (typeof J === 'undefined' || (wait -= dt) > 0 || (T -= dt) > 0) return; T = .5;
    // a pin once aimed at stays the goal, unless Pip has come much closer to another
    const g = pick(W); if (!g) { key = ''; HUD.plan(null); return; }
    if (g.pin) { const p = W.pip.position, left = FINDS.pins.filter(q => q.level === W.journey && !h(q.flag)), D = q => Math.hypot(q.x - p.x, q.z - p.z); const near = left.reduce((a, b) => D(b) < D(a) ? b : a, left[0]); if (D(near) < 26) g.target = near; }
    HUD.plan(g.text, g.target ? { x: g.target.x, y: g.target.y, z: g.target.z } : null);
  }
  return { pick, enter, tick, road, again: () => { T = 0; } };
})();
