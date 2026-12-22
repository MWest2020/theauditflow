"""xlsx export with seven sheets (audit-export spec). Every value is written as text or a number,
never as a formula, so a document that starts a cell with '=' cannot run anything."""

from __future__ import annotations

import io
import struct
from collections.abc import Iterable, Sequence
from functools import partial

from openpyxl import Workbook
from openpyxl.drawing.image import Image
from openpyxl.styles import Alignment, Font, PatternFill

from theauditflow.api import schemas as s

Cell = str | int | bool | None

RETENTION_NOTE = "Source files are not kept after processing; quotes, metadata and hashes are kept for the workspace."
DEFAULT_ACCENT, DEFAULT_INK = "175E59", "FFFFFF"  # the product's accent when the organisation set none
LOGO_HEIGHT = 48  # pixels on the Scan sheet


class _Logo(Image):  # type: ignore[misc]
    """A PNG or JPEG logo without Pillow: openpyxl only needs the bytes, the format and a size."""

    def __init__(self, data: bytes, fmt: str, width: int, height: int) -> None:
        self.ref = data
        self.format = fmt
        self.height = LOGO_HEIGHT
        self.width = max(1, round(width * LOGO_HEIGHT / height))

    def _data(self) -> bytes:
        return self.ref


def _size(media: str, data: bytes) -> tuple[int, int] | None:
    """Pixel size of a PNG (IHDR) or a baseline/progressive JPEG (SOF marker); None when unreadable."""
    if media == "image/png" and data[:8] == b"\x89PNG\r\n\x1a\n" and len(data) >= 24:
        w, h = struct.unpack(">II", data[16:24])
        return (w, h) if w and h else None
    if media == "image/jpeg" and data[:2] == b"\xff\xd8":
        i = 2
        while i + 9 < len(data):
            if data[i] != 0xFF:
                return None
            marker, length = data[i + 1], struct.unpack(">H", data[i + 2 : i + 4])[0]
            if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
                h, w = struct.unpack(">HH", data[i + 5 : i + 9])
                return (w, h) if w and h else None
            i += 2 + length
    return None


def _logo(logo: tuple[str, bytes] | None) -> _Logo | None:
    """SVG logos cannot be placed in a workbook without a rasteriser; the name stands in for them."""
    if logo is None:
        return None
    media, data = logo
    size = _size(media, data)
    return _Logo(data, "png" if media == "image/png" else "jpeg", *size) if size else None


def _sheet(
    wb: Workbook,
    title: str,
    header: Sequence[str],
    rows: Iterable[Sequence[Cell]],
    first: bool = False,
    brand: tuple[str, str, str] = ("", DEFAULT_ACCENT, DEFAULT_INK),
) -> None:
    org, fill, ink = brand
    ws = wb.active if first else wb.create_sheet()
    ws.title = title
    ws.append(list(header))
    for c in ws[1]:
        c.font = Font(bold=True, color=ink)
        c.fill = PatternFill("solid", fgColor=fill)
    # Printed sheets carry the organisation's name and page numbers.
    ws.oddHeader.left.text = org.replace("&", "&&")
    ws.oddHeader.right.text = title
    ws.oddFooter.right.text = "&P / &N"
    for row in rows:
        r = ws.max_row + 1
        for col, value in enumerate(row, start=1):
            cell = ws.cell(row=r, column=col)
            if isinstance(value, bool):
                cell.value = "yes" if value else "no"
                cell.data_type = "s"
            elif isinstance(value, int):
                cell.value = value
            else:
                # Assign, then force the type: openpyxl would otherwise read "=..." as a formula.
                cell.value = "" if value is None else str(value)
                cell.data_type = "s"
            cell.alignment = Alignment(wrap_text=True, vertical="top")
    ws.freeze_panes = "A2"
    for col in ws.columns:
        width = max(len(str(c.value or "")) for c in col)
        ws.column_dimensions[col[0].column_letter].width = min(max(10, width + 2), 60)


def _q(quotes: list[s.Quote]) -> tuple[str, str, str]:
    if not quotes:
        return "", "", ""
    return (
        "\n".join(q.text for q in quotes),
        "\n".join(q.document_name for q in quotes),
        "\n".join(q.anchor for q in quotes),
    )


