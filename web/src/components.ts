// Shared building blocks. No business logic: lookups by id, exact-value filters, and rendering.
import type { ScanChapters, ScanStatus } from "./view-scan";
import type { components } from "./api";
import { h, icon, prioGlyph, vh, type Child } from "./dom";
import { href, refresh, withParam, type Route } from "./router";
import { t } from "./strings";

type S = components["schemas"];
export type Overview = S["Overview"];
export type Requirement = S["Requirement"];
export type Contradiction = S["Contradiction"];
export type Doc = S["Document"];
export type Action = S["Action"];
export type Topic = S["Topic"];
export type Standard = S["Standard"];
export type Question = S["Question"];
export type RoleQuestion = Question & { roleLabel: string };

export type Index = {
  req: Map<string, Requirement>;
  doc: Map<string, Doc>;
  con: Map<string, Contradiction>;
  topic: Map<string, Topic>;
  std: Map<string, Standard>;
  src: Map<string, S["Source"]>;
  action: Map<string, Action>;
  group: Map<string, S["DuplicateGroup"]>;
  questions: Map<string, RoleQuestion[]>;
};

export function buildIndex(o: Overview): Index {
  const questions = new Map<string, RoleQuestion[]>();
  for (const g of o.preparation.questions_by_role) {
    for (const q of g.questions) {
      const list = questions.get(q.requirement_key) ?? [];
      list.push({ ...q, roleLabel: g.label });
      questions.set(q.requirement_key, list);
    }
  }
  return {
    req: new Map(o.triage.requirements.map((r) => [r.key, r])),
    doc: new Map(o.documents.map((d) => [d.id, d])),
    con: new Map(o.contradictions.map((c) => [c.id, c])),
    topic: new Map(o.landscape.topics.map((x) => [x.key, x])),
    std: new Map(o.standards.map((x) => [x.pack_id, x])),
    src: new Map(o.sources.map((x) => [x.id, x])),
    action: new Map(o.preparation.actions.map((a) => [a.id, a])),
    group: new Map(o.duplicate_groups.map((g) => [g.id, g])),
    questions,
  };
}

export type Flash = { text: string; error?: boolean };
export type Writes = {
  startScan(mode?: "full" | "ingest", masking?: "on" | "off" | null): void;
  startModelStep(scanId: string, masking: "on" | "off" | null): void;
  decideRequirement(key: string, state: S["RequirementDecisionRequest"]["state"], note: string, label: string): void;
  decideContradiction(id: string, status: S["ContradictionDecisionRequest"]["status"], note: string, label: string): void;
  changeAction(id: string, change: { text?: string; status?: "open" | "done" | "dropped" }): void;
  editAction(id: string | null): void;
  confirm(target: "requirement" | "contradiction", key: string, verdict: "confirmed" | "disputed", note: string): void;
  choosePrimary(documentId: string): void;
  fail(text: string): void;
  done(text: string): void;
};
export type Ctx = { o: Overview; ix: Index; r: Route; flash: Flash | null; editing: string | null; write: Writes; scan: ScanStatus | null; chapters: ScanChapters | null; ws: string };

// ---------- formatting (display only) ----------

const dateTime = new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit" });
const dateOnly = new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "short", year: "numeric" });
export function fmtDateTime(iso: string | null | undefined): string {
  if (!iso) return "";
  const d = new Date(iso);
  return Number.isNaN(d.getTime()) ? iso : dateTime.format(d);
}
export function fmtDate(iso: string | null | undefined): string {
  if (!iso) return "";
  const d = new Date(iso);
  return Number.isNaN(d.getTime()) ? iso : dateOnly.format(d);
}

// ---------- small parts ----------

export function stateBadge(state: string): HTMLElement {
  return h("span", { class: "badge", "data-state": state }, icon(state), h("span", {}, t.state[state] ?? state));
}

export function prio(priority: string, opts: { word?: boolean } = {}): HTMLElement {
  const label = t.priority[priority] ?? priority;
  if (priority === "none") return h("span", { class: "prio prio-none", "data-priority": priority }, h("span", { "aria-hidden": "true" }, "—"), vh(opts.word ? `${label} ${t.priorityWord}` : label));
  return h("span", { class: "prio", "data-priority": priority }, prioGlyph(priority), h("span", { class: "prio-word" }, opts.word ? `${label} ${t.priorityWord}` : label));
}

export const tag = (text: string): HTMLElement => h("span", { class: "tag" }, text);

