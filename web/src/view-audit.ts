// The audit: its plan (date, auditor, scope), what the auditor confirmed per standard, the report,
// the export and the audit log. Counts come from the API (glance numbers); the plan is saved through /v1.
import type { components } from "./api";
import { api } from "./client";
import { fmtDate, fmtDateTime, status, type Ctx, type Flash } from "./components";
import { h, icon, type Child } from "./dom";
import { href, targetHref } from "./router";
import { t } from "./strings";

type S = components["schemas"];
export type AuditHooks = { planChanged(flash: Flash): Promise<void> };

function field(id: string, label: string, input: HTMLElement, hint?: string): HTMLElement {
  return h("div", { class: "field" }, h("label", { for: id }, label), hint ? h("span", { class: "hint", id: `${id}-hint` }, hint) : null, input);
}

function planForm(ctx: Ctx, hooks: AuditHooks, onCancel: () => void): HTMLElement {
  const p = ctx.o.audit_plan;
  const date = h("input", { type: "date", id: "plan-date", value: p?.planned_on ?? "", "aria-describedby": "plan-date-hint" }) as HTMLInputElement;
  const name = h("input", { type: "text", id: "plan-auditor", maxlength: "120", value: p?.auditor_name ?? "", autocomplete: "off" }) as HTMLInputElement;
  const org = h("input", { type: "text", id: "plan-firm", maxlength: "120", value: p?.auditor_org ?? "", autocomplete: "off" }) as HTMLInputElement;
  const scope = h("textarea", { id: "plan-scope", maxlength: "600", rows: "3", "aria-describedby": "plan-scope-hint" }, p?.scope_note ?? "") as HTMLTextAreaElement;
  const msg = h("p", { class: "status status-error", role: "alert" });
  const cancel = h("button", { type: "button", class: "button" }, t.audit.cancel);
  cancel.addEventListener("click", onCancel);
  const form = h(
    "form",
    { class: "form", id: "plan-form" },
    field("plan-date", t.audit.date, date, t.audit.dateHint),
    h("div", { class: "field-2" }, field("plan-auditor", t.audit.auditor, name), field("plan-firm", t.audit.firm, org)),
    field("plan-scope", t.audit.scope, scope, t.audit.scopeHint),
    h("div", { class: "form-actions" }, h("button", { type: "submit", class: "button primary", "data-focus": "plan:save" }, t.audit.save), cancel),
    msg,
  ) as HTMLFormElement;
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    msg.textContent = "";
    const { response, error } = await api.PUT("/v1/workspaces/{workspace_id}/audits/{audit_id}/plan", {
      params: { path: { workspace_id: ctx.ws, audit_id: ctx.o.audit_id } },
      body: { planned_on: date.value || null, auditor_name: name.value.trim(), auditor_org: org.value.trim(), scope_note: scope.value.trim() },
    });
    if (!response.ok) {
      const detail = (error as { detail?: string } | undefined)?.detail;
      msg.textContent = detail ? `${t.audit.failed} ${detail}` : t.audit.failed;
      return;
    }
    await hooks.planChanged({ text: t.audit.saved });
  });
  queueMicrotask(() => date.focus());
  return form;
}

function planRead(ctx: Ctx, edit: HTMLElement | null): Child[] {
  const p = ctx.o.audit_plan;
  if (!p?.planned_on) {
    return [
      h(
        "div",
        { class: "empty-plan" },
        icon("calendar"),
        h("p", { class: "strong" }, t.audit.noPlan),
        h("p", { class: "muted" }, ctx.o.capabilities.plan_audit ? t.audit.noPlanCan : t.audit.noPlanCannot),
        edit,
      ),
    ];
  }
  return [
    h("p", { class: "audit-date" }, h("span", { class: "date" }, fmtDate(p.planned_on)), p.days_to_go === null ? null : h("span", { class: "countdown" }, t.audit.inDays(p.days_to_go))),
    h(
      "dl",
      { class: "kv" },
      h("dt", {}, t.audit.auditor),
      h("dd", {}, p.auditor_name || t.audit.notSet, p.auditor_org ? h("span", { class: "sub" }, p.auditor_org) : null),
      h("dt", {}, t.audit.scope),
      h("dd", {}, p.scope_note || t.audit.notSet),
    ),
    p.updated_at && p.updated_by ? h("p", { class: "aid" }, t.audit.changed(fmtDateTime(p.updated_at), p.updated_by)) : null,
    ctx.o.capabilities.plan_audit ? null : h("p", { class: "readonly-note" }, icon("lock"), t.audit.onlyPlanners),
  ];
}

