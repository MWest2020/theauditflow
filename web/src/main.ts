// Renders API responses. No business logic: every number, state and order comes from /v1.
import { api, type Action, type Contradiction, type Overview, type Quote, type Requirement, type Topic } from "./client";
import { t } from "./strings";

type Child = Node | string | null | undefined | false;

function h(tag: string, attrs: Record<string, string> = {}, ...children: Child[]): HTMLElement {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) el.setAttribute(k, v);
  for (const c of children) {
    if (c === null || c === undefined || c === false) continue;
    el.append(typeof c === "string" ? document.createTextNode(c) : c);
  }
  return el;
}

const main = () => document.getElementById("main") as HTMLElement;

function badge(kind: "state" | "prio" | "type", value: string, label: string): HTMLElement {
  return h("span", { class: `badge ${kind}-${value}` }, label);
}

function quoteBlock(q: Quote): HTMLElement {
  return h(
    "figure",
    { class: "quote" },
    h("blockquote", { lang: "nl" }, q.text),
    h("figcaption", {}, h("span", { class: "doc" }, q.document_name), " · ", h("span", { class: "anchor" }, q.anchor)),
  );
}

function details(summary: Child, ...body: Child[]): HTMLElement {
  return h("details", {}, h("summary", {}, summary), h("div", { class: "details-body" }, ...body));
}

// ---------- Landscape ----------

function sourcesCard(o: Overview): HTMLElement {
  return h(
    "section",
    { class: "card", "aria-labelledby": "h-sources" },
    h("h3", { id: "h-sources" }, t.sources),
    h(
      "ul",
      { class: "sources" },
      ...o.sources.map((s) =>
        h(
          "li",
          {},
          h("div", { class: "src-head" }, h("span", { class: `kind kind-${s.kind}` }, s.kind === "drive" ? "Google Drive" : "Nextcloud"), h("span", { class: s.can_write ? "warn" : "ok" }, s.can_write ? t.canWrite : t.readOnly)),
          h("div", { class: "src-label" }, s.label),
          h(
            "dl",
            { class: "counts" },
            h("div", {}, h("dt", {}, t.seen), h("dd", {}, String(s.seen))),
            h("div", {}, h("dt", {}, t.read), h("dd", {}, String(s.read))),
            h("div", {}, h("dt", {}, t.skipped), h("dd", {}, String(s.skipped))),
          ),
          s.skipped_by_reason.length
            ? h("p", { class: "muted small" }, s.skipped_by_reason.map((r) => `${r.count} ${t.skipReason[r.reason] ?? r.reason}`).join(", "))
            : null,
        ),
      ),
    ),
  );
}

function duplicatesCard(o: Overview): HTMLElement {
  const name = new Map(o.documents.map((d) => [d.id, d.name]));
  const src = new Map(o.documents.map((d) => [d.id, d.source_id === "drive" ? "Drive" : "Nextcloud"]));
  return h(
    "section",
    { class: "card", "aria-labelledby": "h-dups" },
    h("h3", { id: "h-dups" }, t.duplicates),
    h(
      "ul",
      { class: "plain" },
      ...o.duplicate_groups.map((g) =>
        h(
          "li",
          {},
          h("p", { class: "small strong" }, g.kind === "exact" ? t.exact : t.version),
          h(
            "ul",
            { class: "plain members" },
            ...g.document_ids.map((id) =>
              h("li", {}, `${name.get(id) ?? id} `, h("span", { class: "muted" }, `(${src.get(id)})`), id === g.primary_document_id ? h("span", { class: "tag" }, t.primary) : null),
            ),
          ),
          g.differences.length ? h("ul", { class: "diffs" }, ...g.differences.map((d) => h("li", {}, d))) : null,
        ),
      ),
    ),
  );
}

function topicCard(topic: Topic, o: Overview): HTMLElement {
  const name = new Map(o.documents.map((d) => [d.id, d.name]));
  return h(
    "article",
    { class: "topic" },
    h(
      "header",
      {},
      h("h4", {}, topic.label),
      topic.open_contradictions ? h("span", { class: "badge contra" }, `${topic.open_contradictions} contradiction${topic.open_contradictions > 1 ? "s" : ""}`) : null,
    ),
    h("p", { class: "docs small muted" }, topic.document_ids.map((d) => name.get(d) ?? d).join(" · ")),
    h(
      "ul",
      { class: "statements" },
      ...topic.statements.map((st) => h("li", {}, h("p", {}, st.text), details(`${t.showQuotes} (${st.quotes.length})`, ...st.quotes.map(quoteBlock)))),
    ),
  );
}

