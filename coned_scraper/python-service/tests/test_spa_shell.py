"""HA ingress HTML rewrite for Android WebView."""

from spa_shell import ingress_base_href, rewrite_spa_index

VITE_INDEX = """<!DOCTYPE html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <script type="module" crossorigin src="./assets/index-abc.js"></script>
    <link rel="stylesheet" crossorigin href="./assets/index-abc.css">
    <link rel="modulepreload" crossorigin href="./assets/pdf-chunk.js">
  </head>
  <body>
    <div id="app"></div>
  </body>
</html>
"""


def test_ingress_path_gets_trailing_slash():
    href = ingress_base_href({"X-Ingress-Path": "/api/hassio_ingress/TOKEN"})
    assert href == "/api/hassio_ingress/TOKEN/"


def test_forwarded_prefix_used_when_ingress_path_missing():
    href = ingress_base_href({"X-Forwarded-Prefix": "/api/hassio_ingress/abc"})
    assert href == "/api/hassio_ingress/abc/"


def test_ingress_path_wins_over_forwarded_prefix():
    href = ingress_base_href(
        {
            "X-Ingress-Path": "/api/hassio_ingress/TOKEN",
            "X-Forwarded-Prefix": "/wrong",
        }
    )
    assert href == "/api/hassio_ingress/TOKEN/"


def test_no_prefix_uses_relative_base():
    assert ingress_base_href({}) == "./"
    assert ingress_base_href({"Host": "homeassistant.local"}) == "./"


def test_rejects_unsafe_prefix():
    assert ingress_base_href({"X-Ingress-Path": "https://evil.example/"}) == "./"
    assert ingress_base_href({"X-Ingress-Path": "/api/../secret"}) == "./"


def test_rewrite_injects_base_and_strips_cors_attrs():
    html = rewrite_spa_index(VITE_INDEX, "/api/hassio_ingress/TOKEN/")
    assert '<base href="/api/hassio_ingress/TOKEN/">' in html
    assert "crossorigin" not in html
    assert "modulepreload" not in html
    assert 'src="./assets/index-abc.js"' in html
    assert 'href="./assets/index-abc.css"' in html


def test_rewrite_replaces_existing_base():
    html = rewrite_spa_index(
        '<head><base href="/old/"></head>',
        "/api/hassio_ingress/NEW/",
    )
    assert html.count("<base") == 1
    assert '<base href="/api/hassio_ingress/NEW/">' in html
    assert "/old/" not in html


def test_rewrite_built_dist_index():
    from pathlib import Path

    dist = Path(__file__).resolve().parents[2] / "frontend" / "dist" / "index.html"
    html = rewrite_spa_index(dist.read_text(encoding="utf-8"), "/api/hassio_ingress/TOKEN/")
    assert '<base href="/api/hassio_ingress/TOKEN/">' in html
    assert "crossorigin" not in html
    assert 'src="./assets/' in html
    assert "Loading Con Edison" in html
