// Level 2: landscape, triage, interviews and gaps. Lists with exact-value filters from the URL.
import { chips, conCard, empty, filterBox, fmtDate, history, listSwitch, prio, reqInline, reqTable, section, stateBadge, status, stdTag, textFilter, type Action, type Ctx, type Option } from "./components";
import { h, icon, type Child } from "./dom";
import { href, withParam } from "./router";
import { t } from "./strings";

function head(title: string, intro: string): HTMLElement {
  return h("header", { class: "page-head" }, h("h1", { tabindex: "-1" }, title), h("p", { class: "muted" }, intro));
}

function standardOptions(ctx: Ctx): Option[] {
  return [{ value: undefined, label: t.all }, ...ctx.o.standards.map((x) => ({ value: x.pack_id, label: x.short_name }))];
}

// ---------- Landscape ----------

function topicsList(ctx: Ctx): Child[] {
  const l = ctx.o.landscape;
  return [
    h(
      "ul",
      { class: "cards" },
      ...l.topics.map((tp) =>
        h(
          "li",
          { class: "card card-link", "data-key": tp.key },
          h(
            "div",
            { class: "card-head" },
            h("h2", { class: "h3" }, h("a", { class: "rowlink", href: href(["topic", tp.key]) }, tp.label)),
            tp.open_contradictions ? h("span", { class: "badge", "data-state": "contradiction" }, icon("contradiction"), h("span", {}, t.land.openContradictions(tp.open_contradictions))) : null,
          ),
          h("ul", { class: "statements" }, ...tp.statements.map((st) => h("li", {}, st.text))),
          tp.open_gap_keys.length
            ? h(
                "p",
                { class: "topic-gaps" },
                h("span", { class: "badge", "data-state": ctx.ix.req.get(tp.open_gap_keys[0] ?? "")?.effective_state ?? "minor" }, icon("minor"), h("span", {}, t.land.gapsHere)),
                ...tp.open_gap_keys.map((k) => {
                  const r = ctx.ix.req.get(k);
                  return h("a", { href: href(["requirement", k]) }, r ? `${r.standard_short} ${r.clause}` : k);
                }),
              )
            : null,
          h("p", { class: "sub" }, ...tp.document_ids.map((id) => h("span", {}, ctx.ix.doc.get(id)?.name ?? id))),
        ),
      ),
    ),
    section(t.land.silent, "block", h("p", { class: "muted" }, t.land.silentHint), h("ul", { class: "taglist" }, ...l.silent_topics.map((x) => h("li", { class: "tag" }, x.label)))),
  ];
}

function docStatus(statusValue: string, reason: string | null): HTMLElement {
  const ic = statusValue === "read" ? "conform" : statusValue === "unreadable" ? "minor" : "not_applicable";
  return h("span", { class: "doc-status", "data-status": statusValue }, icon(ic), h("span", {}, t.docStatus[statusValue] ?? statusValue), reason ? h("span", { class: "sub" }, t.skipReason[reason] ?? reason) : null);
}

