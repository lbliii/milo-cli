"""Exercise the staged homepage offline at the production path."""

import sys
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import Error, Page, Route, expect, sync_playwright

ROOT = Path(sys.argv[1]).resolve()
PREFIX = "/milo-cli/"


def asset(route: Route) -> None:
    """Only serve files under the staged site. No fallback to the live site."""
    url = urlsplit(route.request.url)
    path = (ROOT / (url.path.removeprefix(PREFIX) or "index.html")).resolve()
    if url.path.startswith(PREFIX) and path.is_relative_to(ROOT) and path.is_file():
        route.fulfill(path=path)
    else:
        route.abort()


def exercise(page: Page) -> None:
    ticket = page.locator("#ticket")
    if not ticket.evaluate(
        "el => getComputedStyle(el).color === getComputedStyle(el.closest('.tape')).color"
    ):
        raise ValueError("The ticket heading must use the paper's ink color in both themes")
    dial = page.locator(".dial")
    dial.press("ArrowRight")
    expect(page.locator("#signal")).to_contain_text("HELLO, ADA!")
    dial.click()
    expect(page.locator("#signal")).to_contain_text("--llms-txt")
    page.locator(".rack .line button").first.click()
    page.locator('[data-action="feed"]').click()
    expect(page.locator("#signal")).to_contain_text("Hello, Ada!")
    expect(page.locator(".rack .line [aria-pressed=true]")).to_have_count(1)
    expect(page.locator("#scope svg")).to_have_count(1)
    done = "PlumeMotion.getTimeline(document.querySelector('.rack')).progress === 1"
    if page.evaluate(
        "matchMedia('(prefers-reduced-motion: reduce)').matches"
    ) and not page.evaluate(done):
        raise ValueError("The reduced-motion ticket must print immediately")
    page.wait_for_function(done)


with sync_playwright() as pw:
    browser = pw.chromium.launch()
    for width, preference in [(1280, "no-preference"), (375, "reduce")]:
        tab = browser.new_page(viewport={"width": width, "height": 900}, reduced_motion=preference)
        errors: list[Error] = []
        tab.on("pageerror", lambda error, bucket=errors: bucket.append(error))
        tab.route("**/*", asset)
        theme = "dark" if width == 375 else "light"
        tab.add_init_script(f"localStorage.setItem('fura-theme', '{theme}')")
        tab.goto("https://localhost" + PREFIX)
        expect(tab.locator("html")).to_have_attribute("data-theme", theme)
        exercise(tab)
        if preference == "reduce":
            frames = tab.evaluate("""() => {
                const clock = PlumeMotion.getTimeline(document.querySelector('[data-plume-timeline]'));
                const frames = [];
                const unsubscribe = clock.subscribe(p => frames.push(p));
                clock.seek(1);
                frames.length = 0;
                document.querySelector('[data-action="feed"]').click();
                unsubscribe();
                return frames;
            }""")
            if frames != [1]:
                raise ValueError("Reduced-motion replay must announce only the final state.")
        if tab.evaluate("document.documentElement.scrollWidth > innerWidth + 1"):
            raise ValueError(f"Horizontal overflow at {width}px")
        if errors:
            raise ExceptionGroup("Homepage script errors", errors)
        tab.close()
    browser.close()
