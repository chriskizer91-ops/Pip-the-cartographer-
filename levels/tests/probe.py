"""Runs a bit of JavaScript in the built level and prints what it returns (for looking things up while building).
    levels/tests/run.sh conch-cove probe.py "LEVEL_TEST.LEVEL.W" """
import asyncio, json, sys
from tlib import async_playwright, open_page
async def main():
    async with async_playwright() as p:
        b, pg, errs = await open_page(p, phone=False)
        for js in sys.argv[1:]:
            print(json.dumps(await pg.evaluate(js)))
        if errs: print('ERRORS:', errs[:5])
        await b.close()
asyncio.run(main())