export function stdTag(ctx: Ctx, packId: string | null | undefined): HTMLElement | null {
  const std = packId ? ctx.ix.std.get(packId) : undefined;
  return std ? h("span", { class: "tag", title: std.standard }, std.tag, vh(` (${std.standard})`)) : null;
}

export function status(flash: Flash | null): HTMLElement {
  return h("p", { class: `status${flash?.error ? " status-error" : ""}`, role: flash?.error ? "alert" : "status" }, flash ? flash.text : "");
}

export function section(title: string, cls: string, ...children: Child[]): HTMLElement {
  return h("section", { class: cls }, h("h2", {}, title), ...children);
}

/** A quote with where to find it: document (link), source, path, anchor. "anchor" mode is for the document's own record. */
export function quote(ctx: Ctx, q: { document_id: string; document_name?: string; anchor: string; text: string }, linkDoc: boolean | "anchor" = true): HTMLElement {
  const doc = ctx.ix.doc.get(q.document_id);
  const src = doc ? ctx.ix.src.get(doc.source_id) : undefined;
  const name = doc?.name ?? q.document_name ?? q.document_id;
  const full = linkDoc !== "anchor";
  return h(
    "figure",
    { class: "quote" },
    h("blockquote", { lang: "nl" }, q.text),
    h(
      "figcaption",
      {},
      full ? (linkDoc === true ? h("a", { href: href(["document", q.document_id]) }, name) : h("span", { class: "q-doc" }, name)) : null,
      full && src ? h("span", {}, t.sourceKind[src.kind] ?? src.kind) : null,
      full && doc ? h("span", { class: "path" }, doc.path) : null,
      h("span", { class: "q-anchor" }, q.anchor),
    ),
  );
}

export function crumbs(...items: [string, string | null][]): HTMLElement {
  return h(
    "nav",
    { class: "crumbs", "aria-label": t.breadcrumb },
    h(
      "ol",
      {},
      ...items.map(([label, link]) => h("li", {}, link ? h("a", { href: link }, label) : h("span", { "aria-current": "page" }, label))),
    ),
  );
}

export type Option = { value: string | undefined; label: Child; count?: number };

/** Filter chips: links that change one query parameter and replace the history entry. */
export function chips(label: string, param: string, options: Option[], current: string | undefined): HTMLElement {
  return h(
    "div",
    { class: "filter" },
    h("span", { class: "filter-label", id: `f-${param}` }, label),
    h(
      "ul",
      { class: "chips", "aria-labelledby": `f-${param}` },
      ...options.map((o) =>
        h(
          "li",
          {},
          h(
            "a",
            { class: "chip", href: withParam({ [param]: o.value }), "data-replace": "", "data-focus": `${param}:${o.value ?? ""}`, "aria-current": (o.value ?? "") === (current ?? "") ? "true" : undefined },
            o.label,
            o.count === undefined ? null : h("span", { class: "chip-count" }, String(o.count)),
          ),
        ),
      ),
    ),
  );
}

let filtersOpen = false;
/** Filters in one toolbar; below 640 px they sit behind a "Filters" disclosure that remembers being opened. */
export function filterBox(active: string[], ...groups: HTMLElement[]): HTMLElement {
  const wide = window.matchMedia("(min-width: 640px)").matches;
  const box = h(
    "details",
    { class: "filters-box", open: wide || filtersOpen ? "" : undefined },
    h("summary", { "data-focus": "filters" }, t.filters, active.length ? h("span", { class: "muted" }, ` · ${active.join(" · ")}`) : null),
    h("div", { class: "filters" }, ...groups),
  ) as HTMLDetailsElement;
  box.addEventListener("toggle", () => {
    if (!window.matchMedia("(min-width: 640px)").matches) filtersOpen = box.open;
  });
  return box;
}

/** Switch between the lists of one analysis view. */
export function listSwitch(path: string[], lists: Record<string, string>, current: string, counts: Record<string, number> = {}): HTMLElement {
  return h(
    "ul",
    { class: "switch" },
    ...Object.entries(lists).map(([value, label]) =>
      h(
        "li",
        {},
        h(
          "a",
          { href: href(path, { list: value }), "data-replace": "", "data-focus": `list:${value}`, "aria-current": value === current ? "true" : undefined },
          label,
          counts[value] === undefined ? null : h("span", { class: "chip-count" }, String(counts[value])),
        ),
      ),
    ),
  );
}

export function empty(text: string, clearHref?: string): HTMLElement {
  return h("p", { class: "empty" }, text, clearHref ? " " : null, clearHref ? h("a", { href: clearHref, "data-replace": "" }, t.land.clear) : null);
}

