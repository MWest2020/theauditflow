// The printable report: same facts as the screens, laid out for A4.
import { conPair, fmtDateTime, prio, quote, stateBadge, type Ctx, type Standard } from "./components";
import { withParam } from "./router";
import { h, type Child } from "./dom";
import { t } from "./strings";

function standardSection(ctx: Ctx, std: Standard): HTMLElement {
  const o = ctx.o;
  const reqs = o.triage.requirements.filter((r) => r.pack_id === std.pack_id);
  const cons = o.contradictions.filter((c) => c.requirement_keys.some((k) => std.requirement_keys.includes(k)));
  const roles = o.preparation.questions_by_role.map((g) => ({ label: g.label, questions: g.questions.filter((q) => q.pack_id === std.pack_id) }));
  return h(
    "section",
    { class: "rep-standard" },
    h("h2", { id: `sec-${std.pack_id}`, tabindex: "-1" }, std.standard),
    h("p", { class: "muted" }, std.scope_note),
    h("h3", {}, t.rep.requirements),
    ...reqs.map((r) => {
      const action = r.action_id ? ctx.ix.action.get(r.action_id) : undefined;
      return h(
        "article",
        { class: "rep-req" },
        h("h4", {}, h("span", { class: "clause" }, r.clause), " ", r.label),
        h("p", { class: "rep-line" }, stateBadge(r.effective_state), prio(r.priority, { word: true }), h("span", { class: "muted" }, r.decided ? t.rec.decidedBy : t.rec.notDecided), h("span", { class: "muted" }, t.basis[r.basis] ?? r.basis)),
        h("p", {}, h("span", { class: "strong" }, `${t.rec.why}: `), r.rationale),
        ...r.quotes.map((q) => quote(ctx, q)),
        ...r.contradiction_ids.flatMap((id) => {
          const c = ctx.ix.con.get(id);
          return c ? [conPair(ctx, c)] : [];
        }),
        r.quotes.length ? null : h("p", { class: "muted" }, t.rec.noQuote, " ", t.rec.searched(r.searched_documents, r.unreadable_documents)),
        action ? h("p", {}, h("span", { class: "strong" }, `${t.rep.actionLabel}: `), action.text) : null,
      );
    }),
    cons.length ? h("h3", {}, t.rep.contradictions) : null,
    cons.length ? h("ul", { class: "rep-list rep-plain" }, ...cons.map((c) => h("li", {}, h("span", { class: "strong" }, `${c.id} · ${c.topic_label}`), `: ${c.explanation} `, h("span", { class: "muted" }, `(${t.conStatus[c.status] ?? c.status})`)))) : null,
    h("h3", {}, t.rep.interviewPlan),
    ...roles.flatMap((g): Child[] => (g.questions.length ? [h("h4", {}, g.label), h("ol", { class: "questions" }, ...g.questions.map((q) => h("li", {}, q.text, " ", h("span", { class: "muted" }, `(${q.clause})`))))] : [])),
  );
}

