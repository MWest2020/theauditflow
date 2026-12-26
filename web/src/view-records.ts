// Level 3: one requirement, document, contradiction or topic, with the evidence.
import { awaitingNav, conCard, conLinkItem, conPair, crumbs, fmtDate, fmtDateTime, history, prio, quote, reqLinkItem, section, stateBadge, status, stdTag, tag, type Action, type Ctx, type Overview } from "./components";
import { h, icon, vh, type Child } from "./dom";
import { href } from "./router";
import { t } from "./strings";
import { actionControls, duplicateGroup } from "./view-analysis";
import { modelView } from "./view-masking";

const dash = (): string => href(["dashboard"]);

export function notFound(): HTMLElement {
  return h("div", { class: "view" }, h("header", { class: "page-head" }, h("h1", { tabindex: "-1" }, t.notFoundTitle), h("p", {}, t.notFound), h("p", {}, h("a", { href: dash() }, t.toDashboard))));
}

function noteField(id: string): HTMLInputElement {
  // The hint next to the field says when this target needs a note.
  return h("input", { type: "text", id, name: "note", autocomplete: "off", "aria-describedby": `${id}-hint` }) as HTMLInputElement;
}

function actionItem(ctx: Ctx, a: Action | undefined): HTMLElement | null {
  if (!a) return null;
  return h(
    "div",
    { class: "linked-action", "data-key": a.id },
    h("p", {}, prio(a.priority), " ", h("span", { class: "strong" }, t.actionType[a.type] ?? a.type), h("span", { class: "muted" }, ` · ${t.actionStatus[a.status] ?? a.status}`)),
    h("p", {}, a.text),
    h("p", { class: "sub" }, h("a", { href: href(["analysis", "interviews"], { list: "actions" }) }, t.dash.allActions)),
    ctx.editing === a.id ? null : actionControls(ctx, a),
  );
}

// ---------- Auditor confirmation ----------

type Confirmation = Overview["triage"]["requirements"][number]["confirmation"];
const CONF_TONE: Record<string, string> = { none: "muted", confirmed: "ok", disputed: "warn", outdated: "warn" };

/** The auditor's verdict on the current decision; with the confirm right, a form to confirm or dispute. */
function confirmationCard(ctx: Ctx, target: "requirement" | "contradiction", key: string, c: Confirmation): HTMLElement {
  const st = c.state;
  const line = h("p", {}, h("span", { class: `pill pill-${CONF_TONE[st] ?? "muted"}`, "data-confirmation": st }, st === "confirmed" ? icon("check") : st === "none" ? null : icon("warn"), t.conf.state[st] ?? st));
  let form: HTMLElement | null = null;
  if (ctx.o.capabilities.confirm) {
    const id = `conf-note-${target}`;
    const note = h("input", { type: "text", id, name: "note", autocomplete: "off", "aria-describedby": `${id}-hint` }) as HTMLInputElement;
    const error = h("p", { class: "status status-error", role: "alert" });
    const confirm = h("button", { type: "submit", class: "button primary", "data-focus": "conf:confirmed" }, t.conf.confirm);
    const dispute = h("button", { type: "button", class: "button", "data-focus": "conf:disputed" }, t.conf.dispute);
    dispute.addEventListener("click", () => {
      if (!note.value.trim()) {
        error.textContent = t.conf.noteMissing;
        note.focus();
        return;
      }
      ctx.write.confirm(target, key, "disputed", note.value.trim());
    });
    form = h(
      "form",
      { class: "decide" },
      h("p", { class: "muted" }, t.conf.lead),
      h("label", { for: id }, t.conf.note),
      note,
      h("p", { class: "sub", id: `${id}-hint` }, t.conf.noteHint),
      error,
      h("div", { class: "row-actions" }, confirm, dispute),
      ctx.o.capabilities.record_decisions ? null : status(ctx.flash),
    );
    form.addEventListener("submit", (e) => {
      e.preventDefault();
      ctx.write.confirm(target, key, "confirmed", note.value.trim());
    });
  }
  const log = c.records.length
    ? h(
        "details",
        { class: "log" },
        h("summary", {}, t.conf.history),
        h(
          "ul",
          { class: "history" },
          ...c.records.map((d) => h("li", {}, h("span", { class: "strong" }, t.conf.value[d.value ?? ""] ?? d.value ?? ""), d.note ? ` · ${d.note}` : null, h("span", { class: "sub" }, t.rec.historyRow(d.actor, fmtDateTime(d.at))))),
        ),
      )
    : null;
  return h("section", { class: "card" }, h("h2", {}, t.conf.title), line, form, log);
}

