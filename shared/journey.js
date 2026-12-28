/* ======================= shared/journey.js =======================
   What the game remembers between levels, so the levels agree with each other (claude/pip-populate-brief.md, 1.4).

   Flags: a name, set once, never unset. Counts: a name with a number.
     J.set('cove.millRunning')      J.has('item.conch_horn')      J.add('pins.rise')      J.get('pins.rise')
   Saved on the phone (localStorage, inside try/catch: if that fails, the game still runs and just forgets on reload).

   Set by the game on its own:
     item.<key>          a key item picked up or handed over (play.js give)
     met.<id>            a character's first line said (play.js, the folk loop)
     chest.<level>.<n>   a chest opened (n = its place in the level's chest list)
     pins.<level>        J.pin(level) when a pin is planted        fragment.<level>   J.fragment(level) when the X is dug
     clue.<level>        J.clue(level) when the teacher's clue is found
   Level ids: cove, rise, mere, amber, deep (the level's LEVEL.journey).

   Conditions (`if`, `showIf`, `hideIf`): a flag name, '!name' for not, 'name>=3' (also >, <=, <, ==) for counts,
   or a list (all must be true). J.test(cond).

   Characters and signs: the npc and sign entries take
     lines: [...]                         the first time, nothing done yet
     when: [{ if, lines }, ...]           checked top to bottom, the first that is true wins (most advanced first)
     gives: 'spyglass'                    handed over after the last of `lines`
     showIf / hideIf                      whether they are there at all (checked when the level loads)
   J.linesFor(entry) gives { key, lines } for now. Lines never start with the name: the toast shows `name` itself.

   Listening: J.on('cove.millRunning', fn) runs fn when that flag is set (or a count goes up).

   Things with a value (coins, max hearts, the blade in hand): J.put('coins', 12), J.val('coins', 0). A value is a
   number or a short word. J.put waits a moment before saving, so a run of coins is one save, and always saves when
   the page is left.
     coins  maxHearts            what Pip carries (shared/play.js)
     took.<level id>.<what>      which of a level's coins, chests and broken walls are already taken: J.took(...),
                                 J.taken(...); six of them to a letter, so 250 coins take 42 letters

   Tests only (never on the phone screen): the page address sets the flags to start from, and nothing is saved:
     index.html?flags=item.conch_horn,cove.millRunning,pins.rise=3      index.html?flags=      (nothing done yet)
   The address may also carry them after # (#flags=...). */
const JOURNEY = (() => {
  const KEY = 'pip.journey.v1';
  let F = {}, saving = true;
  const listeners = {};
  const query = (() => { try { const s = location.search + '&' + location.hash.slice(1); const m = s.match(/[?&]flags=([^&]*)/); return m ? decodeURIComponent(m[1]) : null; } catch (e) { return null; } })();
  if (query !== null) {   // a test page: start from exactly these flags and save nothing
    saving = false;
    for (const part of query.split(',').map(x => x.trim()).filter(Boolean)) { const [k, v] = part.split('='); F[k] = v === undefined ? true : Number(v); }
  } else {
    try { F = JSON.parse(localStorage.getItem(KEY) || '{}') || {}; } catch (e) { F = {}; }
  }
  const save = () => { if (!saving) return; try { localStorage.setItem(KEY, JSON.stringify(F)); } catch (e) { /* the game runs on; it forgets on reload */ } };
  let later = 0;
  const flush = () => { if (later) { clearTimeout(later); later = 0; save(); } };
  const soon = () => { if (!later) later = setTimeout(() => { later = 0; save(); }, 500); };
  if (typeof document !== 'undefined') { addEventListener('pagehide', flush); document.addEventListener('visibilitychange', () => { if (document.hidden) flush(); }); }
  const fire = name => { for (const fn of listeners[name] || []) try { fn(name, F[name]); } catch (e) { console.error(e); } };

  const has = name => !!F[name];
  const get = name => F[name] === true ? 1 : (+F[name] || 0);
  function set(name) { if (F[name]) return false; F[name] = true; save(); fire(name); return true; }
  function add(name, n = 1) { F[name] = get(name) + n; save(); fire(name); return F[name]; }
  function test(c) {
    if (c === undefined || c === null || c === '') return true;
    if (Array.isArray(c)) return c.every(test);
    c = String(c).trim();
    if (c[0] === '!') return !test(c.slice(1));
    const m = c.match(/^([\w.]+)\s*(>=|<=|==|>|<)\s*(-?\d+(?:\.\d+)?)$/);
    if (m) { const a = get(m[1]), b = +m[3]; return m[2] === '>=' ? a >= b : m[2] === '<=' ? a <= b : m[2] === '>' ? a > b : m[2] === '<' ? a < b : a === b; }
    return has(c);
  }
  // which lines a character or sign says now: the first `when` that is true, else its first-time `lines`
  function linesFor(e) {
    const w = e.gives && !has('item.' + e.gives) ? -1 : (e.when || []).findIndex(x => test(x.if));   // someone with a gift gives it first, whatever else Pip has done
    return w >= 0 ? { key: 'when' + w, lines: e.when[w].lines || [] } : { key: 'first', lines: e.lines || [] };
  }
  const here = e => test(e.showIf) && !(e.hideIf !== undefined && test(e.hideIf));
  // what is already taken in a level: a list of numbers (0 the first), kept as letters, with how many there were in
  // all in front ('104:gA_...'): if a level is rebuilt with more or fewer coins, the old list no longer fits and is dropped
  const ABC = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_';
  const bitsOf = (key, of) => { const [n, t] = String(F[key] || '').split(':'); return +n === of && t ? [...t].map(c => Math.max(0, ABC.indexOf(c))) : []; };
  function took(level, what, i, of) { if (i < 0) return; const key = 'took.' + level + '.' + what, b = bitsOf(key, of), k = Math.floor(i / 6); while (b.length <= k) b.push(0);
    b[k] |= 1 << i % 6; F[key] = of + ':' + b.map(v => ABC[v]).join(''); soon(); }
  function taken(level, what, of) { const out = []; bitsOf('took.' + level + '.' + what, of).forEach((v, k) => { for (let j = 0; j < 6; j++) if (v >> j & 1) out.push(k * 6 + j); }); return out.filter(i => i < of); }
  const val = (name, or) => F[name] === undefined ? or : F[name];
  function put(name, v) { if (F[name] === v) return; F[name] = v; soon(); fire(name); }
  // a save from before coins were kept: Pip gets what the chests he had already opened were holding
  if (saving && F.coins === undefined) { const n = Object.keys(F).filter(k => k.startsWith('chest.')).length; if (n) { F.coins = n * 5; save(); } }
  const on = (name, fn) => { (listeners[name] ||= []).push(fn); };
  return {
    has, get, set, add, test, linesFor, here, on, put, val, took, taken, flush,
    pin: level => add('pins.' + level), fragment: level => set('fragment.' + level), clue: level => set('clue.' + level),
    chest: (level, n) => set('chest.' + level + '.' + n), item: key => set('item.' + key), met: id => set('met.' + id),
    all: () => ({ ...F }), saving: () => saving,
    reset(stop) { clearTimeout(later); later = 0; F = {}; save(); if (stop) saving = false; }   // tests and a new journey (which also stops this page saving: its world belongs to the old one)
  };
})();
const J = JOURNEY;
