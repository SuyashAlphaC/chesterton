"""Run against a local Chesterton service. Each run uses a fresh sandbox."""

import os

from playwright.sync_api import expect, sync_playwright

url = os.getenv("BASE_URL", "http://localhost:8741")
with sync_playwright() as pw:
    browser = pw.chromium.launch(channel=os.getenv("CHROME_CHANNEL") or None)
    context = browser.new_context(viewport={"width": 1440, "height": 940})
    page = context.new_page()
    errors = []
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    page.set_default_timeout(6000)

    def click(name, tab=page):
        tab.get_by_role("button", name=name, exact=True).click()

    def select_first(tab):
        tab.get_by_text("Northstar Supply").click()
        click("Approve retirement", tab)
        tab.get_by_label("Demo PIN").fill("2041")

    page.goto(url)
    expect(page.get_by_role("heading", name="Rule inventory")).to_be_visible()
    expect(
        page.locator(".guard-list").get_by_text("Grouping before HAVING", exact=True)
    ).to_be_visible()
    if os.getenv("SCREENSHOTS"):
        page.evaluate("document.fonts.ready")
        page.wait_for_timeout(500)
        page.screenshot(path="docs/django.png")
    expect(page.get_by_text("1 failure", exact=True)).to_be_visible()
    page.get_by_label("3.47.2 only").check()
    expect(page.get_by_text("1 failure", exact=True)).to_have_count(0)
    page.get_by_text("INSERT returning values").click()
    expect(page.get_by_text("Setup error")).to_be_visible()
    page.get_by_text("Quoted JSON keys").click()
    expect(page.get_by_text("Skipped", exact=True)).to_be_visible()
    click("Invoice sandbox")
    expect(page.locator("tbody tr")).to_have_count(20)
    page.evaluate("document.fonts.ready")
    page.wait_for_timeout(500)
    if os.getenv("SCREENSHOTS"):
        page.screenshot(path="docs/inventory.png")
    click("Filters")
    page.get_by_label("Source", exact=True).select_option("Chat")
    expect(page.locator("tbody tr")).to_have_count(5)
    click("Reset")
    click("Filters")
    page.get_by_label("Search rules").fill("Harbor")
    page.get_by_text("Harbor Steel").click()
    expect(page.get_by_text("26 → 0")).to_be_visible()
    expect(page.get_by_role("button", name="Approve retirement")).to_be_disabled()
    if os.getenv("SCREENSHOTS"):
        page.screenshot(path="docs/evidence.png")
    click("Inspect invoices")
    click("Unsafe")
    expect(page.locator("tbody tr")).to_have_count(25)
    page.locator("tbody button").first.click()
    expect(page.locator("pre")).to_contain_text("Confirmed billing error")
    click("Close")
    click("Invoice sandbox")
    stale = context.new_page()
    stale.goto(url)
    click("Invoice sandbox", stale)
    select_first(stale)
    select_first(page)
    click("Confirm retirement")
    expect(page.get_by_text("Roll back", exact=True)).to_be_visible()
    click("Confirm retirement", stale)
    expect(stale.get_by_role("alert")).to_contain_text("Evidence changed")
    stale.close()
    click("Roll back")
    click("Approve retirement")
    page.get_by_label("Demo PIN").fill("2041")
    click("Confirm retirement")
    click("Inject failure")
    expect(page.get_by_text("Clear test event")).to_be_visible()
    click("Clear test event")
    expect(page.get_by_role("button", name="Approve retirement")).to_be_enabled()
    click("Close")
    click("Audit log")
    expect(page.locator(".log")).to_have_count(5)
    page.reload()
    page.set_viewport_size({"width": 390, "height": 844})
    expect(
        page.locator(".guard-list").get_by_text("Grouping before HAVING", exact=True)
    ).to_be_visible()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    click("Invoice sandbox")
    page.get_by_text("Northstar Supply").click()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    click("Close")
    assert not errors, errors
    browser.close()
    print("Browser flow passed")
