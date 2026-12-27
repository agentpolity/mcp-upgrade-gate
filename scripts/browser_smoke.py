"""Optional offline release check with Playwright and a preinstalled Chromium."""

import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

r = Path(__file__).resolve().parents[1]
url = (r / "docs/index.html").as_uri()
rows = json.load(open(r / "docs/leaderboard.json"))["cases"]


def width_ok():
    assert p.evaluate("document.documentElement.scrollWidth<=window.innerWidth"), (
        p.evaluate("[innerWidth,document.documentElement.scrollWidth]")
    )


def verify_view(p, width, height, theme):
    def screenshot():
        p.screenshot(
            path=str(
                r / "evidence" / f"{'mobile' if width < 500 else 'desktop'}_{theme}.png"
            )
        )

    p.set_default_timeout(3200)
    p.on("pageerror", lambda e: errors.append(str(e)))
    p.on(
        "console", lambda e: errors.append(e.text[:300]) if e.type == "error" else None
    )
    p.on(
        "request",
        lambda req: (
            requests.append(req.url)
            if req.url.startswith(("https:", "http:"))
            else None
        ),
    )
    p.goto(url)

    def mode():
        return p.locator("html").get_attribute("data-theme")

    def slug():
        return p.locator(".row[aria-current=true]").get_attribute("data-id")

    def name():
        return p.locator("#detail h2").inner_text()

    def sel(key):
        return p.locator('[data-id="' + key + '"]')

    def check_count(n):
        assert p.locator("button.row").count() == n

    def filter(k, n):
        p.get_by_role("button", name=k, exact=True).click()
        check_count(n)

    def press(k):
        p.keyboard.press(k)

    width_ok()
    check_count(15)
    assert mode() == "dark"
    p.click("#theme")
    assert mode() == "light"
    p.reload()
    assert mode() == "light"
    if theme == "dark":
        p.click("#theme")
        p.reload()
        assert mode() == "dark"
    p.mouse.move(0, 0)
    assert (
        p.evaluate("getComputedStyle(document.querySelector('header')).height")
        == "48px"
    )
    assert [p.inner_text("#" + k) for k in ["pairs", "hits", "tests", "growth"]] == [
        "12",
        "3",
        "7",
        "+6,116",
    ]
    screenshot()
    print(
        width,
        height,
        mode(),
        "theme persisted / default dark / 48px bar / metrics / screenshot",
    )
    press("/")
    assert p.evaluate("document.activeElement.id==='search'")
    p.fill("#search", "nextjs_call")
    check_count(1)
    p.fill("#search", "does-not-exist-000")
    check_count(0)
    p.fill("#search", "Sentry")
    check_count(1)
    p.fill("#search", "")
    check_count(15)
    press("Escape")
    assert p.locator("#detail").is_hidden()
    sel("mongodb").click()
    assert slug() == "mongodb"
    press("j")
    assert slug() == "next"
    press("k")
    assert slug() == "mongodb"
    press("Escape")
    assert p.locator("#detail").is_hidden()
    print("  /, j, k, Esc / search by tool, name, missing entry / reopen")
    for k, n in [
        ("Contract", 3),
        ("Measured", 12),
        ("Static", 3),
        ("Controls", 3),
        ("Main", 15),
    ]:
        filter(k, n)
    for first in ["sentry", "ado", "mongodb"]:
        p.click("#sort")
        assert p.locator(".row").first.get_attribute("data-id") == first
        if first != "mongodb":
            assert p.locator(".row").last.get_attribute("data-id") == "linear"
    print("  filters 3/12/3/3/15 / token delta descending, ascending, reset")
    n = 0
    for d in rows:
        if d["slug"] == "partstable":
            filter("Controls", 3)
        sel(d["slug"]).click()
        assert name() == d["title"] and slug() == d["slug"]
        assert d["fixture"]["file"] + ":" + str(d["fixture"]["line"]) in p.inner_text(
            ".content"
        )
        assert p.locator("#detail .links a").count() == len(d["sources"])
        width_ok()
        for j, t in enumerate(d["tests"]):
            p.select_option("#sample", str(j))
            assert json.loads(p.text_content("#payload")) == t["input"]
            assert t["rule"] in p.inner_text(".outcomes")
            assert p.locator(".outcomes i").all_inner_texts() == ["-", "+", "~"]
            assert (
                p.evaluate(
                    "getComputedStyle(document.querySelector('.outcomes div')).borderLeftWidth"
                )
                == "3px"
            )
            p.click("#minimal")
            assert json.loads(p.text_content("#payload")) == t["minimal"]
            p.click("#full")
            assert json.loads(p.text_content("#payload")) == t["input"]
            n += 1
            width_ok()
        p.click("#detail summary")
        assert p.locator("details pre").is_visible()
        width_ok()
        p.click(".close")
        assert p.locator("#detail").is_hidden()
    assert n == 10
    print(
        "  18/18 cases / all source link counts / 10 examples + 10 minimal fixtures / diff / no overflow"
    )
    p.goto(url + "#chrome")
    p.reload()
    assert name() == "Chrome DevTools"
    assert "Local reconstruction" in p.inner_text("#detail")
    p.goto(url + "#benefits")
    p.reload()
    assert slug() == "benefits"
    check_count(3)
    assert (
        p.get_attribute("#correction", "href")
        == "https://github.com/agentpolity/mcp-upgrade-gate/issues/new?template=data-correction.yml"
    )
    p.evaluate(
        "Object.defineProperty(navigator,'clipboard',{value:{writeText:async value=>{window.copied=value}},configurable:true})"
    )
    for tab in ["ci", "cli", "uvx"]:
        p.click("[data-tab=" + tab + "]")
        width_ok()
        content = p.text_content("#command")
        if tab == "ci":
            assert len(content.splitlines()) == 10
            assert "agentpolity/mcp-upgrade-gate@v0.1.0" in content
        if tab == "uvx":
            assert content in (
                "uvx --from . mcp-upgrade-gate demo",
                "uvx mcp-upgrade-gate demo",
            )
            assert ("Pre-release" in p.inner_text("#guide")) == ("--from" in content)
        p.click("[data-copy=command]")
        assert p.evaluate("window.copied") == content
    p.click("[data-copy=payload]")
    assert p.evaluate("window.copied") == p.text_content("#payload")
    p.fill("#repos", "7")
    p.fill("#wish", "Test <b>fake</b> & Chrome DevTools")
    p.click(".primary")
    assert "<b>" in p.text_content("#draft") and not p.locator("#draft b").count()
    print(
        "  deep links / 3 command tabs / clipboard payload (stub) / escaped draft / official correction template"
    )
    assert p.get_attribute("#response a", "href").startswith(
        "https://github.com/agentpolity/mcp-upgrade-gate/issues/new?title=Early"
    )
    assert not errors and not requests, (errors, requests)
    print("  page exceptions + console errors = 0 / HTTP(S) requests = 0")


with sync_playwright() as w:
    b = w.chromium.launch(executable_path=sys.argv[1] if len(sys.argv) > 1 else None)
    print("Chromium", b.version, "headless, offline=True, file://")
    for width, height, theme in [
        (1380, 1136, "dark"),
        (1380, 1136, "light"),
        (393, 920, "dark"),
    ]:
        p = b.new_page(viewport={"width": width, "height": height}, offline=True)
        requests = []
        errors = []
        verify_view(p, width, height, theme)
        p.close()
    b.close()