function documentsList(ctx: Ctx): Child[] {
  const p = ctx.r.params;
  const st = p.get("status") ?? undefined;
  const src = p.get("source") ?? undefined;
  const docs = ctx.o.documents.filter((d) => (!st || d.status === st) && (!src || d.source_id === src));
  const table = docs.length
    ? h(
          "div",
          { class: "table-wrap" },
          h(
            "table",
            { class: "table rows" },
            h("caption", {}, t.land.docsCaption),
            h("thead", {}, h("tr", {}, h("th", { scope: "col" }, t.land.name), h("th", { scope: "col", class: "col-m" }, t.land.source), h("th", { scope: "col" }, t.land.status), h("th", { scope: "col", class: "col-l" }, t.land.modified), h("th", { scope: "col", class: "col-l" }, t.land.author))),
            h(
              "tbody",
              {},
              ...docs.map((d) =>
                h(
                  "tr",
                  { "data-key": d.id, "data-text": `${d.name} ${d.path} ${d.author}`.toLowerCase() },
                  h("th", { scope: "row" }, h("a", { class: "rowlink", href: href(["document", d.id]) }, d.name), d.review_due ? h("span", { class: "tag tag-quiet", title: t.rec.reviewDueHint }, t.rec.reviewDue) : null, h("span", { class: "sub" }, h("span", { class: "path" }, d.path), h("span", { class: "narrow-only" }, t.sourceKind[ctx.ix.src.get(d.source_id)?.kind ?? ""] ?? d.source_id))),
                  h("td", { class: "col-m" }, t.sourceKind[ctx.ix.src.get(d.source_id)?.kind ?? ""] ?? d.source_id),
                  h("td", {}, docStatus(d.status, d.skip_reason)),
                  h("td", { class: "col-l nowrap" }, fmtDate(d.modified)),
                  h("td", { class: "col-l" }, d.author),
                ),
              ),
            ),
          ),
        )
    : null;
  return [
    h(
      "div",
      { class: "filters" },
      chips(t.land.status, "status", [{ value: undefined, label: t.all }, ...Object.entries(t.docStatus).map(([value, label]) => ({ value, label }))], st),
      chips(t.land.source, "source", [{ value: undefined, label: t.all }, ...ctx.o.sources.map((x) => ({ value: x.id, label: t.sourceKind[x.kind] ?? x.kind }))], src),
    ),
    table ? textFilter(ctx, table) : null,
    table ?? empty(t.land.noDocs, withParam({ status: undefined, source: undefined })),
  ];
}

export function duplicateGroup(ctx: Ctx, id: string): HTMLElement | null {
  const g = ctx.ix.group.get(id);
  if (!g) return null;
  return h(
    "div",
    { class: "dup" },
    h("p", { class: "strong" }, g.kind === "exact" ? t.land.exact : t.land.version),
    h(
      "ul",
      { class: "links" },
      ...g.document_ids.map((d) => {
        const doc = ctx.ix.doc.get(d);
        return h("li", { class: "link-item" }, h("span", { class: "li-main" }, h("a", { href: href(["document", d]) }, doc?.name ?? d)), h("span", { class: "muted" }, t.sourceKind[ctx.ix.src.get(doc?.source_id ?? "")?.kind ?? ""] ?? "", d === g.primary_document_id ? ` · ${t.land.primary}` : ""));
      }),
    ),
    g.differences.length ? h("ul", { class: "diffs" }, ...g.differences.map((x) => h("li", {}, x))) : null,
  );
}

function duplicatesList(ctx: Ctx): Child[] {
  const groups = ctx.o.duplicate_groups;
  return [groups.length ? h("ul", { class: "cards" }, ...groups.map((g) => h("li", { class: "card" }, duplicateGroup(ctx, g.id)))) : empty(t.land.noDuplicates)];
}

function sourcesList(ctx: Ctx): Child[] {
  return [
    h("p", { class: "muted" }, t.dash.sourcesLead),
    h(
      "ul",
      { class: "cards cards-2" },
      ...ctx.o.sources.map((src) =>
        h(
          "li",
          { class: "card" },
          h("div", { class: "card-head" }, h("h2", { class: "h3" }, t.sourceKind[src.kind] ?? src.kind), src.can_write ? h("span", { class: "pill pill-warn" }, icon("warn"), t.dash.canWrite) : h("span", { class: "pill pill-ok" }, icon("lock"), t.dash.readOnly)),
          h("p", {}, src.label),
          h("p", { class: src.check_ok ? "muted" : "sub-warn" }, src.check_ok ? t.land.checkOk : t.dash.unreachable),
          h("dl", { class: "counts" }, h("div", {}, h("dt", {}, t.land.seen), h("dd", {}, String(src.seen))), h("div", {}, h("dt", {}, t.land.read), h("dd", {}, String(src.read))), h("div", {}, h("dt", {}, t.land.skipped), h("dd", {}, String(src.skipped)))),
          src.skipped_by_reason.length ? h("p", { class: "sub" }, ...src.skipped_by_reason.map((x) => h("span", {}, `${x.count} ${t.skipReason[x.reason] ?? x.reason}`))) : null,
          h("p", {}, h("a", { href: href(["analysis", "landscape"], { list: "documents", source: src.id }) }, t.land.lists.documents)),
        ),
      ),
    ),
  ];
}