function landscapePanel(o: Overview): HTMLElement {
  return h(
    "div",
    { class: "panel-grid" },
    h(
      "div",
      { class: "side" },
      sourcesCard(o),
      duplicatesCard(o),
      h(
        "section",
        { class: "card", "aria-labelledby": "h-silent" },
        h("h3", { id: "h-silent" }, t.silent),
        h("p", { class: "small muted" }, t.silentHint),
        h("ul", { class: "chips" }, ...o.landscape.silent_topics.map((s) => h("li", {}, s.label))),
      ),
    ),
    h(
      "section",
      { class: "mainc", "aria-labelledby": "h-topics" },
      h("h3", { id: "h-topics" }, `${t.topics} (${o.landscape.topics.length})`),
      h("div", { class: "topics" }, ...o.landscape.topics.map((tp) => topicCard(tp, o))),
    ),
  );
}

// ---------- Triage ----------

function contradictionCard(c: Contradiction): HTMLElement {
  return h(
    "article",
    { class: "contradiction" },
    h("header", {}, h("h4", {}, `${c.id} · ${c.topic_label}`), badge("prio", c.priority, t.priority[c.priority] ?? c.priority)),
    h("p", {}, c.explanation),
    h("div", { class: "pair" }, quoteBlock(c.a), h("span", { class: "versus", "aria-hidden": "true" }, "≠"), quoteBlock(c.b)),
    c.requirement_keys.length ? h("p", { class: "small muted" }, `Affects ${c.requirement_keys.join(", ")}`) : null,
  );
}

function requirementRow(r: Requirement): HTMLElement {
  return h(
    "li",
    { class: "req" },
    h(
      "details",
      {},
      h(
        "summary",
        {},
        h("span", { class: "clause" }, r.clause),
        h("span", { class: "label" }, r.label),
        h("span", { class: "badges" }, badge("state", r.effective_state, t.state[r.effective_state] ?? r.effective_state), badge("prio", r.priority, t.priority[r.priority] ?? r.priority)),
      ),
      h(
        "div",
        { class: "details-body" },
        h("p", { class: "small" }, h("span", { class: "muted" }, `${t.question}: `), r.question),
        r.documented_information_required ? h("p", { class: "small muted" }, t.docInfo) : null,
        h("p", {}, h("span", { class: "muted" }, `${t.rationale}: `), r.rationale),
        h("p", { class: "small muted" }, `${t.priority[r.priority]} priority: ${r.priority_reason}. ${t.basis[r.basis] ?? ""}.`),
        r.quotes.length ? h("div", { class: "quotes" }, ...r.quotes.map(quoteBlock)) : h("p", { class: "small muted" }, t.noQuote),
        r.basis === "absence" ? h("p", { class: "small muted" }, t.searched(r.searched_documents, r.unreadable_documents)) : null,
        r.contradiction_ids.length ? h("p", { class: "small" }, `${t.linked}: ${r.contradiction_ids.join(", ")}`) : null,
      ),
    ),
  );
}

function triagePanel(o: Overview): HTMLElement {
  const counts = o.triage.by_state.filter((s) => s.count > 0);
  return h(
    "div",
    { class: "stack" },
    h(
      "section",
      { "aria-labelledby": "h-contra" },
      h("h3", { id: "h-contra" }, `${t.contradictions} (${o.contradictions.length})`),
      h("p", { class: "small muted" }, t.contradictionHint),
      h("div", { class: "contradictions" }, ...o.contradictions.map(contradictionCard)),
    ),
    h(
      "section",
      { "aria-labelledby": "h-reqs" },
      h("h3", { id: "h-reqs" }, `${t.requirements} (${o.triage.requirements.length})`),
      h("p", { class: "small muted" }, `${o.standards.map((x) => `${x.standard}: ${x.scope_note}`).join(" · ")}. Highest priority first.`),
      h("ul", { class: "chips states" }, ...counts.map((s) => h("li", {}, badge("state", s.state, t.state[s.state] ?? s.state), ` ${s.count}`))),
      h("ul", { class: "reqs" }, ...o.triage.requirements.map(requirementRow)),
    ),
  );
}

// ---------- Preparation ----------

