"""Serve the add-on UI as one HTML document.

Home Assistant Companion on Android loads the add-on inside an iframe. A
second request for the JS bundle often fails there (missing ingress cookie,
or a URL without a trailing slash so ./assets resolves one directory too
high). Desktop browsers send that follow-up request, so the same build looks
fine everywhere except the tablet. Inline the bundle so the UI does not
depend on it.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Mapping

_SAFE_PREFIX = re.compile(r"^/[\w./-]*$")
_SCRIPT_SRC = re.compile(
    r'<script\b[^>]*\bsrc="(\./assets/[^"]+\.js)"[^>]*>\s*</script>',
    re.I,
)


def _header(headers: Mapping[str, str], name: str) -> str:
    getter = getattr(headers, "get", None)
    if callable(getter):
        try:
            value = getter(name)
            if value:
                return str(value).strip()
        except Exception:
            pass
    lower = name.lower()
    for key, value in headers.items():
        if str(key).lower() == lower and value:
            return str(value).strip()
    return ""


def ingress_prefix(headers: Mapping[str, str] | None) -> str:
    """Public ingress path with a trailing slash, or '' when opened directly."""
    if not headers:
        return ""
    raw = _header(headers, "X-Ingress-Path") or _header(headers, "X-Forwarded-Prefix")
    raw = raw.split("?", 1)[0].split("#", 1)[0].rstrip("/")
    if raw.startswith("/") and ".." not in raw and _SAFE_PREFIX.match(raw):
        return raw + "/"
    return ""


def render_spa_index(dist: Path, headers: Mapping[str, str] | None, version: str) -> str:
    """Return index.html with the UI script inlined and ingress URLs absolute."""
    index_path = dist / "index.html"
    html = index_path.read_text(encoding="utf-8")
    prefix = ingress_prefix(headers)
    match = _SCRIPT_SRC.search(html)
    if match:
        rel = match.group(1)[2:]  # drop ./
        js_path = dist / rel
        if js_path.is_file():
            js = js_path.read_text(encoding="utf-8")
            if prefix:
                js = js.replace("./assets/", prefix + "assets/")
                js = js.replace("./images/", prefix + "images/")
            js = re.sub(r"</script", r"<\\/script", js, flags=re.I)
            # Inline scripts ignore defer. Keep this at the end of <body> so #app exists.
            html = html[: match.start()] + html[match.end() :]
            inline = f"<script>\n{js}\n</script>"
            if "</body>" in html:
                html = html.replace("</body>", inline + "\n  </body>", 1)
            else:
                html += inline
    if prefix:
        html = html.replace('href="./', f'href="{prefix}')
        html = html.replace("src=\"./", f'src="{prefix}')
        if "<base " not in html.lower():
            html = html.replace("<head>", f'<head>\n    <base href="{prefix}">', 1)
    label = f"Loading Con Edison… {version}"
    html = html.replace("Loading Con Edison…", label)
    return html
