"""Routes for masking before the model (ADR 0014): the owner's setting, the dictionary and never-mask
list, a test field, a scan's masking report and "what the model saw" per finding. Permissions are in
`api/permissions.py`; audit-log events name the entry id, never the term."""

from __future__ import annotations

import os
import uuid
from collections.abc import Callable
from typing import Any

from fastapi import FastAPI, Response

from theauditflow.api import schemas as s
from theauditflow.api.errors import ApiError
from theauditflow.api.permissions import CurrentMember, Membership, W
from theauditflow.config import Settings
from theauditflow.db import Database
from theauditflow.identity import Perm
from theauditflow.masking import patterns
from theauditflow.masking import store as ms
from theauditflow.masking.apply import available, detector_from_settings, key_for, scaffold_hit
from theauditflow.masking.detector import DownDetector, Found, MaskingUnavailable
from theauditflow.masking.dictionary import DictEntry, DictionaryError
from theauditflow.masking.mask import Masker
from theauditflow.store import latest_scan

# As in app.py; 422 has an explicit description because its reason phrase differs between Python versions.
PROBLEM: dict[str, Any] = {
    "model": s.Problem,
    "content": {"application/problem+json": {"schema": {"$ref": "#/components/schemas/Problem"}}},
}
ERRORS: dict[int | str, dict[str, Any]] = {401: PROBLEM, 403: PROBLEM, 404: PROBLEM}
INVALID: dict[str, Any] = {**PROBLEM, "description": "The request is not valid"}


def _entry(e: ms.Entry) -> s.MaskingEntry:
    return s.MaskingEntry(
        id=e.id,
        list=e.list,
        term=e.term,
        kind=e.kind,
        pattern=e.pattern,
        case_sensitive=e.case_sensitive,
        whole_word=e.whole_word,
        created_by=e.created_by,
        created_at=e.created_at,
    )


def report_of(sid: uuid.UUID, r: dict[str, Any]) -> s.MaskingReport:
    return s.MaskingReport(
        scan_id=str(sid),
        enabled=bool(r.get("enabled")),
        preview=bool(r.get("preview")),
        stopped=r.get("stopped"),
        by_type=r.get("by_type", {}),
        by_layer=r.get("by_layer", {}),
        by_entry=r.get("by_entry", {}),
        by_document=r.get("by_document", {}),
        placeholders=int(r.get("placeholders", 0)),
        never_mask_used=int(r.get("never_mask_used", 0)),
        unknown_references=int(r.get("unknown_references", 0)),
        unbracketed_restored=int(r.get("unbracketed_restored", 0)),
        refused_requests=int(r.get("refused_requests", 0)),
        items_refused=int(r.get("items_refused", 0)),
        quotes_cut_by_placeholder=int(r.get("quotes_cut_by_placeholder", 0)),
        dictionary_version=r.get("dictionary_version"),
        versions={k: str(v) for k, v in (r.get("versions") or {}).items()},
    )