def build_xlsx(o: s.Overview, logo: tuple[str, bytes] | None = None) -> bytes:
    """`logo` is the organisation's (media type, bytes); its colour and name come from `o.style`."""
    wb = Workbook()
    is_sample = o.data_origin == "sample"
    style = o.style
    org = (style.display_name if style else "") or o.workspace_name
    brand = (
        (org, style.accent[1:].upper(), (style.accent_ink or "#FFFFFF")[1:].upper())
        if style and style.accent
        else (org, DEFAULT_ACCENT, DEFAULT_INK)
    )
    sheet = partial(_sheet, wb, brand=brand)
    scan_rows: list[tuple[Cell, Cell]] = [
        ("Data", "SAMPLE DATA: fixed example answers on synthetic documents" if is_sample else "Synthetic data only"),
        ("Scan state", o.scan.state),
        ("Statement 1", "Results come from a document review of synthetic data."),
        ("Statement 2", "AI proposals are proposals, not conclusions; the auditor decides."),
        ("Statement 3", RETENTION_NOTE),
        ("Organisation", org),
        ("Workspace", o.workspace_name),
        ("Product", o.display_name),
        *((f"Standard {st.short_name}", f"{st.standard}; pack {st.pack_id} {st.version}") for st in o.standards),
        *((f"Scope {st.short_name}", st.scope_note) for st in o.standards),
        ("Readiness", f"{o.dashboard.readiness.score}%: {o.dashboard.readiness.explanation}"),
        ("Started", o.scan.started_at),
        ("Finished", o.scan.finished_at),
        ("Provider", o.scan.provider),
        ("Model ids", ", ".join(f"{k}: {v}" for k, v in o.scan.model_ids.items()) or "none"),
        ("LLM calls", o.scan.llm_calls),
        ("Input tokens", o.scan.input_tokens),
        ("Output tokens", o.scan.output_tokens),
        ("Failed calls", o.scan.failed_calls),
    ]
    for src in o.sources:
        reasons = ", ".join(f"{r.reason}: {r.count}" for r in src.skipped_by_reason) or "none"
        scan_rows.append(
            (f"Source {src.label}", f"seen {src.seen}, read {src.read}, skipped {src.skipped} ({reasons})")
        )
    _sheet(wb, "Scan", ("Item", "Value"), scan_rows, first=True, brand=brand)
    placed = _logo(logo)
    if placed is not None:
        wb["Scan"].add_image(placed, "D1")

    rows: list[Sequence[Cell]] = []
    for t in o.landscape.topics:
        for st in t.statements:
            for q in st.quotes:
                rows.append((t.label, st.text, q.text, q.document_name, q.anchor))
    rows += [(t.label, "No statement found in any document", "", "", "") for t in o.landscape.silent_topics]
    sheet("Landscape", ("Topic", "Statement", "Quote", "Document", "Anchor"), rows)

    sheet(
        "Actions",
        ("Priority", "Reason", "Type", "Text", "Role", "Due date", "Status", "Source", "Reviewed"),
        (
            (
                a.priority,
                a.priority_reason,
                a.type,
                a.text,
                a.role,
                "",
                a.status,
                f"{a.source_type} {a.source_key}",
                not a.proposed_by_ai,
            )
            for a in o.preparation.actions
        ),
    )

    sheet(
        "Interview",
        ("Role", "Question", "Standard", "Clause", "Source"),
        (
            (g.label, q.text, q.standard_short, q.clause, q.action_id)
            for g in o.preparation.questions_by_role
            for q in g.questions
        ),
    )

    sheet(
        "Requirements",
        (
            "Standard",
            "Clause",
            "Label",
            "Question",
            "AI proposal",
            "Auditor decision",
            "Effective state",
            "Priority",
            "Rationale",
            "Quote",
            "Document",
            "Anchor",
            "Note",
            "Decided at",
        ),
        (
            (
                r.standard_short,
                r.clause,
                r.label,
                r.question,
                r.proposed_state,
                "",
                r.effective_state,
                r.priority,
                r.rationale,
                *_q(r.quotes),
                "",
                "",
            )
            for r in o.triage.requirements
        ),
    )

    sheet(
        "Contradictions",
        (
            "Id",
            "Topic",
            "Explanation",
            "Quote A",
            "Document A",
            "Anchor A",
            "Quote B",
            "Document B",
            "Anchor B",
            "Status",
            "Affects",
            "Note",
        ),
        (
            (
                c.id,
                c.topic_label,
                c.explanation,
                c.a.text,
                c.a.document_name,
                c.a.anchor,
                c.b.text,
                c.b.document_name,
                c.b.anchor,
                c.status,
                ", ".join(c.requirement_keys),
                "",
            )
            for c in o.contradictions
        ),
    )

    sources = {x.id: x.label for x in o.sources}
    sheet(
        "Documents",
        ("Source", "Path", "Name", "Modified", "Author", "Size", "Status", "Skip reason", "Duplicate group", "Primary"),
        (
            (
                sources[d.source_id],
                d.path,
                d.name,
                d.modified,
                d.author,
                "",
                d.status,
                d.skip_reason,
                d.duplicate_group,
                d.primary,
            )
            for d in o.documents
        ),
    )

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()