export function reportView(ctx: Ctx): HTMLElement {
  const o = ctx.o;
  const only = ctx.r.params.get("standard");
  const standards = o.standards.filter((x) => !only || x.pack_id === only);
  const r = o.dashboard.readiness;
  const dc = o.dashboard.documents;
  const when = fmtDateTime(o.scan.finished_at ?? o.scan.started_at);
  const print = h("button", { type: "button", class: "button primary" }, t.rep.print);
  print.addEventListener("click", () => window.print());

  const toc: [string, string][] = [["sec-standing", t.rep.standing], ["sec-blockers", t.rep.blockers], ["sec-documents", t.rep.documents], ...standards.map((std): [string, string] => [`sec-${std.pack_id}`, std.standard])];
  const body = h(
    "div",
    { class: "rep-body" },
    h("header", { class: "page-head" }, h("h1", { tabindex: "-1" }, t.rep.title), h("p", {}, `${o.workspace_name} · ${t.rep.scanOf(when)}`), h("p", { class: "muted" }, standards.map((x) => x.standard).join(" · ")), h("p", { class: "muted" }, `${t.rep.notCertification}.`)),
    h("div", { class: "rep-tools" }, print),
    h(
      "nav",
      { class: "rep-toc", "aria-label": t.rep.contents },
      h("h2", {}, t.rep.contents),
      h("ol", {}, ...toc.map(([id, label]) => h("li", {}, h("a", { href: withParam({ at: id }), "data-scroll": id }, label)))),
    ),
    h(
      "section",
      {},
      h("h2", { id: "sec-standing", tabindex: "-1" }, t.rep.standing),
      h("p", {}, h("span", { class: "strong" }, t.rep.readyLine(r.ready, r.in_scope)), " ", h("span", { class: "strong" }, t.rep.readinessLine(r.score, 100)), " ", r.verdict, ". ", r.explanation),
      h(
        "table",
        { class: "table" },
        h("caption", { class: "vh" }, t.rep.standing),
        h("thead", {}, h("tr", {}, h("th", { scope: "col" }, t.tri.stateFilter), ...standards.map((std) => h("th", { scope: "col" }, std.short_name)))),
        h(
          "tbody",
          {},
          h("tr", {}, h("th", { scope: "row" }, t.rep.inScope), ...standards.map((std) => h("td", {}, String(std.in_scope)))),
          ...(standards[0]?.by_state ?? []).map((row) =>
            h("tr", {}, h("th", { scope: "row" }, stateBadge(row.state)), ...standards.map((std) => h("td", {}, String(std.by_state.find((x) => x.state === row.state)?.count ?? "")))),
          ),
        ),
      ),
      ...standards.map((std) => h("p", { class: "muted" }, `${std.short_name}: ${std.scope_note}`)),
    ),
    h("section", {}, h("h2", { id: "sec-blockers", tabindex: "-1" }, t.rep.blockers), h("ol", { class: "rep-list" }, ...o.dashboard.blockers.map((b) => h("li", {}, h("span", { class: "strong" }, b.title), ". ", b.detail, ".")))),
    h(
      "section",
      {},
      h("h2", { id: "sec-documents", tabindex: "-1" }, t.rep.documents),
      h("p", {}, t.rep.docLine(dc.seen, dc.read, dc.unreadable, dc.skipped)),
      h(
        "table",
        { class: "table" },
        h("caption", { class: "vh" }, t.rep.documents),
        h("thead", {}, h("tr", {}, h("th", { scope: "col" }, t.land.name), h("th", { scope: "col" }, t.land.source), h("th", { scope: "col" }, t.land.status))),
        h(
          "tbody",
          {},
          ...o.documents.map((d) =>
            h(
              "tr",
              {},
              h("th", { scope: "row" }, d.name, h("span", { class: "sub" }, h("span", { class: "path" }, d.path))),
              h("td", { class: "nowrap" }, t.sourceKind[ctx.ix.src.get(d.source_id)?.kind ?? ""] ?? d.source_id),
              h("td", {}, t.docStatus[d.status] ?? d.status, d.skip_reason ? ` (${t.skipReason[d.skip_reason] ?? d.skip_reason})` : ""),
            ),
          ),
        ),
      ),
      h("p", { class: "muted" }, t.rep.method),
    ),
    ...standards.map((std) => standardSection(ctx, std)),
  );

  return printFrame(ctx, body, "view-report");
}

/**
 * Wraps a printable page. A layout table, because browsers repeat <thead> and <tfoot> on every printed page
 * and keep the text clear of them; fixed-position blocks repeat too but print on top of the text.
 */
export function printFrame(ctx: Ctx, body: HTMLElement, cls: string): HTMLElement {
  const o = ctx.o;
  const when = fmtDateTime(o.scan.finished_at ?? o.scan.started_at);
  const names = o.standards.map((x) => x.short_name).join(" + ");
  const org = o.style?.display_name || o.workspace_name;
  const head = h("div", { class: "print-head" }, `${org} · ${names} · ${t.rep.scanOf(when)} · ${t.rep.notCertification}`);
  // The organisation's logo and name head the first page; its colour is the accent (styles.css, print).
  const logo = o.style?.logo_url;
  body.prepend(h("div", { class: "rep-brand" }, logo ? h("img", { class: "rep-logo", src: logo, alt: "" }) : h("span", { class: "mark", "aria-hidden": "true" }), h("span", { class: "rep-org" }, org), h("span", { class: "rep-product" }, o.display_name)));
  const foot = h("div", { class: "print-foot" }, h("p", {}, o.data_origin === "sample" ? t.sampleLead : t.syntheticLead, o.data_notice), h("p", {}, t.rep.footNoStandard));
  const cell = (tag: string, content: HTMLElement) => h(tag, {}, h("tr", {}, h("td", {}, content)));
  return h("div", { class: `view view-print ${cls}` }, h("table", { class: "rep-frame", role: "presentation" }, cell("thead", head), cell("tbody", body), cell("tfoot", foot)));
}

/** One role's questions on a sheet to print and take to the interview. */
export function sheetView(ctx: Ctx, role: string): HTMLElement | null {
  const g = ctx.o.preparation.questions_by_role.find((x) => x.role === role);
  if (!g) return null;
  const print = h("button", { type: "button", class: "button primary" }, t.rep.print);
  print.addEventListener("click", () => window.print());
  const body = h(
    "div",
    { class: "rep-body" },
    h("header", { class: "page-head" }, h("h1", { tabindex: "-1" }, t.prep.sheetTitle(g.label)), h("p", {}, ctx.o.workspace_name), h("p", { class: "muted" }, t.prep.sheetLead)),
    h("div", { class: "rep-tools" }, print),
    h(
      "ol",
      { class: "sheet" },
      ...g.questions.map((q) => {
        const r = ctx.ix.req.get(q.requirement_key);
        return h("li", {}, h("p", { class: "strong" }, q.text), h("p", { class: "muted" }, `${q.standard_short} ${q.clause}`, r ? ` · ${r.label}` : "", q.proposed_by_ai ? ` · ${t.proposedSample}` : ""), h("p", { class: "sheet-answer" }, t.prep.answer));
      }),
    ),
  );
  return printFrame(ctx, body, "view-sheet");
}