def add_masking_routes(
    app: FastAPI,
    settings: Settings,
    database: Callable[[], Database],
    log: Callable[[Membership, str, str, str], None],
) -> None:
    detector = detector_from_settings(settings)

    def info(m: Membership) -> s.MaskingInfo:
        db = database()
        may_edit = m.can(Perm.PLAN)
        with db.tx(m.workspace_id) as tx:
            found = ms.entries(tx) if may_edit else []
            version = ms.version(tx)
        return s.MaskingInfo(
            enabled=ms.is_enabled(db, m.workspace_id),
            available=available(settings),
            recogniser="" if isinstance(detector, DownDetector) else detector.version,
            patterns=patterns.VERSION,
            version=version,
            may_switch=m.can(Perm.MANAGE),
            may_edit=may_edit,
            dictionary=[_entry(e) for e in found if e.list == "dictionary"],
            never_mask=[_entry(e) for e in found if e.list == "never_mask"],
        )

    @app.get(f"{W}/masking", tags=["masking"], response_model=s.MaskingInfo, responses=ERRORS)
    def get_masking(m: CurrentMember) -> s.MaskingInfo:
        return info(m)

    @app.put(f"{W}/masking", tags=["masking"], response_model=s.MaskingInfo, responses={**ERRORS, 409: PROBLEM})
    def put_masking(body: s.MaskingSettingRequest, m: CurrentMember) -> s.MaskingInfo:
        # Owner only. Switching on is refused when this instance cannot mask: a scan would only stop.
        if body.enabled and not available(settings):
            raise ApiError(
                409,
                "masking_unavailable",
                "This instance has no masking key or no recogniser configured, so masking cannot run.",
            )
        ms.set_enabled(database(), m.workspace_id, body.enabled)
        log(m, "masking.setting", "masking", "on" if body.enabled else "off")
        return info(m)

    @app.post(
        f"{W}/masking/entries",
        tags=["masking"],
        status_code=201,
        response_model=s.MaskingEntry,
        responses={**ERRORS, 422: INVALID},
    )
    def post_entry(body: s.MaskingEntryRequest, m: CurrentMember) -> s.MaskingEntry:
        kind = body.kind.strip().upper()
        term = body.term.strip()
        try:
            if body.list == "dictionary" and scaffold_hit(
                DictEntry(0, term, kind or "ORG", body.pattern, body.case_sensitive, body.whole_word)
            ):
                raise ApiError(
                    422,
                    "term_in_instructions",
                    "This term occurs in the product's own instructions to the model, so every request would be "
                    "refused. Choose a more specific term.",
                )
            with database().tx(m.workspace_id) as tx:
                e = ms.add_entry(
                    tx, body.list, term, kind, body.pattern, body.case_sensitive, body.whole_word, m.who.actor
                )
        except DictionaryError as exc:
            raise ApiError(422, "invalid_entry", str(exc)) from None
        log(m, "masking.entry_add", f"masking_{e.list}", str(e.id))
        return _entry(e)

    @app.delete(f"{W}/masking/entries/{{entry_id}}", tags=["masking"], status_code=204, responses=ERRORS)
    def delete_entry(entry_id: int, m: CurrentMember) -> Response:
        with database().tx(m.workspace_id) as tx:
            gone = ms.remove_entry(tx, entry_id, m.who.actor)
        if not gone:
            raise ApiError(404, "entry_not_found", "No such entry.")
        log(m, "masking.entry_remove", "masking_entry", str(entry_id))
        return Response(status_code=204)

    @app.post(f"{W}/masking/test", tags=["masking"], response_model=s.MaskingTestResult, responses=ERRORS)
    def test_masking(body: s.MaskingTestRequest, m: CurrentMember) -> s.MaskingTestResult:
        # Nothing is stored and no model is called; the recogniser is asked when it is configured.
        notes = []
        try:
            key = key_for(settings, m.workspace_id)
        except MaskingUnavailable:
            key = os.urandom(32)
            notes.append("This instance has no masking key: the codes shown are examples.")
        with database().tx(m.workspace_id) as tx:
            found = ms.entries(tx)
        masker = Masker(key, ms.dictionary_of(found), ms.never_of(found))
        spans = []
        used = False
        if not isinstance(detector, DownDetector):
            try:
                spans = detector.detect(body.text)
                used = True
            except MaskingUnavailable:
                notes.append("The recogniser could not be reached: names it would find are not masked here.")
        else:
            notes.append("No recogniser is configured: person names are masked only through the dictionary.")
        out = masker.mask(body.text, spans)
        return s.MaskingTestResult(
            masked=out.masked, counts=dict(masker.by_type), recogniser_used=used, note=" ".join(notes) or None
        )

    def _scan_masking(ws: uuid.UUID, sid: uuid.UUID) -> dict[str, Any] | None:
        with database().tx(ws) as tx:
            row = tx.one("select masking from scan where workspace_id = %(ws)s and id = %(s)s", {"s": sid})
        if row is None:
            raise ApiError(404, "scan_not_found", "No such scan.")
        return row["masking"]  # type: ignore[no-any-return]

    @app.get(f"{W}/scans/{{scan_id}}/masking", tags=["masking"], response_model=s.MaskingReport, responses=ERRORS)
    def get_scan_masking(scan_id: str, m: CurrentMember) -> s.MaskingReport:
        try:
            sid = uuid.UUID(scan_id)
        except ValueError:
            raise ApiError(404, "scan_not_found", "No such scan.") from None
        return report_of(sid, _scan_masking(m.workspace_id, sid) or {})

    @app.get(f"{W}/requirements/{{key}}/model-view", tags=["masking"], response_model=s.ModelView, responses=ERRORS)
    def get_model_view(key: str, m: CurrentMember) -> s.ModelView:
        db = database()
        scan = latest_scan(db, m.workspace_id)
        if scan is None:
            return s.ModelView(
                requirement_key=key, scan_id=None, masked=False, available=False, note="No scan yet.", passages=[]
            )
        sid = scan["id"]
        report = scan.get("masking") or {}
        with db.tx(m.workspace_id) as tx:
            prop = tx.one(
                "select quotes from proposal where workspace_id = %(ws)s and scan_id = %(s)s "
                "and requirement_key = %(k)s",
                {"s": sid, "k": key},
            )
            if prop is None:
                raise ApiError(404, "requirement_not_found", "This requirement was not part of the last scan.")
            cited = list(dict.fromkeys((q["document_id"], q["version_id"], q["ordinal"]) for q in prop["quotes"]))
            rows = []
            for did, vid, ordinal in cited:
                r = tx.one(
                    "select p.label, p.text, d.name from passage p join document d on d.workspace_id = p.workspace_id "
                    "and d.id = %(d)s where p.workspace_id = %(ws)s and p.version_id = %(v)s and p.ordinal = %(o)s",
                    {"d": did, "v": vid, "o": ordinal},
                )
                if r is not None:
                    rows.append((did, r))
            entries = ms.entries(tx, report.get("entries") or []) if report.get("enabled") else []
            version = (report.get("versions") or {}).get("recogniser", "")
            spans: dict[str, list[Found] | None] = {}
            for _did, r in rows:
                for text in (r["text"], r["name"], r["label"]):
                    if not text:
                        spans[text] = []  # nothing to mask, never sent to the recogniser
                    else:
                        spans[text] = ms.cached_spans(tx, text, version) if version else None
        if len(rows) < len(cited):
            note: str | None = "Some cited passages are no longer stored, so they cannot be shown."
        else:
            note = None if cited else "This finding cites no passage."
        if not report.get("enabled") or report.get("stopped"):
            return s.ModelView(
                requirement_key=key,
                scan_id=str(sid),
                masked=False,
                available=bool(rows),
                note=note or "This scan did not mask: the model received the text as written.",
                passages=[
                    s.ModelViewPassage(
                        document_id=did,
                        document_name=r["name"],
                        document_name_sent=r["name"],
                        label=r["label"],
                        label_sent=r["label"],
                        original=r["text"],
                        masked=r["text"],
                    )
                    for did, r in rows
                ],
            )
        if any(v is None for v in spans.values()):
            return s.ModelView(
                requirement_key=key,
                scan_id=str(sid),
                masked=True,
                available=False,
                note="The recogniser's results for this scan are no longer kept, so the masked text cannot be shown.",
                passages=[],
            )
        try:
            k = key_for(settings, m.workspace_id)
        except MaskingUnavailable:
            raise ApiError(409, "masking_unavailable", "This instance has no masking key.") from None
        masker = Masker(k, ms.dictionary_of(entries), ms.never_of(entries))
        return s.ModelView(
            requirement_key=key,
            scan_id=str(sid),
            masked=True,
            available=True,
            note=note,
            passages=[
                s.ModelViewPassage(
                    document_id=did,
                    document_name=r["name"],
                    document_name_sent=masker.mask(r["name"], spans[r["name"]] or []).masked,
                    label=r["label"],
                    label_sent=masker.mask(r["label"], spans[r["label"]] or []).masked if r["label"] else "",
                    original=r["text"],
                    masked=masker.mask(r["text"], spans[r["text"]] or []).masked,
                )
                for did, r in rows
            ],
        )
