"""Dismiss Con Edison post-login overlays that cover the account UI."""

from __future__ import annotations

import logging
import re
from typing import Any, Awaitable, Callable, Optional

logger = logging.getLogger(__name__)

LogFn = Callable[[str, str], Awaitable[None]]

# Markers unique to the Dec 2026 "What's new?" / bill-clarity announcement.
POPUP_MARKERS = (
    "What's new?",
    "More Clarity. Same Bill.",
    "OK, GOT IT",
)

_CLOSE_NAME = re.compile(r"^\s*(close|×|✕|x)\s*$", re.I)
_OK_GOT_IT_NAME = re.compile(r"ok,?\s*got it", re.I)


async def _emit(log: Optional[LogFn], level: str, message: str) -> None:
    if log is not None:
        try:
            await log(level, message)
            return
        except Exception:
            pass
    if level == "error":
        logger.error(message)
    elif level == "warning":
        logger.warning(message)
    elif level == "debug":
        logger.debug(message)
    else:
        logger.info(message)


async def _is_visible(locator) -> bool:
    try:
        if await locator.count() == 0:
            return False
        return await locator.first.is_visible()
    except Exception:
        return False


async def _click_visible(locator, timeout_ms: int = 2000) -> bool:
    try:
        target = locator.first
        if await target.count() == 0:
            return False
        await target.wait_for(state="visible", timeout=timeout_ms)
        await target.click(timeout=timeout_ms, force=True)
        return True
    except Exception:
        return False


def _popup_locator(scope) -> Any:
    loc = scope.get_by_text("What's new?", exact=False)
    loc = loc.or_(scope.get_by_text("More Clarity. Same Bill.", exact=False))
    loc = loc.or_(scope.get_by_text("OK, GOT IT", exact=True))
    loc = loc.or_(scope.get_by_text("OK, GOT IT", exact=False))
    return loc


async def _popup_visible(scope, wait_ms: int) -> bool:
    loc = _popup_locator(scope)
    if await _is_visible(loc):
        return True
    if wait_ms <= 0:
        return False
    try:
        await loc.first.wait_for(state="visible", timeout=wait_ms)
        return True
    except Exception:
        return False


async def _click_close_control(scope) -> Optional[str]:
    """Click CLOSE / X first, then OK GOT IT. Returns the control that worked."""
    candidates = [
        ("CLOSE", scope.get_by_role("button", name=_CLOSE_NAME)),
        ("CLOSE", scope.get_by_role("link", name=_CLOSE_NAME)),
        ("CLOSE", scope.get_by_label(_CLOSE_NAME)),
        ("CLOSE", scope.get_by_text("CLOSE", exact=True)),
        ("CLOSE", scope.get_by_text("Close", exact=True)),
        ("CLOSE", scope.locator("button._pendo-close-guide, [class*='pendo-close'], [class*='close-guide']")),
        ("CLOSE", scope.locator("button[aria-label='Close'], button[aria-label='close'], button[title='Close']")),
        ("CLOSE", scope.locator("button:has-text('×'), button:has-text('✕')")),
        ("OK, GOT IT", scope.get_by_role("button", name=_OK_GOT_IT_NAME)),
        ("OK, GOT IT", scope.get_by_text("OK, GOT IT", exact=True)),
        ("OK, GOT IT", scope.get_by_text("OK, GOT IT", exact=False)),
    ]
    for label, locator in candidates:
        if await _click_visible(locator):
            return label
    return None


def _iter_scopes(page):
    yield page
    try:
        main = page.main_frame
    except Exception:
        main = None
    try:
        for frame in page.frames:
            if main is not None and frame == main:
                continue
            yield frame
    except Exception:
        return


async def dismiss_blocking_popups(
    page,
    wait_ms: int = 4000,
    log: Optional[LogFn] = None,
) -> bool:
    """
    If ConEd's post-login "What's new?" overlay is covering the page, click
    CLOSE (the X/close control) and continue. Falls back to OK, GOT IT.
    Never raises; returns True when a popup was dismissed.
    """
    try:
        dismissed = False
        first_scope = True
        for scope in _iter_scopes(page):
            this_wait = wait_ms if first_scope and not dismissed else 0
            first_scope = False
            if not await _popup_visible(scope, this_wait):
                continue
            await _emit(
                log,
                "info",
                "Detected post-login popup covering the UI; clicking CLOSE",
            )
            clicked = await _click_close_control(scope)
            if clicked is None:
                try:
                    await page.keyboard.press("Escape")
                    clicked = "Escape"
                except Exception:
                    clicked = None
            if clicked is None:
                await _emit(log, "warning", "Post-login popup found but CLOSE could not be clicked")
                continue
            loc = _popup_locator(scope)
            try:
                await loc.first.wait_for(state="hidden", timeout=5000)
            except Exception:
                pass
            still_up = await _is_visible(loc)
            if still_up and clicked != "OK, GOT IT":
                await _click_visible(scope.get_by_text("OK, GOT IT", exact=False))
                try:
                    await loc.first.wait_for(state="hidden", timeout=3000)
                except Exception:
                    pass
                still_up = await _is_visible(loc)
            if still_up:
                await _emit(
                    log,
                    "warning",
                    f"Clicked popup {clicked} but the overlay is still visible",
                )
                continue
            await _emit(log, "success", f"Dismissed post-login popup via {clicked}")
            dismissed = True
            wait_ms = 0
        return dismissed
    except Exception as e:
        await _emit(log, "debug", f"Popup dismiss skipped: {e}")
        return False