export function landscapeView(ctx: Ctx): HTMLElement {
  const list = ctx.r.params.get("list") ?? "topics";
  const body = list === "documents" ? documentsList(ctx) : list === "duplicates" ? duplicatesList(ctx) : list === "sources" ? sourcesList(ctx) : topicsList(ctx);
  return h("div", { class: "view" }, head(t.land.title, t.land.intro), listSwitch(ctx.r.path, t.land.lists, list in t.land.lists ? list : "topics"), ...body);
}

// ---------- Triage ----------

function requirementsList(ctx: Ctx): Child[] {
  const p = ctx.r.params;
  const std = p.get("standard") ?? undefined;
  const state = p.get("state") ?? undefined;
  const priority = p.get("priority") ?? undefined;
  const decided = p.get("decided") ?? undefined;
  // From the overview: an explicit list of requirement keys (a failing condition), or an auditor verdict.
  const keys = p.get("keys") ? new Set((p.get("keys") ?? "").split(",")) : undefined;
  const conf = p.get("conf") ?? undefined;
  const reqs = ctx.o.triage.requirements.filter((r) => (!std || r.pack_id === std) && (!state || r.effective_state === state) && (!priority || r.priority === priority) && (!decided || String(r.decided) === decided) && (!keys || keys.has(r.key)) && (!conf || r.confirmation.state === conf));
  // Counts come from the API: per standard when one is chosen, totals otherwise; none under other filters.
  const counted = priority || decided || keys || conf ? undefined : std ? ctx.ix.std.get(std)?.by_state : ctx.o.triage.by_state;
  const count = new Map((counted ?? []).map((x) => [x.state as string, x.count]));
  const selected = std ? ctx.ix.std.get(std) : undefined;
  const table = reqs.length ? reqTable(ctx, reqs, selected ? `${selected.standard}: ${selected.scope_note}` : t.tri.captionAll, !selected) : null;
  const active = [selected?.short_name, state ? (t.state[state] ?? state) : undefined, priority ? (t.priority[priority] ?? priority) : undefined, decided === "false" ? t.tri.awaiting : decided === "true" ? t.decided : undefined, keys ? t.tri.selected(keys.size) : undefined, conf ? (t.audit.counts[conf] ?? conf) : undefined].filter((x): x is string => !!x);
  return [
    filterBox(
      active,
      chips(t.standard, "standard", standardOptions(ctx), std),
      chips(
        t.tri.stateFilter,
        "state",
        [{ value: undefined, label: t.all }, ...["major", "minor", "unclear_interview", "conform", "not_applicable"].map((value) => ({ value, label: h("span", { class: "chip-state", "data-state": value }, icon(value), t.state[value] ?? value), count: count.get(value) }))],
        state,
      ),
      chips(t.tri.priorityFilter, "priority", [{ value: undefined, label: t.all }, ...["high", "medium", "low"].map((value) => ({ value, label: t.priority[value] ?? value }))], priority),
      chips(t.tri.decision, "decided", [{ value: undefined, label: t.all }, { value: "false", label: t.tri.awaiting }, { value: "true", label: t.decided }], decided),
    ),
    table ? textFilter(ctx, table) : null,
    keys || conf ? h("p", { class: "aid" }, h("a", { href: withParam({ keys: undefined, conf: undefined }), "data-replace": "" }, t.tri.showAll)) : null,
    table ?? empty(t.tri.nothing, withParam({ standard: undefined, state: undefined, priority: undefined, decided: undefined, keys: undefined, conf: undefined })),
  ];
}

