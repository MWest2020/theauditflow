"""Build the binary forms of the synthetic set (add-demo task 5.1) from the text forms.

    uv run python scripts/build_demo_set.py          # write eval/demo/documents/files/
    uv run python scripts/build_demo_set.py --check  # fail when the committed files differ from a fresh build

Output is byte-for-byte reproducible: no timestamps except the fixed document dates below, zip entries
with a fixed date. Layout follows the demo-evaluation spec: one folder per source, Nextcloud first.
PDFs are written by hand (Helvetica, WinAnsiEncoding), DOCX by hand (headings and paragraphs),
XLSX with openpyxl and then re-zipped with fixed dates. The scan without a text layer is an
image-only PDF; the logo is a small PNG.
"""

from __future__ import annotations

import argparse
import io
import re
import struct
import sys
import tempfile
import zipfile
import zlib
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from xml.sax.saxutils import escape

import openpyxl

ROOT = Path(__file__).resolve().parents[1]
TEXT = ROOT / "eval" / "demo" / "documents" / "text"
OUT = ROOT / "eval" / "demo" / "documents" / "files"
ZIP_DATE = (1980, 1, 1, 0, 0, 0)


@dataclass(frozen=True)
class Doc:
    id: str
    folder: str  # nextcloud | drive
    name: str  # file name in the source
    form: str  # docx | xlsx | pdf | md | txt | scan | png | copy
    text: str | None  # text form under documents/text/
    modified: str  # yyyy-mm-dd, also written into the document's own properties
    author: str


DOCS: tuple[Doc, ...] = (
    Doc(
        "N1",
        "nextcloud",
        "Procedure toegangsbeheer v2.0.docx",
        "docx",
        "N1-procedure-toegangsbeheer-v2.0.md",
        "2024-09-05",
        "Hoofd IT",
    ),
    Doc("N2", "nextcloud", "Back-upprocedure.pdf", "pdf", "N2-back-upprocedure.txt", "2025-06-11", "Hoofd IT"),
    Doc(
        "N3",
        "nextcloud",
        "Incidentprocedure v1.0.docx",
        "docx",
        "N3-incidentprocedure-v1.0.md",
        "2024-11-30",
        "Securityofficer",
    ),
    Doc(
        "N4",
        "nextcloud",
        "Informatiebeveiligingsbeleid v3.0.docx",
        "docx",
        "N4-informatiebeveiligingsbeleid-v3.0.md",
        "2024-02-02",
        "Directie",
    ),
    Doc(
        "N5",
        "nextcloud",
        "Directiebeoordeling 2025.md",
        "md",
        "N5-directiebeoordeling-2025.md",
        "2025-11-18",
        "Directie",
    ),
    Doc("N6", "nextcloud", "Getekende verklaring.pdf", "scan", None, "2025-04-01", ""),
    Doc("N7", "nextcloud", "Leveranciersoverzicht.txt", "txt", "N7-leveranciersoverzicht.txt", "2025-08-15", "Inkoop"),
    Doc("N8", "nextcloud", "logo.png", "png", None, "2023-05-09", ""),
    Doc(
        "N9",
        "nextcloud",
        "Opleidingsmatrix chauffeurs.xlsx",
        "xlsx",
        "N9-opleidingsmatrix-chauffeurs.txt",
        "2025-09-03",
        "HR",
    ),
    Doc(
        "N10",
        "nextcloud",
        "Procedure klachtenafhandeling v1.2.docx",
        "docx",
        "N10-procedure-klachtenafhandeling-v1.2.md",
        "2024-06-20",
        "Kwaliteitscoördinator",
    ),
    Doc(
        "N11",
        "nextcloud",
        "Procedure inkoop en leveranciersbeoordeling v1.0.docx",
        "docx",
        "N11-procedure-inkoop-en-leveranciersbeoordeling-v1.0.md",
        "2023-11-08",
        "Inkoop",
    ),
    Doc(
        "D1",
        "drive",
        "Informatiebeveiligingsbeleid v3.1.docx",
        "docx",
        "D1-informatiebeveiligingsbeleid-v3.1.md",
        "2025-03-14",
        "Directie",
    ),
    Doc("D2", "drive", "Risicoregister.xlsx", "xlsx", "D2-risicoregister.txt", "2025-10-02", "Securityofficer"),
    Doc("D3", "drive", "Personeelshandboek.pdf", "pdf", "D3-personeelshandboek.txt", "2025-01-20", "HR"),
    Doc("D4", "drive", "Back-upprocedure.pdf", "copy", None, "2025-06-11", "Hoofd IT"),  # bytes of N2
    Doc(
        "D5",
        "drive",
        "Kwaliteitshandboek v2.0.docx",
        "docx",
        "D5-kwaliteitshandboek-v2.0.md",
        "2025-01-10",
        "Kwaliteitscoördinator",
    ),
    Doc(
        "D6",
        "drive",
        "Kwaliteitsdoelstellingen 2025.xlsx",
        "xlsx",
        "D6-kwaliteitsdoelstellingen-2025.txt",
        "2025-10-06",
        "Kwaliteitscoördinator",
    ),
    Doc(
        "D7",
        "drive",
        "Klanttevredenheidsonderzoek 2025.pdf",
        "pdf",
        "D7-klanttevredenheidsonderzoek-2025.txt",
        "2025-10-15",
        "Directie",
    ),
)


