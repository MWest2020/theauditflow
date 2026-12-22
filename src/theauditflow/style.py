"""The organisation's style: primary colour per theme with a WCAG contrast check, and a safe logo.

Colours: the owner gives one primary colour (light theme) and, optionally, one for the dark theme;
without it the dark one is derived (the same hue, lighter until it reads on the dark surfaces). Every
pair the interface draws with the colour must reach WCAG AA for normal text, 4.5:1, in both themes, or
the colour is refused. The surfaces are the product's own tokens (web/src/styles.css); a test keeps
both in step.

Logo: PNG or JPEG, recognised by their first bytes, or SVG rebuilt from an allowlist of elements and
attributes (no script, no event handlers, no external references, no DOCTYPE). At most 200 KB. It is
served as an image with its own Content-Security-Policy (sandbox), so even a missed construct cannot
run in the page.
"""

from __future__ import annotations

import colorsys
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from typing import Literal

AA = 4.5
LOGO_MAX_BYTES = 200 * 1024

# The surfaces of each theme (web/src/styles.css) that the accent is drawn on as text, and the two
# candidate text colours for the accent's own background (buttons).
SURFACES: dict[str, dict[str, str]] = {
    "light": {"page background": "#f5f6f8", "card": "#ffffff", "table header": "#eceef2"},
    "dark": {"page background": "#101316", "card": "#181c20", "table header": "#20252a"},
}
INKS: dict[str, tuple[str, ...]] = {"light": ("#ffffff", "#15181c"), "dark": ("#0c1716", "#ffffff")}

Theme = Literal["light", "dark"]
HEX = re.compile(r"^#[0-9a-f]{6}$")


class StyleError(ValueError):
    def __init__(self, code: str, detail: str) -> None:
        super().__init__(detail)
        self.code, self.detail = code, detail


# --- colour -----------------------------------------------------------------------------------------


def normalise(colour: str) -> str:
    c = colour.strip().lower()
    if not HEX.match(c):
        raise StyleError("bad_colour", f"{colour!r} is not a colour like #1a5f7a.")
    return c


def _rgb(colour: str) -> tuple[float, float, float]:
    c = normalise(colour)
    return int(c[1:3], 16) / 255, int(c[3:5], 16) / 255, int(c[5:7], 16) / 255


def _hex(r: float, g: float, b: float) -> str:
    return "#" + "".join(f"{round(max(0.0, min(1.0, x)) * 255):02x}" for x in (r, g, b))


def luminance(colour: str) -> float:
    def lin(v: float) -> float:
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4

    r, g, b = _rgb(colour)
    return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)


