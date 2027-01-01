"""The status of every norm pack, read from the repository so that the site and the docs cannot drift.

    uv run python -m theauditflow.pack_status           # print the table as Markdown

Per pack: the requirements in the pack (`normpacks/<id>/pack.yaml`), the requirements measured in its
current evaluation and the result (read from the report in `docs/reference/`, and checked against the
set's `expected.yaml` while the set still names the pack), whether the wording was checked against a
licensed copy (the pack's `reviewer` block), and the known gaps. Only the name, which report is current
and the gaps are written by hand, in `eval/pack-status.yaml`. `scripts/build_site.py` renders the table
on the site's page about the standard packs and in `docs/reference/norm-packs.md`, and fails its check
when either is out of date.
"""

from __future__ import annotations

import html
import math
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from theauditflow.packs.loader import discover_pack_ids, load_pack

ROOT = Path(__file__).resolve().parents[2]
STATUS = ROOT / "eval" / "pack-status.yaml"
REPORTS = ROOT / "docs" / "reference"
# A pack passes a framework evaluation with at least this share of its measured requirements within the
# accepted states (docs/reference/framework-evals.md, "Thresholds, per pack"). The demo set's spec has no
# threshold for ISO 9001; the same default is applied to it.
DEFAULT_SHARE = 0.8


class PackStatusError(Exception):
    """The status file, a pack, a report or a set disagree."""


@dataclass(frozen=True)
class Row:
    pack: str
    name: str
    previous: bool
    in_pack: int
    measured: int
    within: int
    need: int
    passed: bool
    report: str  # file name under docs/reference/
    reviewed: bool
    failed: tuple[str, ...]  # the thresholds the report marks as not met
    licence: str  # A, B, C or pending (the pack's licence_check, issue #56); "" when the pack has none
    licence_verified: bool
    gaps: dict[str, tuple[str, ...]]

    @property
    def on_hold(self) -> bool:
        """A pack whose licence check is pending is not called tested anywhere on the site."""
        return self.licence == "pending"


def _failed(text: str, pack: str, row: str | None) -> tuple[str, ...]:
    """The thresholds of one pack that its report marks as failed."""
    if row is None:
        pattern = rf"^\| `{re.escape(pack)}` \| ([^|]+?) \|[^|]*\| fail \|"
    else:
        pattern = rf"^\| ({re.escape(row)}[^|]*?) \|[^|]*\| fail \|"
    return tuple(m.strip() for m in re.findall(pattern, text, re.MULTILINE))


def _within(report: str, text: str, pack: str, row: str | None) -> tuple[int, int, int, bool]:
    """(within, measured, need, passed) for one pack, from its report."""
    if row is None:  # a framework report: a summary row and a threshold row per pack
        summary = re.search(rf"^\| `{re.escape(pack)}` \| \*\*(passed|not passed)\*\*", text, re.MULTILINE)
        line = re.search(
            rf"^\| `{re.escape(pack)}` \| Proposals within the accepted states \| (\d+) of (\d+) \(need (\d+)\) \|",
            text,
            re.MULTILINE,
        )
        if not summary or not line:
            raise PackStatusError(f"{report}: no result for {pack}")
        within, measured, need = int(line[1]), int(line[2]), int(line[3])
        return within, measured, need, summary[1] == "passed"
    # the demo report: one threshold row per standard, and one overall result
    line = re.search(rf"^\| {re.escape(row)}[^|]*\| (\d+) of (\d+) \| (pass|fail|reported) \|", text, re.MULTILINE)
    if not line:
        raise PackStatusError(f"{report}: no row {row!r} for {pack}")
    within, measured = int(line[1]), int(line[2])
    need = math.ceil(DEFAULT_SHARE * measured)
    if line[3] == "reported":  # no threshold in the spec: the framework default applies
        return within, measured, need, within >= need
    all_met = "Result: **all thresholds met**" in text
    return within, measured, need, line[3] == "pass" and all_met


def _measured_in_set(root: Path, set_dir: str, pack: str) -> int:
    expected = yaml.safe_load((root / set_dir / "expected.yaml").read_text(encoding="utf-8"))
    reqs = (expected.get("requirements") or {}).get(pack)
    if not reqs:
        raise PackStatusError(f"{set_dir}/expected.yaml does not name {pack}")
    return len(reqs)


