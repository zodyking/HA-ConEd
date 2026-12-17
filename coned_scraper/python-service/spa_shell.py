"""Rewrite the Vue index.html so HA ingress works in Android WebView.

The Companion app often loads add-on ingress without a trailing slash. Relative
URLs like ./assets/app.js then resolve one directory too high and 404, which
shows a white screen. Vite also emits crossorigin on module scripts; Android
WebView then fetches them without ingress cookies and the bundle never runs.

Inject <base href="{X-Ingress-Path}/"> and strip crossorigin so assets load.
"""

from __future__ import annotations

import html as html_lib
import re
from typing import Mapping

_SAFE_PREFIX = re.compile(r"^/[\w./-]*$")
_CROSSORIGIN_ATTR = re.compile(r"\s+crossorigin(?:=(?:\"[^\"]*\"|'[^']*'|[^\s>]+))?", re.I)
_MODULEPRELOAD = re.compile(r"<link\b[^>]*\brel=(?:\"|')modulepreload(?:\"|')[^>]*>\s*", re.I)
_BASE_TAG = re.compile(r"<base\b[^>]*>", re.I)
_HEAD_TAG = re.compile(r"(<head\b[^>]*>)", re.I)


def _header(headers: Mapping[str, str], name: str) -> str:
    if hasattr(headers, "get"):
        try:
            value = headers.get(name)
            if value:
                return str(value).strip()
        except Exception:
            pass
    lower = name.lower()
    for key, value in headers.items():
        if str(key).lower() == lower and value:
            return str(value).strip()
    return ""


def ingress_base_href(headers: Mapping[str, str] | None) -> str:
    """Absolute ingress prefix with a trailing slash, or './' for direct access."""
    if not headers:
        return "./"
    raw = _header(headers, "X-Ingress-Path") or _header(headers, "X-Forwarded-Prefix")
    raw = raw.rstrip("/")
    if raw.startswith("/") and ".." not in raw and _SAFE_PREFIX.match(raw):
        return raw + "/"
    return "./"


def rewrite_spa_index(html: str, base_href: str) -> str:
    """Make the Vite shell safe for HA Android WebView / ingress."""
    if not html:
        return html
    href = base_href.strip() or "./"
    escaped = html_lib.escape(href, quote=True)
    base_tag = f'<base href="{escaped}">'
    html = _CROSSORIGIN_ATTR.sub("", html)
    html = _MODULEPRELOAD.sub("", html)
    if _BASE_TAG.search(html):
        html = _BASE_TAG.sub(base_tag, html, count=1)
    elif _HEAD_TAG.search(html):
        html = _HEAD_TAG.sub(rf"\1\n    {base_tag}", html, count=1)
    return html