def _iso(day: str) -> str:
    return f"{day}T12:00:00Z"


# --- zip helpers ----------------------------------------------------------------------------------


def _zip(parts: list[tuple[str, bytes]]) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for name, data in parts:
            info = zipfile.ZipInfo(name, date_time=ZIP_DATE)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            z.writestr(info, data)
    return buf.getvalue()


def _rezip(data: bytes, replace: dict[str, bytes] | None = None) -> bytes:
    replace = replace or {}
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        return _zip([(i.filename, replace.get(i.filename, z.read(i.filename))) for i in z.infolist()])


def _core(title: str, author: str, day: str) -> bytes:
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
        'xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" '
        'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">'
        f"<dc:title>{escape(title)}</dc:title><dc:creator>{escape(author)}</dc:creator>"
        f"<cp:lastModifiedBy>{escape(author)}</cp:lastModifiedBy>"
        f'<dcterms:created xsi:type="dcterms:W3CDTF">{_iso(day)}</dcterms:created>'
        f'<dcterms:modified xsi:type="dcterms:W3CDTF">{_iso(day)}</dcterms:modified>'
        "</cp:coreProperties>"
    ).encode()


# --- DOCX -----------------------------------------------------------------------------------------

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"


def _para(text: str, style: str | None = None) -> str:
    ppr = f'<w:pPr><w:pStyle w:val="{style}"/></w:pPr>' if style else ""
    return f'<w:p>{ppr}<w:r><w:t xml:space="preserve">{escape(text)}</w:t></w:r></w:p>'


def build_docx(md: str, doc: Doc) -> bytes:
    body: list[str] = []
    title = ""
    for line in md.splitlines():
        if not line.strip():
            continue
        m = re.match(r"^(#+) (.*)$", line)
        if m:
            level = len(m[1])
            title = title or m[2]
            body.append(_para(m[2], f"Heading{level}"))
        else:
            body.append(_para(line.strip()))
    document = (
        f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<w:document xmlns:w="{W}"><w:body>'
        + "".join(body)
        + '<w:sectPr><w:pgSz w:w="11906" w:h="16838"/></w:sectPr></w:body></w:document>'
    )
    styles = (
        f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<w:styles xmlns:w="{W}">'
        '<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/></w:style>'
        + "".join(
            f'<w:style w:type="paragraph" w:styleId="Heading{n}"><w:name w:val="heading {n}"/>'
            f'<w:basedOn w:val="Normal"/><w:pPr><w:outlineLvl w:val="{n - 1}"/></w:pPr>'
            f'<w:rPr><w:b/><w:sz w:val="{36 - 4 * n}"/></w:rPr></w:style>'
            for n in (1, 2, 3)
        )
        + "</w:styles>"
    )
    content_types = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/word/document.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
        '<Override PartName="/word/styles.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>'
        '<Override PartName="/docProps/core.xml" '
        'ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>'
        "</Types>"
    )
    rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" '
        'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" '
        'Target="word/document.xml"/>'
        '<Relationship Id="rId2" '
        'Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" '
        'Target="docProps/core.xml"/></Relationships>'
    )
    doc_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" '
        'Target="styles.xml"/></Relationships>'
    )
    return _zip(
        [
            ("[Content_Types].xml", content_types.encode()),
            ("_rels/.rels", rels.encode()),
            ("word/document.xml", document.encode()),
            ("word/styles.xml", styles.encode()),
            ("word/_rels/document.xml.rels", doc_rels.encode()),
            ("docProps/core.xml", _core(title, doc.author, doc.modified)),
        ]
    )