/**
 * A plain text box above a table: hides the rows that do not contain the typed text.
 * An exact substring match on what the row already shows; no ranking, no sorting.
 */
export function textFilter(ctx: Ctx, wrap: HTMLElement): HTMLElement {
  const input = h("input", { type: "search", id: "q", autocomplete: "off", value: ctx.r.params.get("q") ?? "" }) as HTMLInputElement;
  const none = h("p", { class: "empty" }, t.searchNone);
  const apply = (): void => {
    const needle = input.value.trim().toLowerCase();
    let any = false;
    wrap.querySelectorAll<HTMLElement>("tbody tr").forEach((row) => {
      const hit = (row.dataset.text ?? "").includes(needle);
      row.hidden = !hit;
      if (hit) any = true;
    });
    wrap.hidden = !any;
    none.hidden = any;
  };
  input.addEventListener("input", () => {
    apply();
    window.history.replaceState(null, "", withParam({ q: input.value.trim() || undefined }));
    refresh();
  });
  apply();
  return h("div", { class: "search" }, h("label", { for: "q" }, t.search), input, none);
}

// ---------- requirement rows ----------

export function reqTable(ctx: Ctx, reqs: Requirement[], caption: string, showStandard = true): HTMLElement {
  const director = ctx.r.view === "summary";
  // Explicit roles: below 640 px the rows are laid out as stacked cards, and the roles keep the table semantics.
  return h(
    "div",
    { class: "table-wrap" },
    h(
      "table",
      { class: "table rows stack-s", role: "table" },
      h("caption", {}, caption),
      h(
        "thead",
        { role: "rowgroup" },
        h(
          "tr",
          { role: "row" },
          h("th", { scope: "col", role: "columnheader" }, t.tri.requirement),
          showStandard ? h("th", { scope: "col", role: "columnheader", class: "col-l" }, t.standard) : null,
          h("th", { scope: "col", role: "columnheader" }, t.tri.stateFilter),
          h("th", { scope: "col", role: "columnheader" }, t.tri.priorityFilter),
          h("th", { scope: "col", role: "columnheader" }, t.tri.decision),
        ),
      ),
      h(
        "tbody",
        { role: "rowgroup" },
        ...reqs.map((r) =>
          h(
            "tr",
            { role: "row", "data-key": r.key, "data-text": `${r.clause} ${r.label} ${r.standard_short}`.toLowerCase() },
            h(
              "th",
              { scope: "row", role: "rowheader" },
              h(
                "a",
                { class: "rowlink", href: href(["requirement", r.key]) },
                director ? null : h("span", { class: "clause" }, r.clause),
                director ? null : " ",
                h("span", { class: "label" }, r.label),
              ),
              h(
                "span",
                { class: "sub" },
                director ? h("span", {}, r.clause) : null,
                h("span", {}, t.basis[r.basis] ?? r.basis),
                r.contradiction_ids.length ? h("span", { class: "sub-warn" }, icon("contradiction"), t.tri.contradicted) : null,
                r.decided && r.evidence_changed ? h("span", { class: "sub-warn" }, icon("warn"), t.conf.evidenceChanged) : null,
                showStandard ? h("span", { class: "below-l" }, r.standard_short) : null,
              ),
            ),
            showStandard ? h("td", { role: "cell", class: "col-l" }, stdTag(ctx, r.pack_id)) : null,
            h("td", { role: "cell" }, stateBadge(r.effective_state)),
            h("td", { role: "cell" }, vh(`${t.tri.priorityFilter}: `), prio(r.priority)),
            h("td", { role: "cell", class: "muted" }, r.decided ? t.decided : t.proposed),
          ),
        ),
      ),
    ),
  );
}

export function reqLinkItem(ctx: Ctx, key: string): HTMLElement {
  const r = ctx.ix.req.get(key);
  if (!r) return h("li", {}, key);
  return h(
    "li",
    { class: "link-item", "data-key": key },
    h("span", { class: "li-main" }, stdTag(ctx, r.pack_id), h("a", { href: href(["requirement", key]) }, h("span", { class: "clause" }, r.clause), " ", r.label)),
    stateBadge(r.effective_state),
  );
}

export function conLinkItem(ctx: Ctx, id: string): HTMLElement {
  const c = ctx.ix.con.get(id);
  return h(
    "li",
    { class: "link-item", "data-key": id },
    h("span", { class: "li-main" }, icon("contradiction"), h("a", { href: href(["contradiction", id]) }, c ? `${c.id} · ${c.topic_label}` : id)),
    c ? h("span", { class: "muted" }, t.conStatus[c.status] ?? c.status) : null,
  );
}

