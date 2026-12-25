from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="msedge", headless=True)
    page = browser.new_page(viewport={"width": 1400, "height": 950})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.set_default_timeout(6000)
    page.goto("http://127.0.0.1:8022/")
    link = page.get_by_text("多模态融合", exact=False).first
    assert link.is_visible()
    page.goto(link.get_attribute("href"))
    page.wait_for_selector("#wave i")
    assert page.locator(".media img").evaluate("e=>e.naturalWidth>0")
    page.wait_for_function("document.querySelector('audio').duration>0")
    page.screenshot(path="docs/工作台.jpg")
    page.locator("#check").click()
    page.get_by_text("复算 0.", exact=False).first.wait_for()
    page.locator("#filters").get_by_text("冲突").click()
    assert page.locator("#count").inner_text() == "449 组"
    page.locator("#fill").click()
    page.screenshot(path="docs/复核.jpg")
    page.locator("#close").click()
    page.locator("#lab").click()
    page.screenshot(path="docs/对比.jpg")
    page.locator("#station").click()
    page.set_viewport_size({"width": 390, "height": 844})
    assert page.evaluate("document.body.scrollWidth<=innerWidth")
    page.screenshot(path="docs/移动.jpg", full_page=True)
    assert not errors, errors
    print("UI OK")
    browser.close()
