"""Where a view's draws go: the view's draws with each group of things hidden in turn.
    levels/tests/run.sh conch-cove-1 drawparts.py x,z,tx,tz,dist,pitch"""
import asyncio, sys, json, os
from playwright.async_api import async_playwright
sys.path.insert(0, os.path.dirname(__file__)); from fillshots import SETUP
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'])
        pg = await b.new_page(viewport={'width': 1280, 'height': 720})
        await pg.goto('http://localhost:' + os.environ.get('PORT', '8765') + '/' + os.environ.get('PAGE', 'index.html'), timeout=120000)
        await pg.wait_for_function('window.COVE_TEST && COVE_TEST.game.world', timeout=120000); await pg.wait_for_timeout(2000)
        a = [float(v) for v in sys.argv[1].split(',')]
        await pg.evaluate(SETUP + '(' + json.dumps(a + [None]) + ')'); await pg.wait_for_timeout(5000)
        print('all', json.dumps(await pg.evaluate('COVE_TEST.stats')))
        groups = """({ land: m => m.userData.chunk !== undefined || (m.isMesh && m.material && m.material.customProgramCacheKey && /^land/.test(m.material.customProgramCacheKey())),
          plants: m => m.isMesh && m.geometry && (m.geometry.attributes.aRoot || m.geometry.attributes.sway) && !m.isInstancedMesh,
          instanced: m => m.isInstancedMesh })"""
        print(await pg.evaluate('''(() => { const W = COVE_TEST.game.world, cam = COVE_TEST.game.camera, fr = new (cam.projectionMatrix.constructor === Object ? Object : window.Object)(); const out = {}; let n = 0;
          W.group.traverse(o => { if (!o.isMesh || !o.visible) return; let p = o, vis = true; while (p) { if (!p.visible) vis = false; p = p.parent; } if (!vis) return; const top = (() => { let q = o; while (q.parent && q.parent !== W.group) q = q.parent; return q; })();
            const key = top.userData.tris !== undefined && top.type === 'Group' ? 'model(' + (top.userData.pieces || '?') + ')' : o.isInstancedMesh ? 'instanced' : (o.material.customProgramCacheKey ? o.material.customProgramCacheKey().slice(0, 18) : o.material.type);
            out[key] = (out[key] || 0) + 1; n++; }); return JSON.stringify({ n, out }); })()'''))
        for name in ['land', 'plants', 'instanced']:
            n = await pg.evaluate("""(name => { const G = %s, W = COVE_TEST.game.world, hid = []; W.group.traverse(o => { if (o.isMesh && o.visible && G[name](o)) { o.visible = false; hid.push(o); } }); window.__hid = hid; return hid.length; })""" % groups + "('" + name + "')")
            await pg.wait_for_timeout(3500)
            st = await pg.evaluate('COVE_TEST.stats'); await pg.evaluate('window.__hid.forEach(o => o.visible = true)'); await pg.wait_for_timeout(2500)
            print('without', name, n, 'meshes:', json.dumps(st))
        print(await pg.evaluate("(() => { const W = COVE_TEST.game.world; let n = 0, k = {}; W.group.children.forEach(c => { k[c.type] = (k[c.type] || 0) + 1; }); return JSON.stringify(k); })()"))
        await b.close()
asyncio.run(main())