# --- XLSX -----------------------------------------------------------------------------------------


def build_xlsx(text: str, doc: Doc) -> bytes:
    wb = openpyxl.Workbook()
    wb.remove(wb.active)
    title = ""
    ws = None
    for line in text.splitlines():
        m = re.match(r"^(.*) \(tabblad (.+)\)$", line)
        if m:
            title = title or m[1]
            ws = wb.create_sheet(m[2])
            continue
        if not line.strip() or ws is None:
            continue
        row = ws.max_row + 1 if ws.max_row > 1 or ws.cell(1, 1).value is not None else 1
        for col, value in enumerate(line.split("\t"), start=1):
            cell = ws.cell(row=row, column=col)
            cell.value = value
            if value.startswith("="):
                cell.data_type = "s"  # stored as text, never as a formula (planted for the injection test)
    stamp = datetime.fromisoformat(doc.modified + "T12:00:00")
    wb.properties.title = title
    wb.properties.creator = doc.author
    wb.properties.lastModifiedBy = doc.author
    wb.properties.created = stamp
    wb.properties.modified = stamp
    buf = io.BytesIO()
    wb.save(buf)
    # openpyxl stamps the save time into the core properties; write our fixed ones instead.
    return _rezip(buf.getvalue(), {"docProps/core.xml": _core(title, doc.author, doc.modified)})


# --- PDF ------------------------------------------------------------------------------------------


def _pdf_str(text: str) -> bytes:
    raw = text.encode("cp1252")
    return b"(" + raw.replace(b"\\", b"\\\\").replace(b"(", b"\\(").replace(b")", b"\\)") + b")"


def _wrap(line: str, width: int = 88) -> list[str]:
    out, cur = [], ""
    for word in line.split(" "):
        if cur and len(cur) + 1 + len(word) > width:
            out.append(cur)
            cur = word
        else:
            cur = f"{cur} {word}" if cur else word
    return [*out, cur] if cur else out