function actionRow(a: Action): HTMLElement {
  return h(
    "li",
    { class: "action" },
    h("div", { class: "a-head" }, badge("prio", a.priority, t.priority[a.priority] ?? a.priority), h("span", { class: "a-type" }, t.actionType[a.type] ?? a.type), h("span", { class: "a-src muted small" }, a.source_type === "requirement" ? a.source_key : a.source_type === "contradiction" ? `Contradiction ${a.source_key}` : `Document ${a.source_key}`)),
    h("p", {}, a.text),
    h("p", { class: "small muted" }, a.priority_reason, a.proposed_by_ai ? ` · ${t.sampleAnswer}` : ""),
  );
}

function preparationPanel(o: Overview): HTMLElement {
  const p = o.preparation;
  return h(
    "div",
    { class: "stack" },
    h(
      "section",
      { class: "card readiness", "aria-labelledby": "h-ready" },
      h("div", {}, h("h3", { id: "h-ready" }, t.readiness), h("p", { class: "big" }, p.readiness.summary), h("p", { class: "small muted" }, `${p.readiness.ai_proposals} still a proposal`)),
      h("div", {}, h("p", { class: "small strong" }, t.openActions), h("ul", { class: "chips" }, ...p.readiness.open_actions.map((x) => h("li", {}, badge("prio", x.priority, t.priority[x.priority] ?? x.priority), ` ${x.count}`)))),
    ),
    h(
      "div",
      { class: "panel-grid" },
      h(
        "section",
        { class: "mainc", "aria-labelledby": "h-actions" },
        h("h3", { id: "h-actions" }, `${t.actions} (${p.actions.length})`),
        h("p", { class: "small muted" }, "Highest priority first. Texts marked as sample answer are proposals until you accept or edit them."),
        h("ol", { class: "actions" }, ...p.actions.map(actionRow)),
      ),
      h(
        "div",
        { class: "side" },
        h(
          "section",
          { class: "card", "aria-labelledby": "h-questions" },
          h("h3", { id: "h-questions" }, t.questions),
          ...p.questions_by_role.map((g) =>
            h("div", { class: "role" }, h("h4", {}, `${g.label} (${g.questions.length})`), h("ul", { class: "qs" }, ...g.questions.map((q) => h("li", {}, q.text, " ", h("span", { class: "muted small" }, q.clause))))),
          ),
        ),
        h(
          "section",
          { class: "card", "aria-labelledby": "h-await" },
          h("h3", { id: "h-await" }, t.awaiting),
          h("p", { class: "small muted" }, `${p.awaiting_decision.length} items: ${p.awaiting_decision.join(", ")}`),
        ),
      ),
    ),
  );
}

// ---------- Shell: summary, tabs, login ----------

const TABS = ["landscape", "triage", "preparation"] as const;
type Tab = (typeof TABS)[number];

function summary(o: Overview): HTMLElement {
  const r = o.preparation.readiness;
  const high = r.open_actions.find((x) => x.priority === "high")?.count ?? 0;
  return h(
    "section",
    { class: "summary", "aria-label": "Summary" },
    h("div", {}, h("p", { class: "eyebrow" }, o.workspace_name), h("h1", {}, "Audit preparation"), h("p", { class: "small muted" }, o.standards.map((x) => `${x.standard} · ${x.scope_note}`).join(" | "))),
    h(
      "dl",
      { class: "stats" },
      h("div", {}, h("dt", {}, "Documents read"), h("dd", {}, String(o.sources.reduce((n, s) => n + s.read, 0)))),
      h("div", {}, h("dt", {}, "Contradictions"), h("dd", {}, String(o.contradictions.length))),
      h("div", {}, h("dt", {}, "Decided"), h("dd", {}, `${r.decided}/${r.requirements_total}`)),
      h("div", {}, h("dt", {}, "High-priority actions"), h("dd", {}, String(high))),
    ),
  );
}

