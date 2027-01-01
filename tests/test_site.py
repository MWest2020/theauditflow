"""The product site under /site/: every page with the configured name, its assets, nothing else."""

from __future__ import annotations

import importlib.util
import re
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any
from urllib.parse import urljoin

from tests.conftest import WsClient
from theauditflow.api import auth
from theauditflow.api.app import create_app, site_pages
from theauditflow.config import Settings

REPO = Path(__file__).resolve().parents[1]
SITE = REPO / "site"
MEDIA = {".css": "text/css", ".svg": "image/svg+xml", ".woff2": "font/woff2", ".webp": "image/webp"}
ALL_PAGES = ["/site/" + k for k in site_pages(SITE)]
PAGES = [p for p in ALL_PAGES if not p.startswith("/site/preview/")]  # the live site
# Style previews: the same pages under /site/preview/<key>/, each with its own stylesheet.
PREVIEWS = tuple(k for k in ("a", "b", "c") if (SITE / "styles" / f"{k}.css").exists())
DUTCH = ["", "bewijs/", "normen/", "wat-je-krijgt/", "prijs/", "vertrouwen/", "open-source/"]
ENGLISH = ["en/", "en/proof/", "en/standards/", "en/what-you-get/", "en/pricing/", "en/trust/", "en/open-source/"]
# Anchors of the single page of 22 December, and where each section lives now.
MOVED = {
    "/site/": {
        "probleem": "bewijs/",
        "bewijs": "bewijs/",
        "werkwijze": "bewijs/#zelf-beslissen",
        "pakket": "wat-je-krijgt/",
        "b-02": "wat-je-krijgt/#b-02",
        "c-01": "wat-je-krijgt/#c-01",
        "eerlijk": "vertrouwen/",
        "privacy": "vertrouwen/#privacy",
        "prijs": "prijs/",
        "vragen": "prijs/#vragen",
        "contact": "prijs/#contact",
    },
    "/site/en/": {
        "problem": "proof/",
        "proof": "proof/",
        "how": "proof/#decide",
        "package": "what-you-get/",
        "b-02": "what-you-get/#b-02",
        "c-01": "what-you-get/#c-01",
        "honest": "trust/",
        "privacy": "trust/#privacy",
        "price": "pricing/",
        "questions": "pricing/#questions",
        "contact": "pricing/#contact",
    },
}


def ids(html: str) -> set[str]:
    return set(re.findall(r'\sid="([^"]+)"', html))


DOCS = "https://github.com/MWest2020/theauditflow/blob/main/docs/"


def test_the_site_has_seven_pages_in_each_language() -> None:
    assert sorted(PAGES) == sorted("/site/" + p for p in DUTCH + ENGLISH)


def test_each_style_preview_has_every_page_with_its_own_stylesheet(client: WsClient) -> None:
    for key in PREVIEWS:
        assert sorted(p for p in ALL_PAGES if p.startswith(f"/site/preview/{key}/")) == sorted(
            f"/site/preview/{key}/" + p for p in DUTCH + ENGLISH
        )
        html = client.get(f"/site/preview/{key}/prijs/").text
        assert f'href="../../../styles/{key}.css"' in html and 'href="../../../site.css"' not in html
        assert 'class="pv-bar"' in html
    assert 'class="pv-bar"' not in client.get("/site/prijs/").text  # the live site shows no preview bar


def test_pages_are_built_from_their_sources() -> None:
    spec = importlib.util.spec_from_file_location("build_site", REPO / "scripts/build_site.py")
    assert spec and spec.loader
    build = importlib.util.module_from_spec(spec)
    sys.modules["build_site"] = build  # dataclasses look the module up while it loads
    spec.loader.exec_module(build)
    assert build.main(["--check"]) == 0, "run `uv run python scripts/build_site.py`"


def test_site_pages_carry_the_display_name_and_set_no_cookie(client: WsClient) -> None:
    for path in PAGES:
        r = client.get(path)
        assert r.status_code == 200, path
        assert ('lang="en"' if path.startswith("/site/en/") else 'lang="nl"') in r.text, path
        assert "{{" not in r.text, path
        assert "set-cookie" not in r.headers
        assert "noindex" in r.text  # behind the login until the owner says it may be public
    assert client.get("/site/site.css").headers["content-type"].startswith("text/css")
    assert client.get("/site/favicon.svg").headers["content-type"].startswith("image/svg+xml")


def test_a_page_without_its_slash_redirects(client: WsClient) -> None:
    for path in ("/site", "/site/prijs", "/site/en", "/site/en/pricing"):
        r = client.get(path, follow_redirects=False)
        assert r.status_code == 308 and r.headers["location"] == path + "/", path