def rows(root: Path = ROOT) -> list[Row]:
    status: dict[str, Any] = yaml.safe_load((root / "eval" / "pack-status.yaml").read_text(encoding="utf-8"))
    entries: dict[str, Any] = status["packs"]
    on_disk = set(discover_pack_ids(root / "normpacks"))
    if missing := sorted(on_disk - set(entries)):
        raise PackStatusError(f"eval/pack-status.yaml has no entry for {', '.join(missing)}")
    if unknown := sorted(set(entries) - on_disk):
        raise PackStatusError(f"eval/pack-status.yaml names packs that are not on disk: {', '.join(unknown)}")
    out: list[Row] = []
    for pack_id, e in entries.items():
        if e.get("show", True) is False:
            continue
        pack = load_pack(root / "normpacks", pack_id)
        report = str(e["report"])
        text = (root / "docs" / "reference" / report).read_text(encoding="utf-8")
        within, measured, need, passed = _within(report, text, pack_id, e.get("row"))
        if e.get("set") and (n := _measured_in_set(root, e["set"], pack_id)) != measured:
            raise PackStatusError(f"{pack_id}: {report} measured {measured}, {e['set']}/expected.yaml lists {n}")
        gaps = {lang: tuple(str(g) for g in e["gaps"][lang]) for lang in ("en", "nl")}
        out.append(
            Row(
                pack=pack_id,
                name=str(e["name"]),
                previous=bool(e.get("previous", False)),
                in_pack=len(pack.requirements),
                measured=measured,
                within=within,
                need=need,
                passed=passed,
                report=report,
                reviewed=pack.reviewer.checked_against_licensed_copy,
                failed=_failed(text, pack_id, e.get("row")),
                licence=pack.licence_check.group if pack.licence_check else "",
                licence_verified=bool(pack.licence_check and pack.licence_check.verified),
                gaps=gaps,
            )
        )
    return out


WORDS = {
    "en": {
        "caption": "Status per standard pack",
        "cols": (
            "Standard and edition",
            "In the pack",
            "Measured",
            "Result",
            "Licence",
            "Checked against a licensed copy",
            "Known gaps",
        ),
        "passed": "Passed",
        "below": "Below threshold",
        "of": "of",
        "need": "need",
        "other": "another threshold missed",
        "yes": "Yes",
        "no": "No",
        "previous": "previous edition",
        "hold": "Licence check pending",
        "groups": {
            "A": "A: full text allowed",
            "B": "B: own words only",
            "C": "C: permission first",
            "pending": "not known yet",
            "": "not checked",
        },
        "verified": "verified",
        "unverified": "not verified yet",
        "report": "the evaluation report",
    },
    "nl": {
        "caption": "Stand per normpakket",
        "cols": (
            "Norm en editie",
            "In het pakket",
            "Gemeten",
            "Uitkomst",
            "Licentie",
            "Naast een licentie-exemplaar gelegd",
            "Bekende gaten",
        ),
        "passed": "Geslaagd",
        "below": "Onder de drempel",
        "of": "van",
        "need": "nodig",
        "other": "andere drempel gemist",
        "yes": "Ja",
        "no": "Nee",
        "previous": "vorige editie",
        "hold": "Licentiecheck loopt",
        "groups": {
            "A": "A: volledige tekst mag",
            "B": "B: alleen eigen woorden",
            "C": "C: eerst toestemming",
            "pending": "nog niet bekend",
            "": "niet nagegaan",
        },
        "verified": "nagegaan",
        "unverified": "nog niet nagegaan",
        "report": "het evaluatierapport",
    },
}