/** The decision card: the form when the role may decide; the history for everyone. */
function decisionCard(form: HTMLElement | null, past: HTMLElement | null): HTMLElement | null {
  if (!form && !past) return null;
  return h("section", { class: "card" }, h("h2", {}, t.rec.decision), form, past);
}

// ---------- Requirement ----------

function radios(name: string, options: [string, string, boolean][], checked: string): { box: HTMLElement; value: () => string } {
  const inputs = options.map(([value]) => h("input", { type: "radio", name, value, id: `${name}-${value}`, checked: value === checked ? "" : undefined, "data-focus": `${name}:${value}` }) as HTMLInputElement);
  const box = h(
    "fieldset",
    { class: "choices" },
    h("legend", { class: "vh" }, t.rec.decision),
    ...options.map(([value, label, mark], i) => h("label", { class: "choice", for: `${name}-${value}`, "data-state": value }, inputs[i], icon(value), h("span", {}, label), mark ? h("span", { class: "choice-mark" }, t.proposedMark) : null)),
  );
  return { box, value: () => inputs.find((x) => x.checked)?.value ?? "" };
}

function decisionForm(ctx: Ctx, key: string, proposed: string, effective: string, decided: boolean): HTMLElement | null {
  if (!ctx.o.capabilities.record_decisions) return null;
  const note = noteField("note");
  const error = h("p", { class: "status status-error", role: "alert" });
  const states = ["conform", "minor", "major", "unclear_interview", "not_applicable"] as const;
  const group = radios("state", states.map((st) => [st, t.state[st] ?? st, st === proposed]), decided ? effective : proposed);
  const undo = h("button", { type: "button", class: "button", "data-focus": "decide:proposal" }, t.rec.backToProposal);
  undo.addEventListener("click", () => ctx.write.decideRequirement(key, "proposal", note.value.trim(), ""));
  const form = h(
    "form",
    { class: "decide" },
    h("p", { class: "muted" }, t.rec.decisionLead),
    group.box,
    h("label", { for: "note" }, t.rec.note),
    note,
    h("p", { class: "sub", id: "note-hint" }, t.rec.noteHint),
    error,
    h("div", { class: "row-actions" }, h("button", { type: "submit", class: "button primary", "data-focus": "decide:save" }, t.rec.saveDecision), decided ? undo : null),
    status(ctx.flash),
    ctx.o.capabilities.decisions_kept === "memory" ? h("p", { class: "sub" }, t.rec.keptMemory) : null,
  );
  form.addEventListener("submit", (e) => {
    e.preventDefault();
    const st = states.find((x) => x === group.value());
    if (!st) return;
    if (st === "not_applicable" && !note.value.trim()) {
      error.textContent = t.rec.noteMissing;
      note.focus();
      return;
    }
    ctx.write.decideRequirement(key, st, note.value.trim(), t.state[st] ?? st);
  });
  return form;
}