def test_one_setting_holds_the_contact_address(make_settings: Callable[..., Settings]) -> None:
    for f in [*SITE.rglob("*.html"), *(REPO / "site-src").rglob("*.html")]:
        assert "@westerweel" not in f.read_text(encoding="utf-8"), f  # only {{CONTACT_EMAIL}} in the files
    auth.throttle.reset()
    client = WsClient(create_app(make_settings(site_contact_email="hallo@example.nl")), base_url="https://testserver")
    for path in PAGES:
        html = client.get(path).text
        mails = re.findall(r'href="mailto:([^"?]+)', html)
        assert mails and set(mails) == {"hallo@example.nl"}, path
    assert "hallo@example.nl</a>" in client.get("/site/prijs/").text


def test_old_anchors_on_home_point_to_their_new_page(client: WsClient) -> None:
    """A link to /site/#prijs shows a note on Home with a link to the page the section moved to."""
    for home, moved in MOVED.items():
        html = client.get(home).text
        for anchor, target in moved.items():
            note = re.search(rf'<p class="moved-n" id="{anchor}">(.*?)</p>', html)
            assert note, f"{home}#{anchor}"
            assert f'href="{target}"' in note[1], f"{home}#{anchor}"
            page, _, frag = target.partition("#")
            if frag:
                assert frag in ids(client.get(urljoin(home, page)).text), target
    css = (SITE / "site.css").read_text(encoding="utf-8")
    assert "scroll-behavior: smooth" not in css  # a smooth scroll on a cold load could stop short of the anchor


def test_site_serves_every_asset_with_its_type(client: WsClient) -> None:
    assets = [p for p in SITE.rglob("*") if p.suffix in MEDIA]
    assert any(p.suffix == ".woff2" for p in assets) and any(p.suffix == ".webp" for p in assets)
    for p in assets:
        r = client.get("/site/" + p.relative_to(SITE).as_posix())
        assert r.status_code == 200, p
        assert r.headers["content-type"].startswith(MEDIA[p.suffix]), p
        assert "set-cookie" not in r.headers


def test_site_serves_only_its_own_files(client: WsClient) -> None:
    licence = next(SITE.glob("fonts/*/LICENSE*")).relative_to(SITE).as_posix()
    for path in (
        "/site/../pyproject.toml",
        "/site/%2e%2e/pyproject.toml",
        "/site/index.html.bak",
        "/site/nope.css",
        "/site/nope.webp",
        "/site/nope/",
        "/site/" + licence,  # kept in the repository for the font licence, not served
    ):
        assert client.get(path).status_code == 404, path


def test_site_has_no_scripts_forms_or_outside_requests() -> None:
    for page in [*SITE.rglob("*.html"), *(REPO / "site-src").rglob("*.html")]:
        text = page.read_text(encoding="utf-8")
        assert "<script" not in text and "<form" not in text, page
        assert "http://" not in text and "https://" not in text, page  # no outside requests, no trackers
    for sheet in SITE.rglob("*.css"):
        text = sheet.read_text(encoding="utf-8")
        assert "http://" not in text and "https://" not in text and "@import" not in text, sheet


def test_every_page_links_to_the_documentation(client: WsClient) -> None:
    for path in ALL_PAGES:
        html = client.get(path).text
        assert html.count(f'href="{DOCS}index.md#using-it"') == 3, path  # menu bar, small menu, footer
        assert f'href="{DOCS}how-to/first-scan.md"' in html, path


def test_every_link_on_the_site_resolves(client: WsClient) -> None:
    """Every relative href, src and srcset on every page and every url() in the stylesheet is served, and
    every anchor, on the same page or on another, has its target."""
    html_of = {p: client.get(p).text for p in ALL_PAGES}
    refs: set[str] = set()
    for page_path, html in html_of.items():
        for attr, value in re.findall(r'\s(href|src|srcset)="([^"]+)"', html):
            for ref in [v.strip().split(" ")[0] for v in value.split(",")] if attr == "srcset" else [value]:
                if ref.startswith(("mailto:", "data:")):
                    continue
                if ref.startswith("http"):  # the only way off the site: the documentation in the repository
                    assert attr == "href" and ref.startswith(DOCS), f"{page_path}: {ref}"
                    doc = ref.removeprefix(DOCS).partition("#")[0]
                    assert (REPO / "docs" / doc).is_file(), f"{page_path}: {ref} is not in docs/"
                    continue
                url, _, frag = urljoin(page_path, ref).partition("#")
                if frag:
                    target = html_of.get(url)
                    assert target is not None, f"{page_path}: {ref} is not a page"
                    assert frag in ids(target), f"{page_path}: anchor {ref} has no target"
                refs.add(url)
    for sheet in ["/site/site.css", *(f"/site/styles/{k}.css" for k in PREVIEWS)]:
        css = client.get(sheet).text
        urls = [u.strip("'\"") for u in re.findall(r"url\(([^)]+)\)", css)]
        refs |= {urljoin(sheet, u) for u in urls if not u.startswith(("data:", "#"))}
    for ref in sorted(refs):
        assert client.get(ref).status_code == 200, ref


