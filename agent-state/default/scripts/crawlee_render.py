#!/home/kevin/.hermes/cache/scratch/crawlee-venv/bin/python
"""crawlee_render.py — render a JS/Cloudflare-protected page via Crawlee fingerprint suite.
Usage: crawlee_render.py <url> [wait_ms] [--links regex] [--click TEXT] [--dump N]
Prints TITLE: / BODY: (first 3000 chars) and optionally LINKS: (anchors matching regex).
--click TEXT clicks the smallest element whose text matches TEXT after initial wait
(useful for JS-only sort controls); URL: line shows post-click location.
Verified 2026-10-28: breaks rakuya.com.tw Cloudflare managed challenge; renders
commercial.rakuya.com.tw/land/buy (land listings) and www.cthouse.com.tw (main site).
Note: buy.cthouse.com.tw returns 403 even with session — not usable."""
import asyncio, sys, re

async def main():
    from crawlee.crawlers import PlaywrightCrawler, PlaywrightCrawlingContext
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    url = args[0]
    wait = int(args[1]) if len(args) > 1 else 10000
    link_re = None
    click_text = None
    dump_n = 3000
    for a in sys.argv[1:]:
        if a.startswith('--links'):
            link_re = a.split('=', 1)[1] if '=' in a else '.*'
        elif a.startswith('--click'):
            click_text = a.split('=', 1)[1] if '=' in a else None
        elif a.startswith('--dump'):
            dump_n = int(a.split('=', 1)[1]) if '=' in a else 8000

    async def handler(ctx: PlaywrightCrawlingContext) -> None:
        await ctx.page.wait_for_timeout(wait)
        if click_text:
            try:
                await ctx.page.evaluate(
                    "(t) => { const els=[...document.querySelectorAll('a,button,li,span,div')]"
                    ".filter(e=>e.innerText && e.innerText.trim()===t);"
                    "els.sort((x,y)=>x.innerText.length-y.innerText.length);"
                    "if(els.length) els[0].click(); }", click_text)
                await ctx.page.wait_for_timeout(5000)
            except Exception as e:
                print("CLICK ERR:", e)
        print("TITLE:", await ctx.page.title())
        print("URL:", ctx.page.url)
        try:
            text = await ctx.page.inner_text("body")
        except Exception as e:
            text = f"ERR {e}"
        print("BODY:", text[:dump_n].replace("\n", " | "))
        if link_re:
            links = await ctx.page.eval_on_selector_all(
                "a[href]",
                f"els => els.map(e=>e.innerText.trim().slice(0,40)+' -> '+e.href).filter(s=>/{link_re}/i.test(s)).slice(0,30)")
            print("LINKS:")
            for l in dict.fromkeys(links):
                print(" ", l)

    crawler = PlaywrightCrawler(headless=True, max_requests_per_crawl=1,
                                request_handler=handler, max_request_retries=1)
    await crawler.run([url])

asyncio.run(main())