/**
 * Previous and next item awaiting a decision, in the order the API lists them (a lookup, not a ranking).
 * The position is the place in that list; the total is the API's own count.
 */
export function awaitingNav(ctx: Ctx, key: string): HTMLElement | null {
  const keys = ctx.o.preparation.awaiting_decision;
  if (!keys.length) return null;
  const at = keys.indexOf(key);
  const link = (k: string | undefined, label: string, focus: string): HTMLElement | null => {
    if (!k) return null;
    const path = ctx.ix.req.has(k) ? ["requirement", k] : ctx.ix.con.has(k) ? ["contradiction", k] : null;
    const r = ctx.ix.req.get(k);
    return path ? h("a", { class: "button small", href: href(path), "data-focus": focus }, label, h("span", { class: "vh" }, `: ${r ? `${r.standard_short} ${r.clause}` : k}`)) : null;
  };
  const prev = at > 0 ? link(keys[at - 1], `‹ ${t.rec.prevAwaiting}`, "nav:prev") : null;
  const next = at === -1 ? link(keys[0], `${t.rec.firstAwaiting} ›`, "nav:next") : link(keys[at + 1], `${t.rec.nextAwaiting} ›`, "nav:next");
  if (!prev && !next) return null;
  return h("nav", { class: "awaiting-nav", "aria-label": t.rec.awaitingNav }, prev, at === -1 ? null : h("span", { class: "muted" }, t.rec.position(at + 1, ctx.o.dashboard.awaiting_decision)), next);
}

/** The two quotes of a contradiction, with what differs. Used inside evidence and in the report. */
export function conPair(ctx: Ctx, c: Contradiction, link = true): HTMLElement {
  return h(
    "div",
    { class: "con-inline", "data-key": c.id },
    h("p", {}, icon("contradiction"), " ", h("span", { class: "strong" }, `${t.rec.contradiction} `), link ? h("a", { href: href(["contradiction", c.id]) }, c.id) : c.id, `: ${c.explanation}`),
    h("div", { class: "pair" }, quote(ctx, c.a, link), h("span", { class: "versus", "aria-hidden": "true" }, "≠"), quote(ctx, c.b, link)),
  );
}

/** A contradiction with both quotes side by side. */
export function conCard(ctx: Ctx, c: Contradiction, link = true): HTMLElement {
  return h(
    "article",
    { class: "card con", "data-key": c.id },
    h(
      "header",
      { class: "card-head" },
      h("h3", {}, icon("contradiction"), " ", `${c.id} · ${c.topic_label}`),
      h("span", { class: "head-meta" }, h("span", { class: "muted" }, t.conStatus[c.status] ?? c.status), prio(c.priority)),
    ),
    h("p", {}, c.explanation),
    h("div", { class: "pair" }, quote(ctx, c.a), h("span", { class: "versus", "aria-hidden": "true" }, "≠"), quote(ctx, c.b)),
    h(
      "p",
      { class: "sub" },
      c.requirement_keys.length ? h("span", {}, `${t.tri.affects} `, ...c.requirement_keys.flatMap((k, i) => [i ? ", " : null, reqInline(ctx, k)])) : null,
      link ? h("span", {}, h("a", { href: href(["contradiction", c.id]) }, t.tri.details)) : null,
    ),
  );
}

export function reqInline(ctx: Ctx, key: string): HTMLElement {
  const r = ctx.ix.req.get(key);
  return h("a", { href: href(["requirement", key]) }, r ? `${r.standard_short} ${r.clause}` : key);
}

/** History of decisions or changes, newest as the API orders them. */
export function history(rows: S["DecisionRecord"][], valueLabel: (v: string | null) => string): HTMLElement | null {
  if (!rows.length) return null;
  return h("details", { class: "log" }, h("summary", {}, t.rec.history), historyList(rows, valueLabel));
}

function historyList(rows: S["DecisionRecord"][], valueLabel: (v: string | null) => string): HTMLElement {
  return h(
    "ul",
    { class: "history" },
    ...rows.map((d) =>
      h("li", {}, h("span", { class: "strong" }, valueLabel(d.value)), d.note ? ` · ${d.note}` : null, h("span", { class: "sub" }, t.rec.historyRow(d.actor, fmtDateTime(d.at)))),
    ),
  );
}