def contrast(a: str, b: str) -> float:
    la, lb = luminance(a), luminance(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def ink_for(accent: str, theme: Theme) -> str:
    """The text colour for the accent's background: whichever candidate reads best."""
    return max(INKS[theme], key=lambda ink: contrast(ink, accent))


@dataclass(frozen=True)
class Pair:
    theme: Theme
    pair: str
    foreground: str
    background: str
    ratio: float

    @property
    def ok(self) -> bool:
        return self.ratio >= AA


def pairs(accent: str, theme: Theme) -> list[Pair]:
    out = [Pair(theme, f"link on {name}", accent, bg, contrast(accent, bg)) for name, bg in SURFACES[theme].items()]
    ink = ink_for(accent, theme)
    out.append(Pair(theme, "text on a primary button", ink, accent, contrast(ink, accent)))
    return out


def derive_dark(accent: str) -> str:
    """The same hue, lighter until every dark-theme pair passes (with a small margin)."""
    r, g, b = _rgb(accent)
    h, lightness, sat = colorsys.rgb_to_hls(r, g, b)
    sat = min(sat, 0.85)
    step = max(lightness, 0.45)
    while step <= 0.97:
        candidate = _hex(*colorsys.hls_to_rgb(h, step, sat))
        if all(p.ratio >= AA + 0.2 for p in pairs(candidate, "dark")):
            return candidate
        step += 0.01
    return _hex(*colorsys.hls_to_rgb(h, 0.85, min(sat, 0.4)))


@dataclass(frozen=True)
class Checked:
    accent: str | None
    accent_dark: str | None
    dark_derived: bool
    pairs: list[Pair]

    @property
    def ok(self) -> bool:
        return all(p.ok for p in self.pairs)

    def failure(self) -> str:
        bad = [p for p in self.pairs if not p.ok]
        if not bad:
            return ""
        worst = min(bad, key=lambda p: p.ratio)
        colour = worst.foreground if worst.pair.startswith("link") else worst.background
        return (
            f"{colour} does not reach {AA}:1 in the {worst.theme} theme: {worst.ratio:.1f}:1 for {worst.pair}. "
            f"Choose a {'darker' if worst.theme == 'light' else 'lighter'} colour."
        )


def check(accent: str | None, accent_dark: str | None = None) -> Checked:
    """Both themes' pairs for a primary colour; None means the product's own colours (always fine)."""
    if accent is None:
        return Checked(None, None, True, [])
    a = normalise(accent)
    d = normalise(accent_dark) if accent_dark else derive_dark(a)
    return Checked(a, d, accent_dark is None, pairs(a, "light") + pairs(d, "dark"))


# --- logo -------------------------------------------------------------------------------------------

SVG_NS = "http://www.w3.org/2000/svg"
XLINK_NS = "http://www.w3.org/1999/xlink"
ELEMENTS = frozenset(
    {
        "svg", "g", "path", "rect", "circle", "ellipse", "line", "polyline", "polygon", "defs", "title", "desc",
        "linearGradient", "radialGradient", "stop", "clipPath", "mask", "symbol", "use", "text", "tspan",
    }
)  # fmt: skip
ATTRIBUTES = frozenset(
    {
        "id", "d", "x", "y", "x1", "x2", "y1", "y2", "cx", "cy", "r", "rx", "ry", "fx", "fy", "width", "height",
        "viewBox", "preserveAspectRatio", "points", "fill", "fill-opacity", "fill-rule", "clip-rule", "stroke",
        "stroke-width", "stroke-linecap", "stroke-linejoin", "stroke-miterlimit", "stroke-dasharray",
        "stroke-dashoffset", "stroke-opacity", "opacity", "transform", "offset", "stop-color", "stop-opacity",
        "gradientUnits", "gradientTransform", "spreadMethod", "clip-path", "clipPathUnits", "mask",
        "maskUnits", "font-family", "font-size", "font-weight", "font-style", "text-anchor",
        "dominant-baseline", "letter-spacing", "version", "href",
    }
)  # fmt: skip
URL_REF = re.compile(r"url\(\s*#[A-Za-z_][\w.-]*\s*\)")
BAD_VALUE = re.compile(r"url\(|javascript:|data:|expression\(|@import|&#", re.IGNORECASE)
MAGIC = {"image/png": b"\x89PNG\r\n\x1a\n", "image/jpeg": b"\xff\xd8\xff"}


def _local(tag: str) -> tuple[str, str]:
    if tag.startswith("{"):
        ns, _, name = tag[1:].partition("}")
        return ns, name
    return "", tag


def _clean(el: ET.Element) -> ET.Element | None:
    ns, name = _local(el.tag)
    if ns != SVG_NS or name not in ELEMENTS:
        return None
    out = ET.Element(name)  # unqualified; the root declares the SVG namespace as the default
    for key, value in el.attrib.items():
        a_ns, a_name = _local(key)
        if a_ns not in ("", XLINK_NS) or a_name not in ATTRIBUTES or (a_ns == XLINK_NS and a_name != "href"):
            continue
        if a_name == "href":
            if not re.fullmatch(r"#[A-Za-z_][\w.-]*", value.strip()):
                continue
            out.set("href", value.strip())
            continue
        if BAD_VALUE.search(URL_REF.sub("", value)):
            continue
        out.set(a_name, value)
    if el.text and name in ("title", "desc", "text", "tspan"):
        out.text = el.text
    for child in el:
        cleaned = _clean(child)
        if cleaned is not None:
            if child.tail and name in ("text", "tspan"):
                cleaned.tail = child.tail
            out.append(cleaned)
    return out


def sanitise_svg(data: bytes) -> bytes:
    head = data[:4096].lower()
    if b"<!doctype" in head or b"<!entity" in data.lower():
        raise StyleError("logo_unsafe", "The SVG has a DOCTYPE or entities; save it as plain SVG.")
    try:
        root = ET.fromstring(data)  # noqa: S314 - no DOCTYPE (checked above), so no entities; rebuilt below
    except ET.ParseError:
        raise StyleError("logo_unreadable", "The SVG is not well-formed XML.") from None
    if _local(root.tag) != (SVG_NS, "svg"):
        raise StyleError("logo_unreadable", "The file is not an SVG image.")
    cleaned = _clean(root)
    assert cleaned is not None
    cleaned.set("xmlns", SVG_NS)
    out: bytes = ET.tostring(cleaned, encoding="utf-8", xml_declaration=False)
    return out


def check_logo(content_type: str, data: bytes) -> bytes:
    """The bytes to store, or StyleError. PNG/JPEG must start with their signature; SVG is rebuilt."""
    if not data:
        raise StyleError("logo_empty", "The file is empty.")
    if len(data) > LOGO_MAX_BYTES:
        raise StyleError("logo_too_large", f"The logo is {len(data) // 1024} KB; the limit is 200 KB.")
    if content_type == "image/svg+xml":
        out = sanitise_svg(data)
        if len(out) > LOGO_MAX_BYTES:
            raise StyleError("logo_too_large", "The logo is larger than 200 KB.")
        return out
    magic = MAGIC.get(content_type)
    if magic is None:
        raise StyleError("logo_type", "Use a PNG, JPEG or SVG file.")
    if not data.startswith(magic):
        raise StyleError("logo_type", f"The file is not a {content_type.split('/')[1].upper()} image.")
    return data