def test_every_page_has_one_h1_and_the_same_menu(client: WsClient) -> None:
    for path in ALL_PAGES:
        html = client.get(path).text
        assert html.count("<h1") == 1, path
        home = path.endswith(("/site/", "/site/en/", "/a/", "/b/", "/c/", "/a/en/", "/b/en/", "/c/en/"))
        bar = 1 if path.startswith("/site/preview/") else 0  # the preview bar marks the current style
        assert html.count('aria-current="page"') == (1 if home else 2) + bar, path


def test_no_inline_styles() -> None:
    """The API's content security policy (`style-src 'self'`) refuses style attributes; one once collapsed a bar."""
    for page in [*SITE.rglob("*.html"), *(REPO / "site-src").rglob("*.html")]:
        assert not re.search(r"\sstyle=", page.read_text(encoding="utf-8")), page


def test_prices_are_concrete(client: WsClient) -> None:
    """One price per offer and no ranges anywhere (owner, 24 Dec); the prices are decided, so no proposal label,
    and the launch offer is stated as the owner put it (25 Dec)."""
    amount = r"€(?:&nbsp;|\s)?[\d.,]+"
    ranges = re.compile(rf"{amount}\s*(?:tot|to|-|\u2013)\s*(?:€(?:&nbsp;|\s)?)?[\d.,]+|\bvanaf\b|\bfrom about\b", re.I)
    for path in ALL_PAGES:
        html = client.get(path).text
        assert not ranges.search(html), path
        assert "nog niet vastgesteld" not in html.lower() and "not yet decided" not in html.lower(), path
    launch = {
        "/site/prijs/": "De eerste 10 klanten die een jaar Audit-klaar Plus nemen, krijgen een gratis adviesdag; "
        "een jaar Audit-klaar geeft een halve dag.",
        "/site/en/pricing/": "The first 10 customers who take a 1-year Audit-ready Plus get a free advice day; "
        "a 1-year Audit-ready gets a half day.",
    }
    for path, offer in launch.items():
        html = client.get(path).text
        assert offer in html, path
        nl = "prijs" in path
        for price in ("595", "1.745" if nl else "1,745", "1.150" if nl else "1,150", "69", "149"):
            assert price in html, (path, price)
        # a year is ten months, two months free (owner, 25 Dec, #17)
        for price in ("690", "1.490" if nl else "1,490"):
            assert price in html, (path, price)
        assert "828" not in html and ("1.788" if nl else "1,788") not in html, path


def _site_claims() -> Any:
    spec = importlib.util.spec_from_file_location("site_claims", REPO / "scripts" / "site_claims.py")
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules["site_claims"] = module
    spec.loader.exec_module(module)
    return module


def test_every_claim_on_the_site_has_an_entry_in_the_claims_table() -> None:
    """Proven-only rule: a claim sentence on any built page (live and previews, both languages) is listed in
    docs/reference/site-claims.yaml under a row of the claims table, which names its evidence or marks it
    planned. A new claim without an entry fails here; so does an entry no page carries any more."""
    missing, unknown, stale = _site_claims().problems()
    assert not missing, "claim sentences without an entry in docs/reference/site-claims.yaml:\n" + "\n".join(missing)
    assert not unknown, "entries whose id is not a row of docs/reference/site-claims.md:\n" + "\n".join(unknown)
    assert not stale, "entries no page carries any more:\n" + "\n".join(stale)


def test_every_quoted_document_sentence_on_the_site_is_in_the_synthetic_set() -> None:
    """A sentence on the site in quotation marks that the claims table files as sample data occurs word for
    word in a document of the synthetic set."""
    from theauditflow.analysis.quotes import verify_quote

    sc = _site_claims()
    texts = [p.read_text(encoding="utf-8") for p in (REPO / "eval" / "demo" / "documents" / "text").iterdir()]
    sample = [s for s, cid in sc.allowlist().items() if cid == "S01"]
    quoted = [s.strip("“”") for s in sample if s.startswith("“") and s.endswith("”")]
    assert len(quoted) >= 5
    for q in quoted:
        assert any(verify_quote(t, q) for t in texts), f"not in the synthetic set: {q}"