function contradictionsList(ctx: Ctx): Child[] {
  const std = ctx.r.params.get("standard");
  const cons = std ? ctx.o.contradictions.filter((c) => c.status !== "dismissed" && c.requirement_keys.some((k) => ctx.ix.req.get(k)?.pack_id === std)) : ctx.o.contradictions;
  return [cons.length ? h("div", { class: "stack" }, ...cons.map((c) => conCard(ctx, c))) : empty(t.tri.noContradictions)];
}

export function triageView(ctx: Ctx): HTMLElement {
  const list = ctx.r.params.get("list") === "contradictions" ? "contradictions" : "requirements";
  return h(
    "div",
    { class: "view" },
    head(t.tri.title, list === "contradictions" ? t.tri.introCon : t.tri.intro),
    listSwitch(ctx.r.path, t.tri.lists, list, { contradictions: ctx.o.dashboard.contradictions.open }),
    ...(list === "contradictions" ? contradictionsList(ctx) : requirementsList(ctx)),
  );
}

// ---------- Interviews and gaps ----------

function aboutLink(ctx: Ctx, a: Action): HTMLElement {
  if (a.source_type === "requirement") return reqInline(ctx, a.source_key);
  if (a.source_type === "contradiction") return h("a", { href: href(["contradiction", a.source_key]) }, `${t.rec.contradiction} ${a.source_key}`);
  return h("a", { href: href(["document", a.source_key]) }, ctx.ix.doc.get(a.source_key)?.name ?? a.source_key);
}

export function actionControls(ctx: Ctx, a: Action): HTMLElement | null {
  if (!ctx.o.capabilities.change_actions) return null;
  const button = (label: string, key: string, run: () => void) => {
    const b = h("button", { type: "button", class: "button small", "data-focus": `${key}:${a.id}` }, label);
    b.addEventListener("click", run);
    return b;
  };
  return h(
    "div",
    { class: "row-actions" },
    button(t.prep.edit, "edit", () => ctx.write.editAction(a.id)),
    a.status === "open" ? button(t.prep.done, "done", () => ctx.write.changeAction(a.id, { status: "done" })) : null,
    a.status === "open" ? button(t.prep.drop, "drop", () => ctx.write.changeAction(a.id, { status: "dropped" })) : null,
    a.status === "open" ? null : button(t.prep.reopen, "done", () => ctx.write.changeAction(a.id, { status: "open" })),
  );
}

function actionEditor(ctx: Ctx, a: Action): HTMLElement {
  const id = `edit-${a.id}`;
  const input = h("textarea", { id, rows: "3", required: "", "data-autofocus": "" }, a.text) as HTMLTextAreaElement;
  const cancel = h("button", { type: "button", class: "button small" }, t.prep.cancel);
  cancel.addEventListener("click", () => ctx.write.editAction(null));
  const form = h("form", { class: "editor" }, h("label", { for: id }, t.prep.actionText), input, h("div", { class: "row-actions" }, h("button", { type: "submit", class: "button small primary" }, t.prep.save), cancel));
  form.addEventListener("submit", (e) => {
    e.preventDefault();
    ctx.write.changeAction(a.id, { text: input.value });
  });
  return form;
}

