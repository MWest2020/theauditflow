"""The planned audit and the organisation's style: permissions, contrast refusal, logo sanitising, log."""

from __future__ import annotations

import base64
import re
from pathlib import Path

import pytest

from tests.conftest import WsClient
from tests.test_access import PNG_B64, audit_id
from theauditflow.style import AA, SURFACES, StyleError, check, check_logo, contrast, derive_dark, sanitise_svg

STYLES = Path(__file__).resolve().parents[1] / "web" / "src" / "styles.css"


def b64(data: bytes) -> str:
    return base64.b64encode(data).decode()


# --- contrast -------------------------------------------------------------------------------------


def test_contrast_matches_wcag_reference_values() -> None:
    assert contrast("#000000", "#ffffff") == pytest.approx(21.0)
    assert contrast("#777777", "#ffffff") == pytest.approx(4.48, abs=0.01)
    assert contrast("#ffffff", "#ffffff") == pytest.approx(1.0)


def test_surfaces_are_the_stylesheet_tokens() -> None:
    css = STYLES.read_text(encoding="utf-8")
    light = re.search(r":root \{(.*?)\}", css, re.S)
    dark = re.search(r':root\[data-theme="dark"\] \{(.*?)\}', css, re.S)
    assert light and dark
    for theme, block in (("light", light.group(1)), ("dark", dark.group(1))):
        tokens = dict(re.findall(r"--([\w-]+):\s*(#[0-9a-f]{6})", block))
        assert [tokens["bg"], tokens["surface"], tokens["surface-2"]] == list(SURFACES[theme].values())


@pytest.mark.parametrize("colour", ["#175e59", "#1a5fd0", "#c00000", "#5b2a86", "#000000", "#0b3d91"])
def test_dark_variant_is_derived_and_passes(colour: str) -> None:
    got = check(colour)
    assert got.ok and got.dark_derived
    assert all(contrast(got.accent_dark or "", bg) >= AA for bg in SURFACES["dark"].values())
    assert derive_dark(colour) == got.accent_dark


@pytest.mark.parametrize("colour", ["#e8c547", "#ffffff", "#7fbfff", "#9aa0a6"])
def test_light_colours_are_refused(colour: str) -> None:
    got = check(colour)
    assert not got.ok and "light theme" in got.failure()


def test_a_given_dark_colour_that_fails_is_refused() -> None:
    got = check("#175e59", "#1b1f23")
    assert not got.ok and "dark theme" in got.failure()


# --- logo -----------------------------------------------------------------------------------------

EVIL = b"""<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink"
  viewBox="0 0 10 10" onload="alert(1)">
  <script>alert(2)</script>
  <foreignObject><iframe xmlns="http://www.w3.org/1999/xhtml" src="https://evil.example"/></foreignObject>
  <rect width="5" height="5" fill="url(#g)" style="background:url(https://evil.example/x)"/>
  <rect fill="url(https://evil.example/x)" onclick="x()"/>
  <use xlink:href="https://evil.example/s.svg#a"/>
  <use href="#ok"/>
  <image href="data:image/png;base64,AAAA"/>
  <a href="javascript:alert(3)"><path d="M0 0h1"/></a>
</svg>"""


def test_svg_is_rebuilt_from_the_allowlist() -> None:
    out = sanitise_svg(EVIL).decode()
    for bad in (
        "script",
        "onload",
        "onclick",
        "foreignObject",
        "iframe",
        "evil.example",
        "style",
        "image",
        "javascript",
    ):
        assert bad not in out, bad
    assert 'fill="url(#g)"' in out and 'href="#ok"' in out and "<rect" in out


@pytest.mark.parametrize(
    "data",
    [
        b'<?xml version="1.0"?><!DOCTYPE svg [<!ENTITY a "aaaa">]><svg xmlns="http://www.w3.org/2000/svg">&a;</svg>',
        b"<html><body/></html>",
        b"<svg",
    ],
)
def test_svg_with_doctype_or_not_svg_is_refused(data: bytes) -> None:
    with pytest.raises(StyleError):
        sanitise_svg(data)