def html_table(lang: str, docs_url: str = "{{DOCS_URL}}") -> str:
    """The status table for the site, in one language. Every cell is short, so the claim sentences on
    the page are the gaps; the counts and results are what the repository says."""
    w: dict[str, Any] = WORDS[lang]
    e = html.escape
    head = "".join(f'<th scope="col">{e(c)}</th>' for c in w["cols"])
    body: list[str] = []
    for r in rows():
        cols = w["cols"]
        name = f"<b>{e(r.name)}</b>" + (f'<span class="ps-prev">{e(w["previous"])}</span>' if r.previous else "")
        result = w["passed"] if r.passed else w["below"]
        count = f"{r.within} {w['of']} {r.measured}"
        if r.within < r.need:
            count += f", {w['need']} {r.need}"
        elif not r.passed:
            count += f"; {w['other']}"
        href = f"{docs_url}/reference/{r.report}"
        res = f'<a href="{href}" title="{e(w["report"])}">{e(result)}</a><br><span class="ps-n">{e(count)}</span>'
        measured = str(r.measured)
        if r.on_hold:  # not called tested or available until the licence is known (issue #56)
            res, measured = f'<span class="ps-hold">{e(w["hold"])}</span>', "\u2013"
        lic = w["groups"][r.licence]
        lic_state = w["verified"] if r.licence_verified else w["unverified"]
        gaps = "".join(f"<li>{e(g)}</li>" for g in r.gaps[lang])
        body.append(
            f'<tr class="{"ps-hold-row" if r.on_hold else "ps-pass" if r.passed else "ps-below"}">'
            f'<th scope="row" data-label="{e(cols[0])}">{name}</th>'
            f'<td class="ps-num" data-label="{e(cols[1])}">{r.in_pack}</td>'
            f'<td class="ps-num" data-label="{e(cols[2])}">{measured}</td>'
            f'<td class="ps-res" data-label="{e(cols[3])}">{res}</td>'
            f'<td class="ps-lic" data-label="{e(cols[4])}">{e(lic)}<br><span class="ps-n">{e(lic_state)}</span></td>'
            f'<td data-label="{e(cols[5])}">{e(w["yes"] if r.reviewed else w["no"])}</td>'
            f'<td data-label="{e(cols[6])}"><ul class="ps-gaps">{gaps}</ul></td>'
            "</tr>"
        )
    return (
        '<div class="ps-wrap">\n<table class="cmp ps">\n'
        f'<caption class="vh">{e(w["caption"])}</caption>\n'
        f"<thead><tr>{head}</tr></thead>\n<tbody>\n" + "\n".join(body) + "\n</tbody>\n</table>\n</div>"
    )


def markdown_table() -> str:
    """The same table for docs/reference/norm-packs.md, with the pack id and a link to the report."""
    lines = [
        "| Pack | Standard | In the pack | Measured | Within accepted | Result | Licence | Licensed copy "
        "| Known gaps |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for r in rows():
        name = r.name + (" (previous edition)" if r.previous else "")
        if r.passed:
            result = "**passed**"
        else:
            missed = [f"at least {r.need} within accepted"] if r.within < r.need else []
            missed += [f.lower() for f in r.failed if not f.startswith("Proposals within")]
            result = "**below threshold**" + (f"; not met: {'; '.join(missed)}" if missed else "")
        if r.on_hold:
            result += "; licence check pending, so the site does not call it tested"
        licence = {"": "not checked", "pending": "pending"}.get(r.licence, r.licence)
        licence += ", verified" if r.licence_verified else ", not verified"
        gaps = "; ".join(g.rstrip(".") for g in r.gaps["en"])
        lines.append(
            f"| `{r.pack}` | {name} | {r.in_pack} | {r.measured} | {r.within} | "
            f"[{result}]({r.report}) | {licence} | {'yes' if r.reviewed else 'no'} | {gaps} |"
        )
    return "\n".join(lines)


START = "<!-- pack-status:start (generated by scripts/build_site.py from eval/pack-status.yaml; do not edit) -->"
END = "<!-- pack-status:end -->"


def with_table(doc: str) -> str:
    """`doc` with the generated table between its markers."""
    before, sep, rest = doc.partition(START)
    _, sep2, after = rest.partition(END)
    if not sep or not sep2:
        raise PackStatusError("norm-packs.md has no pack-status markers")
    return f"{before}{START}\n{markdown_table()}\n{END}{after}"


if __name__ == "__main__":
    print(markdown_table())
    sys.exit(0)