function actionsList(ctx: Ctx): Child[] {
  const p = ctx.r.params;
  const std = p.get("standard") ?? undefined;
  const type = p.get("type") ?? undefined;
  const priority = p.get("priority") ?? undefined;
  const actions = ctx.o.preparation.actions.filter((a) => (!std || a.pack_id === std) && (!type || a.type === type) && (!priority || a.priority === priority));
  return [
    h(
      "div",
      { class: "filters" },
      chips(t.standard, "standard", standardOptions(ctx), std),
      chips(t.prep.typeFilter, "type", [{ value: undefined, label: t.all }, ...Object.entries(t.actionType).map(([value, label]) => ({ value, label }))], type),
      chips(t.tri.priorityFilter, "priority", [{ value: undefined, label: t.all }, ...ctx.o.dashboard.open_actions.map((x) => ({ value: x.priority as string, label: t.priority[x.priority] ?? x.priority, count: std || type ? undefined : x.count }))], priority),
    ),
    status(ctx.flash),
    actions.length
      ? h(
          "div",
          { class: "table-wrap" },
          h(
            "table",
            { class: "table actions" },
            h("caption", {}, t.prep.actionsCaption),
            h("thead", {}, h("tr", {}, h("th", { scope: "col" }, t.tri.priorityFilter), h("th", { scope: "col" }, t.prep.action), h("th", { scope: "col" }, t.prep.status))),
            h(
              "tbody",
              {},
              ...actions.map((a) =>
                h(
                  "tr",
                  { "data-key": a.id, "data-status": a.status },
                  h("td", {}, prio(a.priority)),
                  h(
                    "th",
                    { scope: "row" },
                    h("span", { class: "a-type" }, t.actionType[a.type] ?? a.type, " · ", aboutLink(ctx, a), " ", stdTag(ctx, a.pack_id)),
                    ctx.editing === a.id ? actionEditor(ctx, a) : h("span", { class: "a-text" }, a.text),
                    h("span", { class: "sub" }, h("span", {}, a.priority_reason), a.proposed_by_ai ? h("span", {}, t.proposedSample) : null),
                    history(a.changes, (v) => (v === null ? "" : (t.actionStatus[v] ?? v))),
                  ),
                  h("td", { class: "a-status" }, h("span", { class: "muted" }, t.actionStatus[a.status] ?? a.status), ctx.editing === a.id ? null : actionControls(ctx, a)),
                ),
              ),
            ),
          ),
        )
      : empty(t.prep.noActions, withParam({ standard: undefined, type: undefined, priority: undefined })),
  ];
}

function questionsList(ctx: Ctx): Child[] {
  const role = ctx.r.params.get("role") ?? undefined;
  const groups = ctx.o.preparation.questions_by_role;
  const shown = groups.filter((g) => !role || g.role === role);
  return [
    h("div", { class: "filters" }, chips(t.prep.role, "role", [{ value: undefined, label: t.all }, ...groups.map((g) => ({ value: g.role, label: g.label, count: g.count }))], role)),
    shown.length
      ? h(
          "div",
          { class: "stack" },
          ...shown.map((g) =>
            h(
              "section",
              { class: "card" },
              h("div", { class: "card-head" }, h("h2", { class: "h3" }, g.label), h("a", { class: "button small", href: href(["sheet", g.role]) }, t.prep.sheet)),
              h(
                "ol",
                { class: "questions" },
                ...g.questions.map((q) => h("li", {}, h("span", {}, q.text), h("span", { class: "sub" }, h("span", {}, h("a", { href: href(["requirement", q.requirement_key]) }, `${q.standard_short} ${q.clause}`)), q.proposed_by_ai ? h("span", {}, t.proposedSample) : null))),
              ),
            ),
          ),
        )
      : empty(t.prep.noQuestions, withParam({ role: undefined })),
  ];
}

export function interviewsView(ctx: Ctx): HTMLElement {
  const raw = ctx.r.params.get("list") ?? "actions";
  const list = raw in t.prep.lists ? raw : "actions";
  const body = list === "questions" ? questionsList(ctx) : actionsList(ctx);
  return h(
    "div",
    { class: "view" },
    head(t.prep.title, t.prep.intro),
    listSwitch(ctx.r.path, t.prep.lists, list, { questions: ctx.o.dashboard.interviews.questions }),
    ...body,
  );
}