def test_logo_type_and_size() -> None:
    png = base64.b64decode(PNG_B64)
    assert check_logo("image/png", png) == png
    with pytest.raises(StyleError, match="not a JPEG"):
        check_logo("image/jpeg", png)
    with pytest.raises(StyleError, match="not a PNG"):
        check_logo("image/png", b"<svg/>")
    with pytest.raises(StyleError, match="200 KB"):
        check_logo("image/png", png + b"\0" * 210_000)


# --- through the API, per role --------------------------------------------------------------------


def test_only_the_owner_sets_the_style_and_it_is_logged(roles: dict[str, WsClient]) -> None:
    for name in ("consultant", "auditor", "viewer"):
        assert roles[name].put("/v1/style", json={"display_name": "X", "accent": "#175e59"}).status_code == 403
        r = roles[name].put("/v1/style/logo", json={"content_type": "image/png", "data_base64": PNG_B64})
        assert r.status_code == 403
    owner = roles["owner"]
    r = owner.put("/v1/style", json={"display_name": "Noordwal", "accent": "#1A5FD0"})
    assert r.status_code == 200, r.text
    body = r.json()
    assert (body["display_name"], body["accent"], body["accent_dark_derived"]) == ("Noordwal", "#1a5fd0", True)
    assert body["accent_ink"] == "#ffffff" and body["accent_dark"]
    for name in ("viewer", "auditor", "consultant", "owner"):  # everyone sees it
        style = roles[name].get("/v1/overview").json()["style"]
        assert style["accent"] == "#1a5fd0" and style["display_name"] == "Noordwal"
    events = owner.get("/v1/events", params={"action": "style.change"}).json()["events"]
    assert [e["outcome"] for e in events] == ["ok", "denied", "denied", "denied"]


def test_contrast_refusal_says_why_and_stores_nothing(roles: dict[str, WsClient]) -> None:
    owner = roles["owner"]
    r = owner.post("/v1/style/check", json={"accent": "#e8c547"})
    assert r.status_code == 200 and r.json()["ok"] is False
    assert {p["theme"] for p in r.json()["pairs"]} == {"light", "dark"}
    r = owner.put("/v1/style", json={"display_name": "", "accent": "#e8c547"})
    assert r.status_code == 422 and r.json()["code"] == "contrast_too_low"
    assert "4.5:1" in r.json()["detail"] and "light theme" in r.json()["detail"]
    assert owner.get("/v1/overview").json()["style"]["accent"] is None
    assert owner.put("/v1/style", json={"accent": "red"}).status_code == 422
    refused = owner.get("/v1/events", params={"action": "style.change"}).json()["events"]
    assert [e["outcome"] for e in refused] == ["refused"]


def test_logo_upload_serve_and_remove(roles: dict[str, WsClient]) -> None:
    owner, viewer = roles["owner"], roles["viewer"]
    assert viewer.get("/v1/style/logo").status_code == 404
    r = owner.put("/v1/style/logo", json={"content_type": "image/svg+xml", "data_base64": b64(EVIL)})
    assert r.status_code == 200, r.text
    url = r.json()["logo_url"]
    got = viewer.get(url)
    assert got.status_code == 200 and got.headers["content-type"] == "image/svg+xml"
    assert "sandbox" in got.headers["content-security-policy"] and got.headers["x-content-type-options"] == "nosniff"
    assert b"script" not in got.content and b"onload" not in got.content
    bad = owner.put("/v1/style/logo", json={"content_type": "image/jpeg", "data_base64": PNG_B64})
    assert bad.status_code == 422 and bad.json()["code"] == "logo_type"
    assert owner.put("/v1/style/logo", json={"content_type": "image/png", "data_base64": "!!"}).status_code == 422
    assert owner.delete("/v1/style/logo").json()["logo_url"] is None
    assert viewer.get("/v1/style/logo").status_code == 404
    actions = [(e["action"], e["outcome"]) for e in owner.get("/v1/events").json()["events"]]
    assert ("style.logo", "ok") in actions and ("style.logo", "refused") in actions
    assert ("style.logo_remove", "ok") in actions


