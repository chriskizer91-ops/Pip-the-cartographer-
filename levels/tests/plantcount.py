"""Plants grown on a level: how many of each, and their triangles.  levels/tests/run.sh conch-cove-1 plantcount.py"""
import asyncio, json
from tlib import async_playwright, open_page
async def main():
    async with async_playwright() as p:
        b, pg, errs = await open_page(p, phone=False)
        print(json.dumps(await pg.evaluate("(() => { const pl = LEVEL_TEST.LEVEL.plants; return { counts: pl.counts, tris: pl.tris, meshes: pl.meshes.length, solids: pl.solids.length }; })()")))
        print('errors:', errs[:5]); await b.close()
asyncio.run(main())
