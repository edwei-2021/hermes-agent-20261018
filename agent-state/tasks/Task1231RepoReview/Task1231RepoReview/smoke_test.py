# Real-browser smoke test for humanization-playwright-1230
import asyncio, sys, json
from patchright.async_api import async_playwright
from humanization.core import Humanization, HumanizationConfig

PAGE = """<!doctype html><html><body style="height:2000px">
<input id="q" style="width:300px;height:40px" value="">
<button id="b" onclick="document.getElementById('q').value+='|CLICKED'">go</button>
<div id="log"></div>
<script>
  window.addEventListener('wheel', e => { window.__wheel = (window.__wheel||0)+e.deltaY; });
  document.addEventListener('mousemove', e => { window.__moves = (window.__moves||0)+1; });
</script>
</body></html>"""

R = {}

async def test_readme_launch_as_is():
    """Test 1: README-documented entry point, unmodified."""
    try:
        h = await Humanization.undetected_launch("/tmp/hr_ud1", HumanizationConfig(fast=True))
        # If launch "succeeded", verify the page is actually still alive
        try:
            await h.page.goto("data:text/html,hi")
            R["test1_readme_launch"] = "PASS (page alive)"
        except Exception as e:
            R["test1_readme_launch"] = f"DEAD PAGE after launch: {type(e).__name__}: {str(e)[:150]}"
    except Exception as e:
        R["test1_readme_launch"] = f"LAUNCH FAILED: {type(e).__name__}: {str(e)[:200]}"

async def test_library_pattern_bug():
    """Test 2: replicate the async-with bug with available chromium."""
    try:
        async with async_playwright() as p:
            ctx = await p.chromium.launch_persistent_context(user_data_dir="/tmp/hr_ud2", headless=True)
            page = await ctx.new_page()
            h = Humanization(page, HumanizationConfig(fast=True))
        # async with exited -> playwright stopped; page should be dead now
        try:
            await h.page.goto("data:text/html,hi")
            R["test2_asyncwith_bug"] = "page still works (no bug)"
        except Exception as e:
            R["test2_asyncwith_bug"] = f"CONFIRMED dead page: {type(e).__name__}: {str(e)[:120]}"
    except Exception as e:
        R["test2_asyncwith_bug"] = f"setup error: {type(e).__name__}: {str(e)[:150]}"

async def test_core_actions_headed_and_headless(headless: bool):
    """Test 3: correct usage (client keeps playwright alive) — core actions."""
    tag = "headless" if headless else "headed"
    pw = await async_playwright().start()
    try:
        ctx = await pw.chromium.launch_persistent_context(
            user_data_dir=f"/tmp/hr_ud3_{tag}", headless=headless, no_viewport=not headless,
            viewport={"width": 1280, "height": 900} if headless else None)
        page = await ctx.new_page()
        await page.goto("data:text/html," + PAGE)
        h = Humanization(page, HumanizationConfig(fast=True))

        # move + click
        await h.click_at(page.locator("#b"))
        v1 = await page.evaluate("document.getElementById('q').value")
        R[f"test3_click_{tag}"] = "PASS" if v1 == "|CLICKED" else f"FAIL value={v1!r}"
        moves = await page.evaluate("window.__moves||0")
        R[f"test3_mousemove_events_{tag}"] = f"{moves} mousemove events"

        # ascii typing
        await page.evaluate("document.getElementById('q').value=''")
        await h.type_at(page.locator("#q"), "hello world")
        v2 = await page.evaluate("document.getElementById('q').value")
        R[f"test3_type_ascii_{tag}"] = "PASS" if v2 == "hello world" else f"FAIL value={v2!r}"

        # chinese typing (our pipeline types Chinese keywords)
        await page.evaluate("document.getElementById('q').value=''")
        try:
            await h.type_at(page.locator("#q"), "台北市公寓")
            v3 = await page.evaluate("document.getElementById('q').value")
            R[f"test3_type_chinese_{tag}"] = f"PASS value={v3!r}"
        except Exception as e:
            R[f"test3_type_chinese_{tag}"] = f"FAILED: {type(e).__name__}: {str(e)[:160]}"

        # scroll
        await h.scroll_to(delta_y=500)
        sy = await page.evaluate("window.scrollY")
        R[f"test3_scroll_{tag}"] = f"PASS scrollY={sy}" if sy > 0 else f"FAIL scrollY={sy}"
        # backspace
        await h.backspace_at(page.locator("#q"), 3)
        await ctx.close()
    except Exception as e:
        R[f"test3_core_{tag}"] = f"ERROR: {type(e).__name__}: {str(e)[:200]}"
    finally:
        await pw.stop()

async def main():
    await test_readme_launch_as_is()
    await test_library_pattern_bug()
    await test_core_actions_headed_and_headless(headless=True)
    try:
        await test_core_actions_headed_and_headless(headless=False)
    except Exception as e:
        R["test3_headed"] = f"headed unavailable: {e}"
    print(json.dumps(R, indent=1, ensure_ascii=False))

asyncio.run(main())