export function requirementView(ctx: Ctx, key: string): HTMLElement {
  const r = ctx.ix.req.get(key);
  if (!r) return notFound();
  const std = ctx.ix.std.get(r.pack_id);
  const questions = ctx.ix.questions.get(r.key) ?? [];
  const action = r.action_id ? ctx.ix.action.get(r.action_id) : undefined;
  // A requirement already listed as the same subject is not repeated under shared documents.
  const shares = r.shares_documents_with.filter((k) => !r.related_keys.includes(k));

  const main = h(
    "div",
    { class: "rec-main card" },
    section(
      t.rec.state,
      "rec-sec",
      h("p", { class: "state-line" }, stateBadge(r.effective_state), h("span", { class: "muted" }, r.decided ? t.rec.decidedBy : t.rec.notDecided)),
      r.decided && r.evidence_changed ? h("p", { class: "pill pill-warn", "data-evidence-changed": "true" }, icon("warn"), t.conf.evidenceChanged) : null,
      r.decided && r.evidence_changed ? h("p", { class: "sub" }, t.conf.evidenceChangedHint) : null,
      h("p", {}, prio(r.priority, { word: true }), h("span", { class: "muted" }, `: ${r.priority_reason}`)),
    ),
    r.question_hidden
      ? section(t.rec.questionOwn, "rec-sec", h("p", { class: "hint", "data-text-hidden": "true" }, t.rec.questionHidden))
      : section(r.pack_id.startsWith("own-") ? t.rec.questionOwn : t.rec.question, "rec-sec", h("p", {}, r.question)),
    section(t.rec.why, "rec-sec", h("p", {}, r.rationale)),
    section(
      `${t.rec.evidence} · ${(t.basis[r.basis] ?? r.basis).toLowerCase()}`,
      "rec-sec",
      ...(r.quotes.length ? r.quotes.map((q) => quote(ctx, q)) : [h("p", {}, t.rec.noQuote)]),
      ...r.contradiction_ids.flatMap((id) => {
        const c = ctx.ix.con.get(id);
        return c ? [conPair(ctx, c)] : [];
      }),
      r.basis === "absence"
        ? h("p", { class: "muted" }, t.rec.searched(r.searched_documents, r.unreadable_documents), " ", r.unreadable_documents ? h("a", { href: href(["analysis", "landscape"], { list: "documents", status: "unreadable" }) }, t.rec.seeUnreadable) : null)
        : null,
      h("p", { class: "aid" }, t.rec.findingAid),
      ctx.o.data_origin === "scan" ? modelView(ctx, r.key) : null,
    ),
  );

  const form = decisionForm(ctx, r.key, r.proposed_state, r.effective_state, r.decided);
  const side = h(
    "div",
    { class: "rec-side" },
    decisionCard(form, history(r.decisions, (v) => (v === null ? t.rec.cleared : (t.state[v] ?? v)))),
    confirmationCard(ctx, "requirement", r.key, r.confirmation),
    h(
      "section",
      { class: "card" },
      h("h2", {}, t.rec.linked),
      r.contradiction_ids.length ? h("h3", {}, t.rec.contradictions) : null,
      r.contradiction_ids.length ? h("ul", { class: "links" }, ...r.contradiction_ids.map((id) => conLinkItem(ctx, id))) : null,
      action ? h("h3", {}, t.rec.actions) : null,
      actionItem(ctx, action),
      questions.length ? h("h3", {}, t.rec.questions) : null,
      questions.length ? h("ul", { class: "questions" }, ...questions.map((q) => h("li", {}, h("span", {}, q.text), h("span", { class: "sub" }, q.roleLabel)))) : null,
      r.related_keys.length ? h("h3", {}, t.rec.related) : null,
      r.related_keys.length ? h("ul", { class: "links" }, ...r.related_keys.map((k) => reqLinkItem(ctx, k))) : null,
      shares.length ? h("h3", {}, t.rec.shares) : null,
      shares.length ? h("ul", { class: "links" }, ...shares.map((k) => reqLinkItem(ctx, k))) : null,
    ),
  );

  return h(
    "div",
    { class: "view view-record" },
    crumbs([t.nav.dashboard, dash()], [`${t.tri.title} · ${std?.short_name ?? r.standard_short}`, href(["analysis", "triage"], { list: "requirements", standard: r.pack_id })], [r.clause, null]),
    h(
      "header",
      { class: "page-head" },
      h("h1", { tabindex: "-1" }, h("span", { class: "clause" }, r.clause), " ", r.label),
      h("p", { class: "sub" }, h("span", {}, stdTag(ctx, r.pack_id), " ", std?.standard ?? r.standard_short), h("span", {}, r.theme), r.documented_information_required ? h("span", {}, t.rec.docInfo) : null),
    ),
    awaitingNav(ctx, r.key),
    h("div", { class: "rec-grid" }, main, side),
  );
}

