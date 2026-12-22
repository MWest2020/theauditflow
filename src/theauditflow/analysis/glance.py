"""The at-a-glance verdict per standard: in control, not yet, or unknown (docs/reference/glance-rule.md).

This is audit readiness as far as the documents show it, not certification and not compliance. The
rule is code, not a score: a standard is `in_control` only when every check below holds; `unknown`
when there is no assessment to judge (no scan result, or too much of the scope could not be
assessed); otherwise `not_yet`, with the checks that fail. The organisation's verdict is the worst of
its standards. Changing the rule means changing `RULE_VERSION`, this module, the doc and the tests.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Literal

from theauditflow.analysis.states import State
from theauditflow.api import schemas as s

RULE_VERSION = "1"
READY = frozenset({State.CONFORM, State.NOT_APPLICABLE})
# More than this share of the scope not assessed (unreadable or skipped evidence): too little to judge.
UNKNOWN_SHARE = 0.20

Verdict = Literal["in_control", "not_yet", "unknown"]
LABEL: dict[str, str] = {"in_control": "In control", "not_yet": "Not yet", "unknown": "Unknown"}
WORST: dict[str, int] = {"not_yet": 0, "unknown": 1, "in_control": 2}

NOTICE = (
    "This is audit readiness, worked out from the documents that were read and the decisions recorded "
    "here. It is not a certificate and not a statement of compliance. The auditor decides."
)

# (key, condition in words). The order is the order on the screen.
CHECKS: tuple[tuple[str, str], ...] = (
    ("major", "No open major gap"),
    ("must_have", "Every must-have requirement is covered"),
    ("contradictions", "No open contradiction between documents"),
    ("unclear", "Nothing unclear or not assessed"),
    ("undecided", "Every requirement has a person's decision, not only a proposal"),
    ("disputed", "No decision disputed by the auditor"),
)
RULE: list[str] = [
    "In control: all six conditions hold: " + "; ".join(text[0].lower() + text[1:] for _, text in CHECKS) + ".",
    "Must-have: a requirement that asks for documented information. Covered: conform, or not applicable "
    "with a note. Not assessed: the evidence could not be read.",
    "Unknown: no assessment yet, or more than 20% of the requirements in scope could not be assessed.",
    "Not yet: everything else. Minor gaps do not block the verdict; they are counted.",
]


def _t(view: str, **params: str) -> s.Target:
    return s.Target(view=view, params=params)


def _keys(pack_id: str, keys: Sequence[str]) -> s.Target:
    return _t("triage.requirements", standard=pack_id, keys=",".join(keys))


def standard_verdict(
    std: s.Standard, reqs: Sequence[s.Requirement], contradictions: Sequence[s.Contradiction], assessed: bool
) -> s.StandardVerdict:
    pid = std.pack_id
    keys = {r.key for r in reqs}
    by = {st: [r.key for r in reqs if r.effective_state == st] for st in State}
    must_open = [r.key for r in reqs if r.documented_information_required and r.effective_state not in READY]
    open_contra = [c for c in contradictions if c.status != "dismissed" and keys & set(c.requirement_keys)]
    undecided = [r.key for r in reqs if not r.decided]
    open_questions = by[State.UNCLEAR_INTERVIEW] + by[State.NOT_ASSESSED]
    disputed = [r.key for r in reqs if r.confirmation.state == "disputed"]
    confirmed = sum(1 for r in reqs if r.confirmation.state == "confirmed")
    n = len(reqs)

    def detail(count: int, one: str, many: str) -> str:
        return (one if count == 1 else many).format(n=count)

    failing: dict[str, tuple[int, str, s.Target]] = {
        "major": (
            len(by[State.MAJOR]),
            detail(len(by[State.MAJOR]), "{n} major gap open", "{n} major gaps open"),
            _t("triage.requirements", standard=pid, state="major"),
        ),
        "must_have": (
            len(must_open),
            detail(len(must_open), "{n} must-have requirement not covered", "{n} must-have requirements not covered"),
            _keys(pid, must_open),
        ),
        "contradictions": (
            len(open_contra),
            detail(len(open_contra), "{n} open contradiction", "{n} open contradictions"),
            _t("triage.contradictions", standard=pid),
        ),
        "unclear": (
            len(open_questions),
            detail(
                len(open_questions),
                "{n} requirement unclear or not assessed",
                "{n} requirements unclear or not assessed",
            ),
            _keys(pid, open_questions),
        ),
        "undecided": (
            len(undecided),
            f"{len(undecided)} of {n} without a person's decision",
            _t("triage.requirements", standard=pid, decided="false"),
        ),
        "disputed": (
            len(disputed),
            detail(len(disputed), "{n} decision disputed", "{n} decisions disputed"),
            _keys(pid, disputed),
        ),
    }
    reviewed = sum(1 for r in reqs if r.confirmation.state != "none")
    # A condition that holds only because nothing was looked at yet says so, instead of a plain tick.
    ok_detail = {"disputed": "No dispute; the auditor has not reviewed anything yet"} if reviewed == 0 else {}
    checks = [
        s.GlanceCheck(
            key=key,
            label=label,
            ok=failing[key][0] == 0,
            count=failing[key][0],
            detail=failing[key][1] if failing[key][0] else ok_detail.get(key, label),
            target=failing[key][2] if failing[key][0] else None,
        )
        for key, label in CHECKS
    ]
    not_assessed = len(by[State.NOT_ASSESSED])
    verdict: Verdict
    if not assessed or n == 0:
        verdict, summary = "unknown", "No assessment yet: run a scan to see where this standard stands."
    elif not_assessed > UNKNOWN_SHARE * n:
        verdict = "unknown"
        summary = f"{not_assessed} of {n} requirements could not be assessed; too little to judge."
    elif all(c.ok for c in checks):
        verdict, summary = "in_control", "Every condition holds for this standard."
    else:
        bad = [c for c in checks if not c.ok]
        verdict = "not_yet"
        summary = f"{len(bad)} of the {len(checks)} conditions are not met."
    covered = sum(1 for r in reqs if r.effective_state in READY)
    numbers = [
        s.GlanceNumber(key="covered", label="covered", value=covered, of=n),
        s.GlanceNumber(key="minor", label="minor gaps", value=len(by[State.MINOR]), of=None),
        s.GlanceNumber(key="decided", label="decided by a person", value=n - len(undecided), of=n),
        s.GlanceNumber(key="confirmed", label="confirmed by the auditor", value=confirmed, of=n),
        s.GlanceNumber(key="disputed", label="disputed by the auditor", value=len(disputed), of=n),
        s.GlanceNumber(
            key="outdated",
            label="confirmation outdated",
            value=sum(1 for r in reqs if r.confirmation.state == "outdated"),
            of=n,
        ),
        s.GlanceNumber(
            key="unreviewed",
            label="not yet reviewed",
            value=sum(1 for r in reqs if r.confirmation.state == "none"),
            of=n,
        ),
    ]
    return s.StandardVerdict(
        pack_id=pid,
        standard=std.standard,
        short_name=std.short_name,
        verdict=verdict,
        label=LABEL[verdict],
        summary=summary,
        checks=checks if verdict != "unknown" or assessed else [],
        numbers=numbers,
        in_scope=n,
        target=_t("dashboard"),
        list_target=_t("triage.requirements", standard=pid),
    )


def glance(
    standards: Sequence[s.Standard],
    requirements: Sequence[s.Requirement],
    contradictions: Sequence[s.Contradiction],
    assessed: bool,
) -> s.Glance:
    """`assessed`: a scan (or the sample) has produced results to judge."""
    verdicts = [
        standard_verdict(std, [r for r in requirements if r.pack_id == std.pack_id], contradictions, assessed)
        for std in standards
    ]
    overall: Verdict = min((v.verdict for v in verdicts), key=lambda v: WORST[v]) if verdicts else "unknown"
    summary = {
        "in_control": "Every standard in the audit meets all six conditions. Minor gaps are still shown.",
        "not_yet": "Not every standard meets the six conditions yet. Each condition that fails links to "
        "what is behind it.",
        "unknown": "Too little has been assessed to give a verdict for every standard.",
    }[overall]
    return s.Glance(
        verdict=overall,
        label={"in_control": "In control", "not_yet": "Not yet in control", "unknown": "Unknown"}[overall],
        summary=summary,
        notice=NOTICE,
        rule_version=RULE_VERSION,
        rule=RULE,
        standards=verdicts,
    )
