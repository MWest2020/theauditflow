"""XLSX (and Google Sheets exported to XLSX): row blocks per sheet, cells of a row joined by tabs.

Cached values are read for formulas; a cell whose text starts with "=" stays text (it is never
evaluated, and the export escapes it).
"""

from __future__ import annotations

import io
from datetime import date, datetime

import openpyxl

from theauditflow.extract import Extraction, Passage, split_blocks
from theauditflow.extract.ooxml import core_properties, open_zip


def _cell(value: object) -> str:
    if value is None:
        return ""
    if isinstance(value, datetime):
        return value.date().isoformat() if value.time() == datetime.min.time() else value.isoformat(sep=" ")
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value).replace("\n", " ")


def extract_xlsx(data: bytes) -> Extraction:
    z = open_zip(data)  # limits first, before openpyxl reads anything
    props = core_properties(z)
    wb = openpyxl.load_workbook(io.BytesIO(data), read_only=True, data_only=True)
    passages: list[Passage] = []
    try:
        for ws in wb.worksheets:
            rows: list[tuple[int, str]] = []
            for number, row in enumerate(ws.iter_rows(values_only=True), start=1):
                cells = [_cell(v) for v in row]
                while cells and not cells[-1]:
                    cells.pop()
                if any(cells):
                    rows.append((number, "\t".join(cells)))
            for run in split_blocks([t for _, t in rows]):
                a, b = rows[run[0]][0], rows[run[-1]][0]
                label = f"Sheet {ws.title}, row {a}" if a == b else f"Sheet {ws.title}, rows {a}-{b}"
                passages.append(
                    Passage(
                        len(passages), {"sheet": ws.title, "rows": [a, b]}, label, "\n".join(rows[i][1] for i in run)
                    )
                )
    finally:
        wb.close()
    return Extraction("read", tuple(passages), properties=props)