def test_style_stays_in_its_workspace(roles: dict[str, WsClient], as_user: object) -> None:
    owner = roles["owner"]
    owner.put("/v1/style", json={"display_name": "Noordwal", "accent": "#5b2a86"})
    b = owner.post("/v1/workspaces", json={"name": "Second client B.V."}).json()["id"]
    owner.ws = b
    style = owner.get("/v1/overview").json()["style"]
    assert style["accent"] is None and style["display_name"] == "Second client B.V."


# --- the planned audit ----------------------------------------------------------------------------


def test_plan_the_audit(roles: dict[str, WsClient]) -> None:
    consultant, auditor, viewer = roles["consultant"], roles["auditor"], roles["viewer"]
    a = audit_id(consultant)
    assert consultant.get("/v1/overview").json()["audit_plan"]["planned_on"] is None
    body = {"planned_on": "2027-03-03", "auditor_name": "J. Jansen", "auditor_org": "Cert B.V.", "scope_note": "HQ"}
    assert viewer.put(f"/v1/audits/{a}/plan", json=body).status_code == 403
    assert auditor.put(f"/v1/audits/{a}/plan", json=body).status_code == 403
    r = consultant.put(f"/v1/audits/{a}/plan", json=body)
    assert r.status_code == 200, r.text
    plan = viewer.get("/v1/overview").json()["audit_plan"]
    assert (plan["planned_on"], plan["auditor_org"], plan["updated_by"]) == (
        "2027-03-03",
        "Cert B.V.",
        "consultant@example.org",
    )
    assert isinstance(plan["days_to_go"], int)
    assert consultant.put(f"/v1/audits/{a}/plan", json={**body, "planned_on": "soon"}).status_code == 422
    assert consultant.put("/v1/audits/00000000-0000-0000-0000-000000000000/plan", json=body).status_code == 404
    caps = consultant.get("/v1/overview").json()["capabilities"]
    assert caps["plan_audit"] and not caps["manage_style"]
    logged = auditor.get("/v1/events", params={"action": "audit.plan"}).json()["events"]
    assert [e["outcome"] for e in logged] == ["ok", "denied", "denied"]


def test_export_carries_the_organisation_name_colour_and_logo(roles: dict[str, WsClient]) -> None:
    import io

    from openpyxl import load_workbook

    owner = roles["owner"]
    assert owner.put("/v1/style", json={"display_name": "Noordwal", "accent": "#1A5FD0"}).status_code == 200
    assert owner.put("/v1/style/logo", json={"content_type": "image/png", "data_base64": PNG_B64}).status_code == 200
    o = owner.get("/v1/overview").json()
    data = owner.get(o["links"]["export_xlsx"]).content
    wb = load_workbook(io.BytesIO(data))
    scan = wb["Scan"]
    assert ("Organisation", "Noordwal") in [(r[0].value, r[1].value) for r in scan.iter_rows()]
    for ws in wb.worksheets:  # header row in the organisation's colour, its name on every printed page
        assert ws["A1"].fill.fgColor.rgb.endswith("1A5FD0")
        assert ws.oddHeader.left.text == "Noordwal"
    # The PNG logo sits beside the scan facts (openpyxl reads images back only with Pillow: look in the zip).
    import zipfile

    media = [n for n in zipfile.ZipFile(io.BytesIO(data)).namelist() if n.startswith("xl/media/")]
    assert media == ["xl/media/image1.png"]


def test_logo_size_is_read_without_pillow() -> None:
    from theauditflow.export.xlsx import _size

    png = base64.b64decode(PNG_B64)
    assert _size("image/png", png) is not None
    jpeg = b"\xff\xd8" + b"\xff\xe0\x00\x04ab" + b"\xff\xc0\x00\x11\x08\x00\x30\x00\x50" + b"\x00" * 12
    assert _size("image/jpeg", jpeg) == (80, 48)
    assert _size("image/svg+xml", b"<svg/>") is None and _size("image/png", b"not a png") is None