function tabs(o: Overview, initial: Tab): HTMLElement {
  const counts: Record<Tab, string> = {
    landscape: String(o.landscape.topics.length),
    triage: String(o.triage.requirements.length),
    preparation: String(o.preparation.actions.length),
  };
  const panels: Record<Tab, () => HTMLElement> = { landscape: () => landscapePanel(o), triage: () => triagePanel(o), preparation: () => preparationPanel(o) };
  const list = h("div", { class: "tabs", role: "tablist", "aria-label": "Parts" });
  const wrap = h("div", {}, list);
  const buttons = new Map<Tab, HTMLElement>();
  const sections = new Map<Tab, HTMLElement>();
  const select = (tab: Tab, focus: boolean) => {
    for (const k of TABS) {
      const on = k === tab;
      const b = buttons.get(k);
      const p = sections.get(k);
      if (!b || !p) continue;
      b.setAttribute("aria-selected", String(on));
      b.setAttribute("tabindex", on ? "0" : "-1");
      p.hidden = !on;
    }
    if (focus) buttons.get(tab)?.focus();
    history.replaceState(null, "", `#${tab}`);
  };
  for (const k of TABS) {
    const b = h("button", { type: "button", role: "tab", id: `tab-${k}`, "aria-controls": `panel-${k}` }, h("span", { class: "tab-title" }, t.tabs[k], h("span", { class: "count" }, counts[k])), h("span", { class: "tab-hint" }, t.tabHints[k]));
    b.addEventListener("click", () => select(k, false));
    b.addEventListener("keydown", (e) => {
      const i = TABS.indexOf(k);
      let n: number | null = null;
      if (e.key === "ArrowRight") n = (i + 1) % TABS.length;
      if (e.key === "ArrowLeft") n = (i + TABS.length - 1) % TABS.length;
      if (e.key === "Home") n = 0;
      if (e.key === "End") n = TABS.length - 1;
      const next = n === null ? undefined : TABS[n];
      if (next) {
        e.preventDefault();
        select(next, true);
      }
    });
    buttons.set(k, b);
    list.append(b);
    const p = h("div", { role: "tabpanel", id: `panel-${k}`, "aria-labelledby": `tab-${k}`, tabindex: "0", class: "panel" }, panels[k]());
    sections.set(k, p);
    wrap.append(p);
  }
  select(initial, false);
  return wrap;
}

function topActions(o: Overview | null, signedIn: boolean): void {
  const box = document.getElementById("top-actions");
  if (!box) return;
  box.replaceChildren();
  if (o) box.append(h("a", { class: "button primary", href: o.links.export_xlsx, download: "" }, t.export));
  if (signedIn && o?.links.sign_out) {
    box.append(h("a", { class: "button", href: o.links.sign_out }, t.signOut));
  } else if (signedIn) {
    const out = h("button", { type: "button", class: "button" }, t.signOut);
    out.addEventListener("click", async () => {
      await api.DELETE("/v1/session");
      location.reload();
    });
    box.append(out);
  }
}

function loginForm(): HTMLElement {
  const input = h("input", { type: "password", id: "pw", name: "password", autocomplete: "current-password", required: "" }) as HTMLInputElement;
  const msg = h("p", { class: "error", role: "alert" });
  const form = h(
    "form",
    { class: "login card" },
    h("h1", {}, t.signIn),
    h("p", { class: "muted" }, t.signInIntro),
    h("label", { for: "pw" }, t.password),
    input,
    h("button", { type: "submit", class: "button primary" }, t.signIn),
    msg,
  );
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    msg.textContent = "";
    const { response } = await api.POST("/v1/session", { body: { password: input.value } });
    if (response.ok) return void start();
    msg.textContent = response.status === 429 ? t.tooMany : t.wrongPassword;
    input.select();
  });
  queueMicrotask(() => input.focus());
  return form;
}

async function start(): Promise<void> {
  const { data, error, response } = await api.GET("/v1/overview");
  if (response.status === 401 && error?.code === "not_allowed") {
    topActions(null, false);
    main().replaceChildren(
      h("div", { class: "login card" }, h("h1", {}, t.noAccessTitle), h("p", {}, t.noAccess(error.detail ?? "")), h("a", { class: "button", href: "/oauth2/sign_out" }, t.signOut)),
    );
    return;
  }
  if (response.status === 401) {
    topActions(null, false);
    main().replaceChildren(loginForm());
    return;
  }
  if (!data) {
    main().replaceChildren(h("p", { class: "error" }, t.loadFailed));
    return;
  }
  const banner = document.getElementById("banner");
  if (banner) banner.replaceChildren(h("strong", {}, data.data_origin === "sample" ? "Sample data · Voorbeelddata. " : "Synthetic data only. "), data.data_notice);
  topActions(data, true);
  const fromHash = location.hash.slice(1) as Tab;
  main().replaceChildren(summary(data), tabs(data, TABS.includes(fromHash) ? fromHash : "landscape"));
}

void start();
