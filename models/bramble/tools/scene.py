# Clover Hill with Bramble standing by the path: Pip walks up to him (he turns, waves, then talks) -> bramble_scene.png
import asyncio
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'])
        pg = await b.new_page(viewport={'width': 412, 'height': 915}, device_scale_factor=2)
        errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto('http://localhost:8765/models/bramble/test.html?m=scene'); await pg.wait_for_timeout(1500)
        await pg.evaluate("(()=>{const W=__dbg.world(); W.target=new THREE.Vector3(-1.2,0,1.6);})()") if False else None
        await pg.evaluate("(()=>{const W=__dbg.world(); W.target=W.pip.position.clone().set(-1.3,0,1.4);})()")
        await pg.wait_for_timeout(2600)
        await pg.locator('#view').screenshot(path='/home/claude/work/models/bramble/bramble_scene.png')
        print('errors', errs, await pg.evaluate("document.getElementById('tri').textContent"))
        await b.close()
asyncio.run(main())
