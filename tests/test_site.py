"""The product site under /site/: both pages with the configured name, its assets, nothing else."""

from __future__ import annotations

import re
from pathlib import Path
from urllib.parse import urljoin

from tests.conftest import WsClient

SITE = Path(__file__).resolve().parents[1] / "site"
MEDIA = {".css": "text/css", ".svg": "image/svg+xml", ".woff2": "font/woff2", ".webp": "image/webp"}


def test_site_pages_carry_the_display_name_and_set_no_cookie(client: WsClient) -> None:
    for path, lang in (("/site/", 'lang="nl"'), ("/site/en/", 'lang="en"')):
        r = client.get(path)
        assert r.status_code == 200, path
        assert lang in r.text and "{{" not in r.text
        assert "set-cookie" not in r.headers
        assert "noindex" in r.text  # behind the login until the owner says it may be public
    assert client.get("/site/site.css").headers["content-type"].startswith("text/css")
    assert client.get("/site/favicon.svg").headers["content-type"].startswith("image/svg+xml")


def test_site_serves_every_asset_with_its_type(client: WsClient) -> None:
    assets = [p for p in SITE.rglob("*") if p.suffix in MEDIA]
    assert any(p.suffix == ".woff2" for p in assets) and any(p.suffix == ".webp" for p in assets)
    for p in assets:
        r = client.get("/site/" + p.relative_to(SITE).as_posix())
        assert r.status_code == 200, p
        assert r.headers["content-type"].startswith(MEDIA[p.suffix]), p
        assert "set-cookie" not in r.headers


def test_site_serves_only_its_own_files(client: WsClient) -> None:
    assert client.get("/site", follow_redirects=False).headers["location"] == "/site/"
    licence = next(SITE.glob("fonts/*/LICENSE*")).relative_to(SITE).as_posix()
    for path in (
        "/site/../pyproject.toml",
        "/site/%2e%2e/pyproject.toml",
        "/site/index.html.bak",
        "/site/nope.css",
        "/site/nope.webp",
        "/site/" + licence,  # kept in the repository for the font licence, not served
    ):
        assert client.get(path).status_code == 404, path


def test_site_has_no_scripts_forms_or_outside_requests() -> None:
    for page in SITE.rglob("*.html"):
        text = page.read_text(encoding="utf-8")
        assert "<script" not in text and "<form" not in text, page
        assert "http://" not in text and "https://" not in text, page  # no outside requests, no trackers
    for sheet in SITE.rglob("*.css"):
        text = sheet.read_text(encoding="utf-8")
        assert "http://" not in text and "https://" not in text and "@import" not in text, sheet


def test_every_link_on_the_site_resolves(client: WsClient) -> None:
    """Every relative href, src and srcset in the pages and every url() in the stylesheet is served."""
    refs: set[str] = set()
    for page_path in ("/site/", "/site/en/"):
        html = client.get(page_path).text
        ids = set(re.findall(r'\sid="([^"]+)"', html))
        for attr, value in re.findall(r'\s(href|src|srcset)="([^"]+)"', html):
            for ref in [v.strip().split(" ")[0] for v in value.split(",")] if attr == "srcset" else [value]:
                if ref.startswith(("mailto:", "data:")):
                    continue
                if ref.startswith("#"):
                    assert ref[1:] in ids, f"{page_path}: anchor {ref} has no target"
                    continue
                refs.add(urljoin(page_path, ref.split("#")[0]))
    css = client.get("/site/site.css").text
    urls = [u.strip("'\"") for u in re.findall(r"url\(([^)]+)\)", css)]
    refs |= {urljoin("/site/site.css", u) for u in urls if not u.startswith(("data:", "#"))}
    for ref in sorted(refs):
        assert client.get(ref).status_code == 200, ref
