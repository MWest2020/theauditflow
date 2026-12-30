// Level 0: in one look, is the organisation in control per standard, and where is the audit.
// The verdict, its conditions and every count come from the API (analysis/glance.py); this only renders.
import type { components } from "./api";
import { fmtDate, fmtDateTime, type Ctx } from "./components";
import { h, icon, vh, type Child } from "./dom";
import { href, targetHref } from "./router";
import { t } from "./strings";
import { runningNote } from "./view-scan";
import { legend, strip } from "./view-dashboard";
import { firstRun, sourcesPanel } from "./view-sources";

type S = components["schemas"];
type Verdict = S["StandardVerdict"];

function verdictLine(verdict: string, label: string): HTMLElement {
  return h("p", { class: "verdict" }, icon(`verdict_${verdict}`), h("span", {}, label));
}

function cond(kind: "fail" | "met" | "allowed" | "na", iconName: string, body: Child[], link?: string): HTMLElement {
  const inner: Child[] = [icon(iconName), h("span", {}, ...body), link ? icon("chevron") : null];
  if (link) {
    const a = h("a", { class: "cond", "data-cond": kind, href: link }, ...inner);
    a.lastElementChild?.classList.add("cond-go");
    return h("li", {}, a);
  }
  return h("li", {}, h("p", { class: "cond", "data-cond": kind }, ...inner));
}

/** "<strong>3</strong> rest of the sentence": the count stands out, the words come from the API. */
function counted(detail: string): Child[] {
  const m = /^(\d+)(.*)$/.exec(detail);
  return m ? [h("strong", {}, m[1] ?? ""), m[2] ?? ""] : [detail];
}

function fact(n: S["GlanceNumber"]): HTMLElement {
  return h("div", {}, h("dt", {}, n.label.charAt(0).toUpperCase() + n.label.slice(1)), h("dd", {}, String(n.value), n.of === null ? null : h("span", { class: "of" }, ` ${t.ov.of} ${n.of}`)));
}

function standardCard(ctx: Ctx, v: Verdict): HTMLElement {
  const id = `v-${v.pack_id}`;
  const std = ctx.ix.std.get(v.pack_id);
  const num = new Map(v.numbers.map((n) => [n.key, n]));
  const minor = num.get("minor")?.value ?? 0;
  const failing = v.checks.filter((c) => !c.ok);
  const minorRow = minor
    ? cond("allowed", "minor", [h("strong", {}, String(minor)), t.ov.minorAllowed(minor).replace(/^\d+/, ""), h("span", { class: "muted" }, t.ov.allowed)], targetHref({ view: "triage.requirements", params: { standard: v.pack_id, state: "minor" } }))
    : null;
  let rows: HTMLElement | null = null;
  if (failing.length) {
    rows = h(
      "ul",
      { class: "conds", "aria-labelledby": `${id}-f` },
      ...failing.map((c) => cond("fail", "cross", [vh(t.ov.notMetPrefix), ...counted(c.detail)], c.target ? targetHref(c.target) : undefined)),
      ...v.checks.filter((c) => c.ok).map((c) => (c.detail === c.label ? cond("met", "check", [vh(t.ov.metPrefix), c.label]) : cond("na", "not_assessed", [vh(t.ov.metPrefix), c.detail]))),
      minorRow,
    );
  } else if (v.verdict === "in_control") {
    rows = h("ul", { class: "conds" }, cond("met", "check", [t.ov.allMet(v.checks.length)]), minorRow ?? cond("met", "check", [t.ov.noMinor]));
  } else {
    rows = h("ul", { class: "conds" }, cond("na", "not_assessed", [v.summary], targetHref(v.list_target)));
  }
  return h(
    "section",
    { class: "card verdict-card", "data-verdict": v.verdict, "aria-labelledby": id },
    h("div", { class: "card-head" }, h("h2", { id }, v.standard), h("span", { class: "muted" }, t.ov.inScope(v.in_scope))),
    verdictLine(v.verdict, v.label),
    h("p", { class: "verdict-why" }, v.summary),
    std && v.verdict !== "unknown" ? h("div", { class: "strip-box" }, strip(std), legend(std)) : null,
    h("dl", { class: "facts" }, ...["covered", "decided", "confirmed"].map((k) => num.get(k)).filter((n): n is S["GlanceNumber"] => !!n).map(fact)),
    failing.length ? h("h3", { id: `${id}-f` }, t.ov.conditions) : null,
    rows,
  );
}

export function auditBlock(ctx: Ctx): HTMLElement {
  const p = ctx.o.audit_plan;
  const confirmed = ctx.o.dashboard.readiness.confirmed_by_auditor;
  const total = ctx.o.dashboard.readiness.in_scope;
  const links = h(
    "p",
    { class: "link-row" },
    h("a", { href: href(["audit"]) }, t.audit.auditPage),
    h("a", { href: href(["report"]) }, t.audit.report),
    h("a", { href: ctx.o.links.export_xlsx, download: "" }, icon("download"), t.audit.exportXlsx),
  );
  if (!p?.planned_on) {
    const can = ctx.o.capabilities.plan_audit;
    return h(
      "section",
      { class: "card audit-block", "aria-labelledby": "audit-h" },
      h("h2", { id: "audit-h" }, t.audit.where),
      h(
        "div",
        { class: "empty-plan" },
        icon("calendar"),
        h("p", { class: "strong" }, t.audit.noPlan),
        h("p", { class: "muted" }, can ? t.audit.noPlanCan : t.audit.noPlanCannot),
        can ? h("a", { class: "button primary", href: href(["audit"], { edit: "plan" }) }, t.audit.planTheAudit) : null,
      ),
      h("dl", { class: "kv" }, h("dt", {}, t.audit.confirmedBy), h("dd", {}, h("strong", {}, String(confirmed)), ` ${t.ov.of} ${total}`)),
      links,
    );
  }
  return h(
    "section",
    { class: "card audit-block", "aria-labelledby": "audit-h" },
    h("h2", { id: "audit-h" }, t.audit.where),
    h("p", { class: "audit-date" }, h("span", { class: "date" }, fmtDate(p.planned_on)), p.days_to_go === null ? null : h("span", { class: "countdown" }, t.audit.inDays(p.days_to_go))),
    h(
      "dl",
      { class: "kv" },
      h("dt", {}, t.audit.auditor),
      h("dd", {}, p.auditor_name || t.audit.notSet, p.auditor_org ? h("span", { class: "sub" }, p.auditor_org) : null),
      h("dt", {}, t.audit.scope),
      h("dd", {}, p.scope_note || t.audit.notSet),
      h("dt", {}, t.audit.confirmedBy),
      h("dd", {}, h("strong", {}, String(confirmed)), ` ${t.ov.of} ${total}`),
    ),
    links,
  );
}

