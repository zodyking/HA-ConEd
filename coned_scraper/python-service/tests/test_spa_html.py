"""Inline SPA HTML so Android WebView does not need a second script request."""

from pathlib import Path

from spa_html import ingress_prefix, render_spa_index


def _write_dist(tmp_path: Path) -> Path:
    dist = tmp_path / "dist"
    assets = dist / "assets"
    assets.mkdir(parents=True)
    (assets / "app.js").write_text(
        'var boot="./assets/logo.gif"; var x="</script>";',
        encoding="utf-8",
    )
    (dist / "index.html").write_text(
        """<!DOCTYPE html>
<html><head>
<script defer src="./assets/app.js"></script>
<link rel="icon" href="./images/logo.svg" />
</head>
<body><div id="boot">Loading Con Edison…</div><div id="app"></div></body>
</html>
""",
        encoding="utf-8",
    )
    return dist


def test_ingress_prefix_from_header():
    assert ingress_prefix({"X-Ingress-Path": "/api/hassio_ingress/TOKEN"}) == "/api/hassio_ingress/TOKEN/"
    assert ingress_prefix({"X-Forwarded-Prefix": "/api/hassio_ingress/abc/"}) == "/api/hassio_ingress/abc/"
    assert ingress_prefix({"X-Ingress-Path": "https://evil.example"}) == ""
    assert ingress_prefix({"X-Ingress-Path": "/api/../secret"}) == ""
    assert ingress_prefix({}) == ""


def test_render_inlines_script_and_rewrites_prefix(tmp_path):
    dist = _write_dist(tmp_path)
    html = render_spa_index(dist, {"X-Ingress-Path": "/api/hassio_ingress/TOKEN"}, "1.3.108")
    assert 'src="./assets/app.js"' not in html
    assert "<script defer" not in html
    assert 'var boot="/api/hassio_ingress/TOKEN/assets/logo.gif"' in html
    assert "<\\/script>" in html
    assert html.lower().count("</script>") == 1
    assert '<base href="/api/hassio_ingress/TOKEN/">' in html
    assert 'href="/api/hassio_ingress/TOKEN/images/logo.svg"' in html
    assert "Loading Con Edison… 1.3.108" in html
    assert html.rfind("<script>") > html.rfind('id="app"')


def test_render_direct_access_keeps_relative_assets(tmp_path):
    dist = _write_dist(tmp_path)
    html = render_spa_index(dist, {}, "1.3.108")
    assert "<base " not in html
    assert 'var boot="./assets/logo.gif"' in html
    assert 'src="./assets/app.js"' not in html
