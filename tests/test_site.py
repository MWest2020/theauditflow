"""The product site under /site/: both pages with the configured name, its assets, nothing else."""

from __future__ import annotations

from tests.conftest import WsClient


def test_site_pages_carry_the_display_name_and_set_no_cookie(client: WsClient) -> None:
    for path, lang in (("/site/", 'lang="nl"'), ("/site/en/", 'lang="en"')):
        r = client.get(path)
        assert r.status_code == 200, path
        assert lang in r.text and "{{" not in r.text
        assert "set-cookie" not in r.headers
        assert "noindex" in r.text  # behind the login until the owner says it may be public
    assert client.get("/site/site.css").headers["content-type"].startswith("text/css")
    assert client.get("/site/favicon.svg").headers["content-type"].startswith("image/svg+xml")


def test_site_serves_only_its_own_files(client: WsClient) -> None:
    assert client.get("/site", follow_redirects=False).headers["location"] == "/site/"
    for path in ("/site/../pyproject.toml", "/site/%2e%2e/pyproject.toml", "/site/index.html.bak", "/site/nope.css"):
        assert client.get(path).status_code == 404, path


def test_site_has_no_scripts_forms_or_outside_requests() -> None:
    from pathlib import Path

    root = Path(__file__).resolve().parents[1] / "site"
    for page in root.rglob("*.html"):
        text = page.read_text(encoding="utf-8")
        assert "<script" not in text and "<form" not in text, page
        assert "http://" not in text and "https://" not in text, page  # no outside requests, no trackers