function rule(ctx: Ctx): HTMLElement {
  const g = ctx.o.glance;
  const stds = g.standards.filter((v) => v.checks.length);
  const keys = stds[0]?.checks.map((c) => c.key) ?? [];
  return h(
    "details",
    { class: "rule" },
    h("summary", {}, icon("chevron"), h("span", {}, t.ov.rule), h("span", { class: "sub" }, t.ov.ruleVersion(g.rule_version))),
    h(
      "div",
      { class: "rule-body" },
      h("p", {}, t.ov.ruleIntro),
      stds.length
        ? h(
            "div",
            { class: "table-wrap" },
            h(
              "table",
              { class: "table rule-table" },
              h("caption", { class: "vh" }, t.ov.rule),
              h("thead", {}, h("tr", {}, h("th", { scope: "col" }, t.ov.ruleCondition), ...stds.map((v) => h("th", { scope: "col" }, v.short_name)))),
              h(
                "tbody",
                {},
                ...keys.map((k, i) => {
                  const first = stds[0]?.checks.find((c) => c.key === k);
                  return h(
                    "tr",
                    {},
                    h("th", { scope: "row" }, h("span", { class: "rule-n" }, `${i + 1}`), first?.label ?? k),
                    ...stds.map((v) => {
                      const c = v.checks.find((x) => x.key === k);
                      return h("td", {}, c ? h("span", { class: "rule-cell", "data-cond": c.ok ? "met" : "fail" }, icon(c.ok ? "check" : "cross"), vh(c.ok ? t.ov.metPrefix : t.ov.notMetPrefix), c.ok ? "—" : String(c.count)) : null);
                    }),
                  );
                }),
              ),
            ),
          )
        : null,
      h("ul", { class: "rule-else" }, ...g.rule.map((line) => h("li", {}, line))),
    ),
  );
}

export function overviewView(ctx: Ctx): HTMLElement {
  const o = ctx.o;
  const g = o.glance;
  const org = o.style?.display_name || o.workspace_name;
  const go = g.verdict === "in_control" ? [t.ov.goInControl, "button large"] : g.verdict === "unknown" ? [t.ov.goUnknown, "button large primary"] : [t.ov.goNotYet, "button large primary"];
  const when = o.scan.state === "none" ? t.ov.notScanned : t.ov.scanned(fmtDateTime(o.scan.finished_at ?? o.scan.started_at));
  // A scanning instance before its first scan: the next step, not a page of empty verdicts.
  if (o.scan.state === "none" && o.capabilities.scan_provider) {
    return h(
      "div",
      { class: "view view-overview view-first-run" },
      h("header", { class: "page-head" }, h("h1", { tabindex: "-1" }, t.ov.title), h("p", { class: "muted" }, [...o.standards.map((x) => x.standard), when].join(" · "))),
      h("div", { class: "fr-grid" }, firstRun(ctx), h("div", { class: "fr-side" }, sourcesPanel(ctx), auditBlock(ctx))),
    );
  }
  return h(
    "div",
    { class: "view view-overview" },
    h("header", { class: "page-head" }, h("h1", { tabindex: "-1" }, t.ov.title), h("p", { class: "muted" }, [...o.standards.map((x) => x.standard), when].join(" · "))),
    runningNote(ctx),
    h(
      "section",
      { class: "verdict-hero", "data-verdict": g.verdict, "aria-label": g.label },
      h(
        "div",
        {},
        h("p", { class: "eyebrow" }, t.ov.eyebrow(org)),
        verdictLine(g.verdict, g.label),
        h("p", { class: "hero-tag" }, h("span", { class: "tag" }, t.ov.readinessTag)),
        h("p", { class: "hero-why" }, g.summary),
        h("p", { class: "hero-note" }, g.notice),
      ),
      h(
        "div",
        { class: "hero-go" },
        h("a", { class: go[1] ?? "button large", href: href(["dashboard"]) }, go[0] ?? ""),
        o.audit_plan?.planned_on ? h("a", { class: "golink hero-audit", href: href(["audit"]) }, icon("calendar"), t.ov.auditOn(fmtDate(o.audit_plan.planned_on), o.audit_plan.days_to_go === null ? "" : t.audit.inDays(o.audit_plan.days_to_go))) : null,
      ),
    ),
    h("div", { class: "ov-grid" }, ...g.standards.map((v) => standardCard(ctx, v)), auditBlock(ctx)),
    sourcesPanel(ctx),
    rule(ctx),
  );
}