// ---------- Document ----------

function useLink(ctx: Ctx, use: { kind: string; key: string }): Child {
  if (use.kind === "requirement") {
    const r = ctx.ix.req.get(use.key);
    return h("a", { href: href(["requirement", use.key]) }, r ? `${r.standard_short} ${r.clause}` : use.key);
  }
  if (use.kind === "contradiction") return h("a", { href: href(["contradiction", use.key]) }, `${t.rec.contradiction} ${use.key}`);
  return h("a", { href: href(["topic", use.key]) }, `${t.rec.topic}: ${ctx.ix.topic.get(use.key)?.label ?? use.key}`);
}

/** A consultant may make another member of a duplicate group its primary; it applies at the next scan. */
function primaryChoice(ctx: Ctx, id: string, groupId: string | null): HTMLElement | null {
  const g = groupId ? ctx.ix.group.get(groupId) : undefined;
  if (!g || g.primary_document_id === id) return null;
  if (g.chosen_primary_document_id === id) return h("p", { class: "pill pill-ok", "data-primary-chosen": "true" }, icon("check"), t.primary.chosen);
  if (!ctx.o.capabilities.choose_primary) return null;
  const b = h("button", { type: "button", class: "button small", "data-focus": `primary:${id}` }, t.primary.use);
  b.addEventListener("click", () => ctx.write.choosePrimary(id));
  return h("div", { class: "row-actions" }, b, status(ctx.flash));
}

