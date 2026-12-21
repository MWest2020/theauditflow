import io

from fastapi.testclient import TestClient
from openpyxl import load_workbook

from theauditflow.api import schemas as s
from theauditflow.export.xlsx import build_xlsx

SHEETS = ["Scan", "Landscape", "Actions", "Interview", "Requirements", "Contradictions", "Documents"]


def test_export_has_seven_sheets_and_all_requirements_in_scope(signed_in: TestClient) -> None:
    o = signed_in.get("/v1/overview").json()
    r = signed_in.get(o["links"]["export_xlsx"])
    assert r.status_code == 200
    assert "sample-" in r.headers["content-disposition"]
    wb = load_workbook(io.BytesIO(r.content))
    assert wb.sheetnames == SHEETS
    assert wb["Requirements"].max_row == 28
    scan = [str(c.value) for c in wb["Scan"]["B"]]
    assert scan[1].startswith("SAMPLE DATA")
    assert any("synthetic data" in v for v in scan)
    assert any("not conclusions" in v for v in scan)
    assert any("not kept" in v for v in scan)


def test_unknown_audit_is_404(signed_in: TestClient) -> None:
    assert signed_in.get("/v1/audits/nope/export.xlsx").status_code == 404


def test_planted_formula_stays_text(signed_in: TestClient) -> None:
    o = s.Overview.model_validate(signed_in.get("/v1/overview").json())
    evil = '=HYPERLINK("http://example.invalid","x")'
    doc = o.documents[0].model_copy(update={"name": evil})
    o2 = o.model_copy(update={"documents": [doc, *o.documents[1:]]})
    wb = load_workbook(io.BytesIO(build_xlsx(o2)))
    cell = wb["Documents"]["C2"]
    assert cell.value == evil
    assert cell.data_type == "s"
    for ws in wb.worksheets:
        for row in ws.iter_rows():
            assert all(c.data_type != "f" for c in row)
