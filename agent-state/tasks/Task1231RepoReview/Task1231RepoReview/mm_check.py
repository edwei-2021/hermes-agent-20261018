# Focused: do mousemove events reach the page? + basic fingerprint of patchright chromium
import asyncio, json
from patchright.async_api import async_playwright

R = {}

async def main():
    pw = await async_playwright().start()
    try:
        ctx = await pw.chromium.launch_persistent_context(user_data_dir="/tmp/hr_ud4", headless=True)
        page = await ctx.new_page()
        await page.goto("data:text/html,<body style='height:2000px'><input id=q style='width:300px;height:40px'></body>")
        await page.evaluate("""() => { window.__mm = 0; window.__pd = 0;
            document.addEventListener('mousemove', e => { window.__mm++; });
            document.addEventListener('pointermove', e => { window.__pd++; });
        }""")
        for i in range(10):
            await page.mouse.move(100 + i*20, 100 + i*10, steps=1)
        await asyncio.sleep(0.2)
        R["raw_mouse_move_mm"] = await page.evaluate("window.__mm")
        R["raw_mouse_move_pd"] = await page.evaluate("window.__pd")
        # now via a straight multi-step move
        await page.mouse.move(50, 300, steps=25)
        await asyncio.sleep(0.2)
        R["steps25_mm"] = await page.evaluate("window.__mm")

        # fingerprint basics
        R["webdriver"] = await page.evaluate("navigator.webdriver")
        ua = await page.evaluate("navigator.userAgent")
        R["ua_headless_token"] = "HeadlessChrome" in ua
        R["plugins_len"] = await page.evaluate("navigator.plugins.length")
        await ctx.close()
    finally:
        await pw.stop()
    print(json.dumps(R, indent=1))

asyncio.run(main())