export function documentView(ctx: Ctx, id: string): HTMLElement {
  const d = ctx.ix.doc.get(id);
  if (!d) return notFound();
  const src = ctx.ix.src.get(d.source_id);
  const kind = t.sourceKind[src?.kind ?? ""] ?? d.source_id;
  const row = (label: string, ...value: Child[]) => h("div", {}, h("dt", {}, label), h("dd", {}, ...value));

  const details = h(
    "section",
    { class: "card" },
    h("h2", {}, t.rec.details),
    h(
      "dl",
      { class: "meta" },
      row(t.land.source, kind, h("span", { class: "sub" }, d.source_label), src && !src.can_write ? h("span", { class: "pill pill-ok" }, icon("lock"), t.dash.readOnly) : null),
      row(t.rec.path, h("span", { class: "path" }, d.path)),
      row(t.land.status, t.docStatus[d.status] ?? d.status, d.skip_reason ? ` (${t.skipReason[d.skip_reason] ?? d.skip_reason})` : null),
      row(t.land.modified, fmtDate(d.modified), d.review_due ? " " : null, d.review_due ? h("span", { class: "tag tag-quiet" }, t.rec.reviewDue) : null, d.review_due ? h("span", { class: "sub" }, t.rec.reviewDueHint) : null),
      d.author ? row(t.land.author, d.author) : null,
      row(t.rec.type, t.land.mediaType[d.media_type] ?? d.media_type),
      d.text_sha256 ? row(t.rec.hash, h("code", { class: "hash", title: d.text_sha256 }, d.text_sha256.slice(0, 12), "…"), vh(t.rec.hashFull(d.text_sha256))) : null,
    ),
    h("p", { class: "aid" }, t.rec.docEvidence(d.path)),
    d.duplicate_group ? h("h3", {}, t.rec.versions) : null,
    d.duplicate_group ? duplicateGroup(ctx, d.duplicate_group) : null,
    primaryChoice(ctx, d.id, d.duplicate_group),
  );

  const quotes = h(
    "section",
    { class: "card" },
    h("h2", {}, t.rec.quotesFrom),
    d.status !== "read" ? h("p", {}, t.rec.unreadable(t.skipReason[d.skip_reason ?? ""] ?? d.skip_reason ?? d.status)) : null,
    d.status === "read" && !d.quotes.length ? h("p", { class: "muted" }, t.rec.noQuotes) : null,
    ...d.quotes.map((q) =>
      h(
        "div",
        { class: "doc-quote" },
        quote(ctx, { document_id: d.id, anchor: q.anchor, text: q.text }, "anchor"),
        q.used_by.length ? h("p", { class: "sub" }, `${t.rec.usedBy}: `, ...q.used_by.map((u) => h("span", {}, useLink(ctx, u)))) : null,
      ),
    ),
  );

  const cited = h(
    "section",
    { class: "card" },
    h("h2", {}, t.rec.citedBy),
    d.cited_by.length ? null : h("p", { class: "muted" }, t.rec.notCited),
    ...ctx.o.standards.flatMap((std) => {
      const keys = d.cited_by.filter((k) => ctx.ix.req.get(k)?.pack_id === std.pack_id);
      return keys.length ? [h("h3", {}, std.standard), h("ul", { class: "links" }, ...keys.map((k) => reqLinkItem(ctx, k)))] : [];
    }),
    d.contradiction_ids.length ? h("h3", {}, t.rec.contradictions) : null,
    d.contradiction_ids.length ? h("ul", { class: "links" }, ...d.contradiction_ids.map((c) => conLinkItem(ctx, c))) : null,
    d.topic_keys.length ? h("h3", {}, t.rec.topics) : null,
    d.topic_keys.length ? h("ul", { class: "links" }, ...d.topic_keys.map((k) => h("li", { class: "link-item" }, h("a", { href: href(["topic", k]) }, ctx.ix.topic.get(k)?.label ?? k)))) : null,
  );

  return h(
    "div",
    { class: "view view-record" },
    crumbs([t.nav.dashboard, dash()], [`${t.land.title} · ${t.land.lists.documents}`, href(["analysis", "landscape"], { list: "documents" })], [d.name, null]),
    h(
      "header",
      { class: "page-head" },
      h("h1", { tabindex: "-1" }, d.name),
      h("p", { class: "sub" }, h("span", {}, t.docStatus[d.status] ?? d.status), h("span", {}, kind), h("span", {}, t.land.mediaType[d.media_type] ?? d.media_type)),
    ),
    h("div", { class: "rec-grid rec-grid-doc" }, h("div", { class: "rec-side" }, details, cited), h("div", { class: "rec-main" }, quotes)),
  );
}

// ---------- Contradiction ----------