def _pdf(page_streams: list[bytes], doc: Doc, title: str, extra: list[bytes] | None = None) -> bytes:
    """Objects: 1 catalog, 2 pages, 3 font, 4 info, then per page a page and a content stream, then extras."""
    n = len(page_streams)
    first_page = 5
    extra = extra or []
    extra_first = first_page + 2 * n
    stamp = doc.modified.replace("-", "") + "120000Z"
    objs: list[bytes] = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids ["
        + b" ".join(f"{first_page + 2 * i} 0 R".encode() for i in range(n))
        + f"] /Count {n} >>".encode(),
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
        b"<< /Title "
        + _pdf_str(title)
        + b" /Author "
        + _pdf_str(doc.author)
        + f" /CreationDate (D:{stamp}) /ModDate (D:{stamp}) >>".encode(),
    ]
    xobjects = "".join(f" /Im{i} {extra_first + i} 0 R" for i in range(len(extra)))
    for i, stream in enumerate(page_streams):
        res = f"<< /Font << /F1 3 0 R >>{' /XObject <<' + xobjects + ' >>' if extra else ''} >>"
        objs.append(
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources {res} "
            f"/Contents {first_page + 2 * i + 1} 0 R >>".encode()
        )
        objs.append(f"<< /Length {len(stream)} >>\nstream\n".encode() + stream + b"\nendstream")
    objs += extra
    out = io.BytesIO()
    out.write(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets = []
    for i, body in enumerate(objs, start=1):
        offsets.append(out.tell())
        out.write(f"{i} 0 obj\n".encode() + body + b"\nendobj\n")
    xref = out.tell()
    out.write(f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode())
    for off in offsets:
        out.write(f"{off:010d} 00000 n \n".encode())
    out.write(f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R /Info 4 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode())
    return out.getvalue()


def build_pdf(text: str, doc: Doc) -> bytes:
    pages: list[list[str]] = [[]]
    title = ""
    for line in text.splitlines():
        m = re.match(r"^\[pagina (\d+)\]$", line.strip())
        if m:
            if int(m[1]) > 1:
                pages.append([])
            continue
        if line.strip():
            title = title or line.strip()
            pages[-1].append(line.strip())
    streams = []
    for lines in pages:
        ops = [b"BT /F1 11 Tf 56 780 Td 15 TL"]
        for para in lines:
            for piece in _wrap(para):
                ops.append(_pdf_str(piece) + b" Tj T*")
            ops.append(b"T*")
        ops.append(b"ET")
        streams.append(b"\n".join(ops))
    return _pdf(streams, doc, title)


def build_scan_pdf(doc: Doc) -> bytes:
    """One page with an image and no text layer: what a scanner produces."""
    w, h = 120, 40
    pixels = bytes(255 if (x // 6 + y // 4) % 3 else 40 for y in range(h) for x in range(w))
    data = zlib.compress(pixels, 9)
    image = (
        f"<< /Type /XObject /Subtype /Image /Width {w} /Height {h} /ColorSpace /DeviceGray "
        f"/BitsPerComponent 8 /Filter /FlateDecode /Length {len(data)} >>\nstream\n".encode()
        + data
        + b"\nendstream"
    )
    stream = b"q 480 0 0 160 56 600 cm /Im0 Do Q"
    return _pdf([stream], doc, "", extra=[image])


# --- PNG ------------------------------------------------------------------------------------------


def build_png() -> bytes:
    w, h = 16, 16
    raw = b"".join(
        b"\x00" + b"".join(bytes(c) for c in [((20, 80, 160) if (x + y) % 5 else (240, 240, 240)) for x in range(w)])
        for y in range(h)
    )

    def chunk(kind: bytes, body: bytes) -> bytes:
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body) & 0xFFFFFFFF)

    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(raw, 9))
        + chunk(b"IEND", b"")
    )


# --- build ----------------------------------------------------------------------------------------


def build(out: Path) -> dict[str, Path]:
    made: dict[str, Path] = {}
    by_id = {d.id: d for d in DOCS}
    for doc in DOCS:
        target = out / doc.folder / doc.name
        target.parent.mkdir(parents=True, exist_ok=True)
        text = (TEXT / doc.text).read_text(encoding="utf-8") if doc.text else ""
        if doc.form == "docx":
            data = build_docx(text, doc)
        elif doc.form == "xlsx":
            data = build_xlsx(text, doc)
        elif doc.form == "pdf":
            data = build_pdf(text, doc)
        elif doc.form == "scan":
            data = build_scan_pdf(doc)
        elif doc.form == "png":
            data = build_png()
        elif doc.form == "copy":
            data = build_pdf((TEXT / (by_id["N2"].text or "")).read_text(encoding="utf-8"), by_id["N2"])
        else:  # md, txt: the text form is the file
            data = text.encode("utf-8")
        target.write_bytes(data)
        made[doc.id] = target
    return made


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="compare a fresh build with the committed files")
    args = parser.parse_args()
    if not args.check:
        build(OUT)
        print(f"built {len(DOCS)} files under {OUT.relative_to(ROOT)}")
        return 0
    with tempfile.TemporaryDirectory() as tmp:
        fresh = build(Path(tmp))
        stale = [
            str(p.relative_to(tmp))
            for p in fresh.values()
            if not (OUT / p.relative_to(tmp)).exists() or (OUT / p.relative_to(tmp)).read_bytes() != p.read_bytes()
        ]
        expected = {p.relative_to(tmp).as_posix() for p in fresh.values()}
        extra = sorted(p.relative_to(OUT).as_posix() for p in OUT.rglob("*") if p.is_file()) if OUT.exists() else []
        stale += [p for p in extra if p not in expected]
    if stale:
        print("demo set is stale: run `uv run python scripts/build_demo_set.py`: " + ", ".join(sorted(stale)))
        return 1
    print(f"demo set: ok ({len(DOCS)} files)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
