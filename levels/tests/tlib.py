"""Shared bits for the movement tests: a browser, a clock the test steps by hand (exactly 1/60 s per frame,
so results do not depend on how slow this machine is), and small helpers that run inside the page."""
import asyncio, json, sys
from playwright.async_api import async_playwright
ARGS = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist']
URL = 'http://localhost:' + __import__('os').environ.get('PORT', '8765') + '/' + __import__('os').environ.get('PAGE', 'index.html')
# requestAnimationFrame is replaced: frames run on a timer until __manual is set, then only when __frame() is called
FAKE = """(() => { let t = 0, on = false; const q = [];
  window.requestAnimationFrame = cb => { q.push(cb); if (!on && !window.__manual) { on = true; setTimeout(pump, 0); } return q.length; };
  function pump() { on = false; if (!window.__manual) frame(); }
  function frame() { t += window.__ms || 1000 / 60; const cbs = q.splice(0); for (const cb of cbs) cb(t); }
  window.__frame = frame; window.__clock = () => t / 1000; })();"""
LIB = """(() => {
  const g = COVE_TEST.game, C = COVE_TEST.COVE; let real = null;
  const T = window.T = {
    get W() { return g.world; }, g,
    // n frames by hand; fn(i) runs before frame i and may press buttons; returning true stops early
    run(n, fn) { for (let i = 0; i < n; i++) { if (fn && fn(i) === true) return i; __frame(); } return n; },
    // a made-up land for clean measurements: height from a function, no water unless given
    arena(h, water) { const W = g.world; real = real || { surfAt: W.surfAt, isWater: W.isWater }; W.surfAt = (x, z) => h(Math.floor(x), Math.floor(z)); W.isWater = water || (() => false); },
    real() { const W = g.world; if (real) { W.surfAt = real.surfAt; W.isWater = real.isWater; } W.trapAt = undefined; },
    place(x, z, face = Math.PI) { const W = g.world, p = W.pip; W.intro = 1; g.setStick(0, 0); p.position.set(x, 0, z); p.rotation.y = face; W.py = W.surfAt(x, z); p.position.y = W.py; W.vel.set(0, 0, 0); W.vy = 0; W.air = false; W.airJumps = 1; W.coyote = 0; W.flip = undefined; W.pop = null; W.target = null; W.knock = null; p.userData.act = null; W.camPos.copy(p.position); W.safeT = 0; W.safeLog.length = 0; W.lastSafe = { x, y: W.py, z }; T.run(3); },
    pos() { const W = g.world; return { x: W.pip.position.x, z: W.pip.position.z, y: W.py, air: W.air, act: W.pip.userData.act, sp: Math.hypot(W.vel.x, W.vel.z) }; }
  };
  window.__manual = true; window.__noRender = true; g.world.intro = 1;
})();"""
async def open_page(p, phone=True, manual=True):
    b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=ARGS)
    ctx = await b.new_context(viewport={'width': 412, 'height': 915}, has_touch=True, is_mobile=True) if phone else await b.new_context(viewport={'width': 1280, 'height': 720})
    pg = await ctx.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
    await pg.add_init_script(FAKE)
    await pg.goto(URL, timeout=120000)
    await pg.wait_for_function('window.COVE_TEST && COVE_TEST.game.world', timeout=120000, polling=300)
    if manual: await pg.evaluate(LIB)
    return b, pg, errs