export function contradictionView(ctx: Ctx, id: string): HTMLElement {
  const c = ctx.ix.con.get(id);
  if (!c) return notFound();
  const action = ctx.ix.action.get(c.action_id);
  let form: HTMLElement | null = null;
  if (ctx.o.capabilities.record_decisions) {
    const note = noteField("note");
    const error = h("p", { class: "status status-error", role: "alert" });
    const options = ["confirmed", "dismissed", "open"] as const;
    const group = radios("status", options.map((x) => [x, t.conStatus[x] ?? x, false]), c.status);
    form = h(
      "form",
      { class: "decide" },
      h("p", { class: "muted" }, t.rec.conDecisionLead),
      group.box,
      h("label", { for: "note" }, t.rec.note),
      note,
      h("p", { class: "sub", id: "note-hint" }, t.rec.noteHintCon),
      error,
      h("div", { class: "row-actions" }, h("button", { type: "submit", class: "button primary", "data-focus": "decide:save" }, t.rec.saveDecision)),
      status(ctx.flash),
      ctx.o.capabilities.decisions_kept === "memory" ? h("p", { class: "sub" }, t.rec.keptMemory) : null,
    );
    form.addEventListener("submit", (e) => {
      e.preventDefault();
      const st = options.find((x) => x === group.value());
      if (!st) return;
      if (st === "dismissed" && !note.value.trim()) {
        error.textContent = t.rec.noteMissing;
        note.focus();
        return;
      }
      ctx.write.decideContradiction(c.id, st, note.value.trim(), t.conStatus[st] ?? st);
    });
  }
  return h(
    "div",
    { class: "view view-record" },
    crumbs([t.nav.dashboard, dash()], [`${t.tri.title} · ${t.tri.lists.contradictions}`, href(["analysis", "triage"], { list: "contradictions" })], [c.id, null]),
    h("header", { class: "page-head" }, h("h1", { tabindex: "-1" }, `${c.id} · ${c.topic_label}`), h("p", { class: "sub" }, h("span", {}, t.conStatus[c.status] ?? c.status), h("span", {}, prio(c.priority, { word: true })), h("span", {}, c.priority_reason)), awaitingNav(ctx, c.id)),
    h(
      "div",
      { class: "rec-grid" },
      h("div", { class: "rec-main" }, conCard(ctx, c, false), h("p", { class: "aid" }, t.rec.findingAid)),
      h(
        "div",
        { class: "rec-side" },
        decisionCard(form, history(c.decisions, (v) => (v === null ? t.rec.cleared : (t.conStatus[v] ?? v)))),
        confirmationCard(ctx, "contradiction", c.id, c.confirmation),
        h(
          "section",
          { class: "card" },
          h("h2", {}, t.rec.linked),
          h("h3", {}, t.rec.topic),
          // "Other subjects" (claims that fit no topic) has no topic page: the label without a link.
          h("ul", { class: "links" }, h("li", { class: "link-item" }, ctx.ix.topic.has(c.topic_key) ? h("a", { href: href(["topic", c.topic_key]) }, c.topic_label) : c.topic_label)),
          c.requirement_keys.length ? h("h3", {}, t.rec.affected) : null,
          c.requirement_keys.length ? h("ul", { class: "links" }, ...c.requirement_keys.map((k) => reqLinkItem(ctx, k))) : null,
          action ? h("h3", {}, t.rec.actions) : null,
          actionItem(ctx, action),
        ),
      ),
    ),
  );
}

// ---------- Topic ----------

export function topicView(ctx: Ctx, key: string): HTMLElement {
  const tp = ctx.ix.topic.get(key);
  if (!tp) return notFound();
  const cons = ctx.o.contradictions.filter((c) => c.topic_key === tp.key);
  return h(
    "div",
    { class: "view view-record" },
    crumbs([t.nav.dashboard, dash()], [`${t.land.title} · ${t.land.lists.topics}`, href(["analysis", "landscape"], { list: "topics" })], [tp.label, null]),
    h("header", { class: "page-head" }, h("h1", { tabindex: "-1" }, tp.label)),
    h(
      "div",
      { class: "rec-grid" },
      h(
        "div",
        { class: "rec-main card" },
        h("h2", {}, t.rec.statements),
        tp.statements.length ? null : h("p", { class: "muted" }, t.rec.noStatements),
        ...tp.statements.map((st) => h("div", { class: "statement" }, h("p", { class: "strong" }, st.text), ...st.quotes.map((q) => quote(ctx, q)))),
        h("p", { class: "aid" }, t.rec.findingAid),
      ),
      h(
        "div",
        { class: "rec-side" },
        h(
          "section",
          { class: "card" },
          h("h2", {}, t.rec.linked),
          h("h3", {}, t.rec.documents),
          h("ul", { class: "links" }, ...tp.document_ids.map((d) => h("li", { class: "link-item" }, h("a", { href: href(["document", d]) }, ctx.ix.doc.get(d)?.name ?? d)))),
          cons.length ? h("h3", {}, t.rec.contradictions) : null,
          cons.length ? h("ul", { class: "links" }, ...cons.map((c) => conLinkItem(ctx, c.id))) : null,
        ),
      ),
    ),
  );
}