function countCell(label: string, iconName: string, tone: string, n: number, link: string): HTMLElement {
  const inner = [h("span", { class: "count-label" }, icon(iconName), label), h("span", { class: "count-n" }, String(n))];
  return n > 0 ? h("a", { class: "count", "data-tone": tone, href: link }, ...inner) : h("p", { class: "count", "data-tone": tone, "data-zero": "" }, ...inner);
}

function confirmCard(v: S["StandardVerdict"]): HTMLElement {
  const n = new Map(v.numbers.map((x) => [x.key, x.value]));
  const list = (conf: string) => targetHref({ view: "triage.requirements", params: { standard: v.pack_id, conf } });
  return h(
    "section",
    { class: "card" },
    h("div", { class: "card-head" }, h("h3", {}, v.standard), h("span", { class: "muted" }, t.audit.confirmedStd(n.get("confirmed") ?? 0, v.in_scope))),
    h(
      "div",
      { class: "count-grid" },
      countCell(t.audit.counts.confirmed ?? "", "conform", "covered", n.get("confirmed") ?? 0, list("confirmed")),
      countCell(t.audit.counts.disputed ?? "", "major", "major", n.get("disputed") ?? 0, list("disputed")),
      countCell(t.audit.counts.outdated ?? "", "minor", "minor", n.get("outdated") ?? 0, list("outdated")),
      countCell(t.audit.counts.none ?? "", "not_assessed", "na", n.get("unreviewed") ?? 0, list("none")),
    ),
  );
}

export function auditView(ctx: Ctx, hooks: AuditHooks): HTMLElement {
  const o = ctx.o;
  const planBox = h("div", { class: "stack" });
  const editButton = (primary: boolean): HTMLElement | null => {
    if (!o.capabilities.plan_audit) return null;
    const b = h("button", { type: "button", class: `button${primary ? " primary" : " small"}`, "data-focus": "plan:edit" }, icon("edit"), o.audit_plan?.planned_on ? t.audit.editPlan : t.audit.planTheAudit);
    b.addEventListener("click", () => showForm());
    return b;
  };
  const head = h("div", { class: "card-head" }, h("h2", {}, t.audit.plan), o.audit_plan?.planned_on ? editButton(false) : null);
  const showRead = (): void => {
    planBox.replaceChildren(...planRead(ctx, o.audit_plan?.planned_on ? null : editButton(true)).filter((x): x is HTMLElement => !!x));
  };
  const showForm = (): void => {
    planBox.replaceChildren(planForm(ctx, hooks, () => {
      showRead();
      planBox.querySelector<HTMLElement>("[data-focus='plan:edit']")?.focus();
    }));
  };
  if (ctx.r.params.get("edit") === "plan" && o.capabilities.plan_audit) showForm();
  else showRead();

  const confirmed = o.dashboard.readiness.confirmed_by_auditor;
  const total = o.dashboard.readiness.in_scope;
  const reportCard = h(
    "section",
    { class: "card" },
    h("h2", {}, t.audit.reportCard),
    h(
      "ul",
      { class: "links" },
      h("li", { class: "link-item" }, h("span", { class: "li-main" }, h("a", { class: "golink", href: href(["report"]) }, t.audit.report), h("span", { class: "sub" }, t.audit.reportLead))),
      h("li", { class: "link-item" }, h("span", { class: "li-main" }, h("a", { class: "golink", href: o.links.export_xlsx, download: "" }, icon("download"), t.audit.exportXlsx), h("span", { class: "sub" }, t.audit.exportLead))),
      o.capabilities.read_log
        ? h("li", { class: "link-item" }, h("span", { class: "li-main" }, h("a", { class: "golink", href: href(["log"]) }, icon("log"), t.nav.log), h("span", { class: "sub" }, t.audit.logLead)))
        : null,
    ),
  );
  return h(
    "div",
    { class: "view view-audit" },
    h("header", { class: "page-head" }, h("h1", { tabindex: "-1" }, t.audit.title), h("p", { class: "muted" }, t.audit.lead)),
    status(ctx.flash),
    h("div", { class: "audit-grid" }, h("section", { class: "card" }, head, planBox), reportCard),
    h(
      "section",
      { class: "audit-confirm" },
      h("div", { class: "section-head" }, h("h2", {}, t.audit.confirmTitle), h("span", { class: "muted" }, `${confirmed} ${t.ov.of} ${total}`)),
      h("p", { class: "muted" }, confirmed === 0 ? `${t.audit.confirmNone} ` : "", t.audit.decidedLine(o.dashboard.readiness.decided_by_person, total)),
      h("div", { class: "confirm-cards" }, ...o.glance.standards.map(confirmCard)),
      h("p", { class: "aid" }, t.audit.legend),
    ),
  );
}
