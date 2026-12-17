"""Dismiss ConEd's post-login What's new overlay before scraping."""

import asyncio

from playwright.async_api import async_playwright

from popup_dismiss import dismiss_blocking_popups


WHATS_NEW_HTML = """
<!DOCTYPE html>
<html>
<body>
  <main>
    <h1>My Account</h1>
    <div class="overview-bill-card__price">$88.12</div>
    <button type="button">Pay Bill</button>
  </main>
  <div id="whats-new" role="dialog" aria-modal="true" style="position:fixed;inset:0;background:#fff;z-index:9999;">
    <h2>What's new?</h2>
    <button type="button" class="close-x" aria-label="Close">CLOSE</button>
    <p>More Clarity. Same Bill.</p>
    <p>Your bill has a new section that shows the municipal property taxes you already pay.</p>
    <button type="button" class="ok-got-it">OK, GOT IT</button>
  </div>
  <script>
    function hidePopup() {
      const el = document.getElementById('whats-new');
      if (el) el.remove();
      window.__popupClosed = true;
    }
    document.querySelector('.close-x').addEventListener('click', hidePopup);
    document.querySelector('.ok-got-it').addEventListener('click', hidePopup);
  </script>
</body>
</html>
"""

OK_ONLY_HTML = """
<!DOCTYPE html>
<html>
<body>
  <h1>My Account</h1>
  <div id="whats-new" role="dialog">
    <h2>What's new?</h2>
    <p>More Clarity. Same Bill.</p>
    <button type="button" class="ok-got-it">OK, GOT IT</button>
  </div>
  <script>
    document.querySelector('.ok-got-it').addEventListener('click', () => {
      document.getElementById('whats-new').remove();
    });
  </script>
</body>
</html>
"""

NO_POPUP_HTML = """
<!DOCTYPE html>
<html>
<body>
  <h1>My Account</h1>
  <div class="overview-bill-card__price">$12.00</div>
</body>
</html>
"""

DELAYED_POPUP_HTML = """
<!DOCTYPE html>
<html>
<body>
  <h1>My Account</h1>
  <script>
    setTimeout(() => {
      const overlay = document.createElement('div');
      overlay.id = 'whats-new';
      overlay.setAttribute('role', 'dialog');
      overlay.innerHTML = '<h2>What\\'s new?</h2><button type="button" id="close-btn">CLOSE</button>';
      overlay.querySelector('#close-btn').addEventListener('click', () => overlay.remove());
      document.body.appendChild(overlay);
    }, 400);
  </script>
</body>
</html>
"""


async def _with_page(html: str, fn):
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, args=["--no-sandbox"])
        page = await browser.new_page()
        try:
            await page.set_content(html, wait_until="domcontentloaded")
            return await fn(page)
        finally:
            await browser.close()


def test_clicks_close_and_uncovers_account_ui():
    async def run(page):
        assert await page.get_by_text("What's new?").is_visible()
        dismissed = await dismiss_blocking_popups(page, wait_ms=500)
        assert dismissed is True
        assert await page.locator("#whats-new").count() == 0
        assert await page.get_by_text("My Account").is_visible()
        assert await page.locator(".overview-bill-card__price").inner_text() == "$88.12"
        closed = await page.evaluate("window.__popupClosed")
        assert closed is True

    asyncio.run(_with_page(WHATS_NEW_HTML, run))


def test_falls_back_to_ok_got_it_when_close_is_missing():
    async def run(page):
        dismissed = await dismiss_blocking_popups(page, wait_ms=500)
        assert dismissed is True
        assert await page.locator("#whats-new").count() == 0

    asyncio.run(_with_page(OK_ONLY_HTML, run))


def test_no_popup_is_a_no_op():
    async def run(page):
        dismissed = await dismiss_blocking_popups(page, wait_ms=200)
        assert dismissed is False
        assert await page.get_by_text("My Account").is_visible()

    asyncio.run(_with_page(NO_POPUP_HTML, run))


def test_waits_for_popup_then_clicks_close():
    async def run(page):
        dismissed = await dismiss_blocking_popups(page, wait_ms=2000)
        assert dismissed is True
        assert await page.locator("#whats-new").count() == 0

    asyncio.run(_with_page(DELAYED_POPUP_HTML, run))
