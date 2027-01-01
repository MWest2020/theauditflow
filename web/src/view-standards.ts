// Standards and the audit scope: load your own standard (bring your own standard), check and edit the
// requirements read from it, activate it, and choose what the next scan covers. Data comes from /v1;
// the API decides who may change what (owner and consultant: Perm.PLAN).
import type { components } from "./api";
import { api } from "./client";
import { crumbs, fmtDateTime, status, type Ctx, type Flash } from "./components";
import { h, icon } from "./dom";
import { href } from "./router";
import { t } from "./strings";

type S = components["schemas"];
export type StandardsHooks = { scopeChanged(): Promise<void>; announce(text: string): void; go(path: string[]): void };

const MAX = 5 * 1024 * 1024;
const detail = (error: unknown): string => String((error as { detail?: unknown } | undefined)?.detail ?? "");
// Notes from the import, shown once on the review page that follows the upload.
let importNotes: { id: string; notes: string[] } | null = null;

function page(ctx: Ctx, title: string, lead: string, crumb: [string, string | null][], ...body: (HTMLElement | null)[]): HTMLElement {
  return h(
    "div",
    { class: "view view-standards" },
    crumbs([t.nav.overview, href(["overview"])], ...crumb),
    h("header", { class: "page-head" }, h("p", { class: "eyebrow" }, t.std.eyebrow), h("h1", { tabindex: "-1" }, title), h("p", { class: "muted" }, lead)),
    ...body,
  );
}

export function standardsView(ctx: Ctx, hooks: StandardsHooks): HTMLElement {
  const ws = ctx.ws;
  const can = ctx.o.capabilities.plan_audit;
  const flashBox = h("div", {}, status(ctx.flash));
  const setFlash = (f: Flash): void => {
    flashBox.replaceChildren(status(f));
    hooks.announce(f.text);
  };
  const ownBox = h("div", {}, h("p", { class: "loading" }, t.loading));
  const starterBox = h("div", {}, h("p", { class: "loading" }, t.loading));
  const checks = new Map<string, { box: HTMLInputElement; partial: string[] | null }>();

  async function load(): Promise<void> {
    const [{ data: list }, { data: scope }] = await Promise.all([
      api.GET("/v1/workspaces/{workspace_id}/standards", { params: { path: { workspace_id: ws } } }),
      api.GET("/v1/workspaces/{workspace_id}/scope", { params: { path: { workspace_id: ws } } }),
    ]);
    if (!list || !scope) {
      ownBox.replaceChildren(h("p", { class: "status status-error", role: "alert" }, t.loadFailed));
      return;
    }
    const inScope = new Map(scope.items.map((e) => [e.pack, e]));
    checks.clear();
    const scopeBox = (id: string, total: number, disabled: boolean): HTMLElement => {
      const e = inScope.get(id);
      const box = h("input", { type: "checkbox", id: `scope-${id}`, checked: e ? "" : undefined, disabled: disabled || !can ? "" : undefined }) as HTMLInputElement;
      const partial = e && e.clauses.length < total ? e.clauses : null;
      checks.set(id, { box, partial });
      return h("label", { class: "check-inline", for: `scope-${id}` }, box, partial ? t.std.scopePartial(partial.length, total) : t.std.inScope);
    };
    ownBox.replaceChildren(
      list.own.length
        ? h(
            "div",
            { class: "table-wrap" },
            h(
              "table",
              { class: "table" },
              h("caption", { class: "vh" }, t.std.own),
              h("thead", {}, h("tr", {}, h("th", { scope: "col" }, t.std.name.replace(" (optional)", "")), h("th", { scope: "col" }, "Status"), h("th", { scope: "col" }, t.std.inScope), h("th", { scope: "col" }, ""))),
              h(
                "tbody",
                {},
                ...list.own.map((st) =>
                  h(
                    "tr",
                    { "data-key": st.id },
                    h("td", {}, h("strong", {}, st.name), h("p", { class: "sub" }, `${st.short_name} · ${t.std.counts(st.requirements_included, st.requirements_total)} · ${st.source_name} · ${fmtDateTime(st.updated_at)}`)),
                    h("td", {}, h("span", { class: `pill pill-${st.status === "active" ? "ok" : "warn"}` }, t.std.status[st.status] ?? st.status)),
                    h("td", {}, scopeBox(st.id, st.requirements_included, st.status !== "active")),
                    h("td", {}, h("a", { class: "button small", href: href(["standards", st.id]) }, t.std.review)),
                  ),
                ),
              ),
            ),
          )
        : h("p", { class: "muted" }, t.std.ownEmpty),
    );
    starterBox.replaceChildren(
      h(
        "ul",
        { class: "stack" },
        ...list.starter.map((p) => h("li", { "data-key": p.id }, h("strong", {}, p.standard), " ", h("span", { class: "sub" }, `${p.requirements_total} requirements`), h("div", {}, scopeBox(p.id, p.requirements_total, false)))),
      ),
    );
  }

  const saveScope = h("button", { type: "button", class: "button primary", "data-focus": "std:scope" }, t.std.saveScope);
  saveScope.addEventListener("click", async () => {
    const items = [...checks.entries()].filter(([, c]) => c.box.checked).map(([pack, c]) => ({ pack, clauses: c.partial }));
    if (!items.length) {
      setFlash({ text: t.std.scopeFailed, error: true });
      return;
    }
    const { response, error } = await api.PUT("/v1/workspaces/{workspace_id}/scope", { params: { path: { workspace_id: ws } }, body: { items } });
    if (!response.ok) {
      setFlash({ text: `${t.std.scopeFailed} ${detail(error)}`.trim(), error: true });
      return;
    }
    setFlash({ text: t.std.scopeSaved });
    await hooks.scopeChanged();
    await load();
  });

  // ---- upload ----
  let uploadCard: HTMLElement | null = null;
  if (can) {
    const file = h("input", { type: "file", id: "std-file", accept: ".pdf,.docx,.xlsx,.md,.markdown,.txt" }) as HTMLInputElement;
    const name = h("input", { type: "text", id: "std-name", maxlength: "120", "aria-describedby": "std-name-hint" }) as HTMLInputElement;
    const err = h("p", { class: "field-error", role: "alert" });
    const send = h("button", { type: "submit", class: "button primary" }, icon("upload"), t.std.send) as HTMLButtonElement;
    const form = h(
      "form",
      { class: "stack" },
      h("div", { class: "field" }, h("label", { for: "std-file" }, t.std.file), file),
      h("div", { class: "field" }, h("label", { for: "std-name" }, t.std.name), h("span", { class: "hint", id: "std-name-hint" }, t.std.nameHint), name),
      err,
      h("div", { class: "form-actions" }, send),
    );
    form.addEventListener("submit", (e) => {
      e.preventDefault();
      const f = file.files?.[0];
      err.textContent = "";
      if (!f) return;
      if (f.size > MAX) {
        err.textContent = `${t.std.failed} ${f.name}: more than 5 MB.`;
        return;
      }
      send.disabled = true;
      send.textContent = t.std.reading;
      const reader = new FileReader();
      reader.addEventListener("load", async () => {
        const data = String(reader.result ?? "").split(",", 2)[1] ?? "";
        const { data: got, response, error } = await api.POST("/v1/workspaces/{workspace_id}/standards", {
          params: { path: { workspace_id: ws } },
          body: { file_name: f.name, content_type: f.type, data_base64: data, name: name.value.trim() },
        });
        send.disabled = false;
        send.replaceChildren(icon("upload") ?? "", t.std.send);
        if (!response.ok || !got) {
          err.textContent = `${t.std.failed} ${detail(error)}`.trim();
          return;
        }
        importNotes = { id: got.id, notes: got.notes };
        hooks.go(["standards", got.id]);
      });
      reader.readAsDataURL(f);
    });
    uploadCard = h("section", { class: "card" }, h("h2", {}, t.std.upload), h("p", { class: "muted" }, t.std.uploadLead), form);
  }

  // ---- who reads the full text of our own standards: the owner's choice (their licence) ----
  const owner = ctx.o.capabilities.manage_members;
  const accessBox = h("div", {}, h("p", { class: "loading" }, t.loading));
  async function loadAccess(): Promise<void> {
    const { data } = await api.GET("/v1/workspaces/{workspace_id}/norm-text-access", { params: { path: { workspace_id: ws } } });
    if (!data) {
      accessBox.replaceChildren(h("p", { class: "status status-error", role: "alert" }, t.loadFailed));
      return;
    }
    if (!owner) {
      accessBox.replaceChildren(h("p", { class: "hint" }, t.std.textAccessNow(data.readers === "all_members")));
      return;
    }
    const all = h("input", { type: "checkbox", id: "std-text-all", checked: data.readers === "all_members" ? "" : undefined }) as HTMLInputElement;
    const save = h("button", { type: "button", class: "button" }, t.std.textAccessSave);
    save.addEventListener("click", async () => {
      const { response, error } = await api.PUT("/v1/workspaces/{workspace_id}/norm-text-access", {
        params: { path: { workspace_id: ws } },
        body: { readers: all.checked ? "all_members" : "editors" },
      });
      setFlash(response.ok ? { text: t.std.textAccessSaved } : { text: `${t.std.textAccessFailed} ${detail(error)}`.trim(), error: true });
    });
    accessBox.replaceChildren(
      h("p", { class: "muted" }, t.std.textAccessLead),
      h("label", { class: "check-inline", for: "std-text-all" }, all, t.std.textAccessAll),
      h("div", { class: "form-actions" }, save),
    );
  }

  void load();
  void loadAccess();
  return page(
    ctx,
    t.std.title,
    t.std.lead,
    [[t.std.title, null]],
    flashBox,
    can ? null : h("p", { class: "hint" }, t.std.readOnly),
    uploadCard,
    h("section", { class: "card" }, h("h2", {}, t.std.own), ownBox),
    h("section", { class: "card" }, h("h2", {}, t.std.textAccess), accessBox),
    h("section", { class: "card" }, h("h2", {}, t.std.starter), h("p", { class: "muted" }, t.std.starterLead), h("p", { class: "hint" }, t.std.ownQuestionsPlanned), starterBox),
    can ? h("div", { class: "form-actions" }, saveScope) : null,
  );
}

export function standardReviewView(ctx: Ctx, id: string, hooks: StandardsHooks): HTMLElement {
  const ws = ctx.ws;
  const can = ctx.o.capabilities.plan_audit;
  const owner = ctx.o.capabilities.manage_members; // the licence statement is the owner's
  const flashBox = h("div", {});
  const setFlash = (f: Flash): void => {
    flashBox.replaceChildren(status(f));
    hooks.announce(f.text);
  };
  const body = h("div", { class: "stack" }, h("p", { class: "loading" }, t.loading));
  const notes = importNotes && importNotes.id === id ? importNotes.notes : [];
  importNotes = null;

  async function load(): Promise<void> {
    const { data } = await api.GET("/v1/workspaces/{workspace_id}/standards/{standard_id}", { params: { path: { workspace_id: ws, standard_id: id } } });
    if (!data) {
      body.replaceChildren(h("p", { class: "status status-error", role: "alert" }, t.loadFailed));
      return;
    }
    render(data);
  }

  function render(st: S["OwnStandardDetail"]): void {
    const dis = can ? undefined : "";
    const title = view.querySelector("h1");
    if (title) title.textContent = t.std.reviewTitle(st.name);
    const name = h("input", { type: "text", id: "rv-name", maxlength: "120", value: st.name, disabled: dis }) as HTMLInputElement;
    const short = h("input", { type: "text", id: "rv-short", maxlength: "20", value: st.short_name, disabled: dis, "aria-describedby": "rv-short-hint" }) as HTMLInputElement;
    const rows = st.requirements.map((r, i) => {
      const on = h("input", { type: "checkbox", "aria-label": `${t.std.colOn} ${r.clause}`, checked: r.included ? "" : undefined, disabled: dis }) as HTMLInputElement;
      const clause = h("input", { type: "text", maxlength: "24", value: r.clause, "aria-label": `${t.std.colClause} ${i + 1}`, disabled: dis }) as HTMLInputElement;
      const theme = h("input", { type: "text", maxlength: "60", value: r.theme, "aria-label": `${t.std.colTheme} ${r.clause}`, disabled: dis }) as HTMLInputElement;
      const label = h("input", { type: "text", maxlength: "80", value: r.label, "aria-label": `${t.std.colLabel} ${r.clause}`, disabled: dis }) as HTMLInputElement;
      const text = h("textarea", { maxlength: "4000", rows: "3", "aria-label": `${t.std.colText} ${r.clause}`, disabled: dis }) as HTMLTextAreaElement;
      text.value = r.text;
      const textCell = st.text_hidden ? h("span", { class: "sub" }, "—") : text;
      const doc = h("input", { type: "checkbox", "aria-label": `${t.std.colDoc} ${r.clause}`, checked: r.documented_information_required ? "" : undefined, disabled: dis }) as HTMLInputElement;
      const tr = h("tr", { "data-key": r.clause }, h("td", {}, on), h("td", {}, clause), h("td", {}, theme), h("td", {}, label), h("td", {}, textCell), h("td", {}, doc));
      return { tr, read: (): S["OwnRequirementItem"] => ({ clause: clause.value.trim(), theme: theme.value.trim(), label: label.value.trim(), text: text.value.trim(), documented_information_required: doc.checked, included: on.checked }) };
    });
    const table = h(
      "div",
      { class: "table-wrap" },
      h(
        "table",
        { class: "table std-review" },
        h("caption", { class: "vh" }, t.std.reviewTitle(st.name)),
        h("thead", {}, h("tr", {}, ...[t.std.colOn, t.std.colClause, t.std.colTheme, t.std.colLabel, t.std.colText, t.std.colDoc].map((c) => h("th", { scope: "col" }, c)))),
        h("tbody", {}, ...rows.map((r) => r.tr)),
      ),
    );
    const save = h("button", { type: "button", class: "button primary" }, t.std.save);
    save.addEventListener("click", async () => {
      const { data, response, error } = await api.PUT("/v1/workspaces/{workspace_id}/standards/{standard_id}", {
        params: { path: { workspace_id: ws, standard_id: id } },
        body: { name: name.value.trim(), short_name: short.value.trim(), revision: st.revision, requirements: rows.map((r) => r.read()) },
      });
      if (!response.ok || !data) {
        setFlash({ text: `${t.std.saveFailed} ${detail(error)}`.trim(), error: true });
        return;
      }
      setFlash({ text: t.std.saved });
      render(data);
      await hooks.scopeChanged();
    });
    const licence = h("input", { type: "checkbox", id: "rv-licence", checked: st.licence_confirmed_by ? "" : undefined, disabled: dis }) as HTMLInputElement;
    const activate = h("button", { type: "button", class: "button" }, t.std.activate);
    activate.addEventListener("click", async () => {
      const { data, response, error } = await api.POST("/v1/workspaces/{workspace_id}/standards/{standard_id}/activation", {
        params: { path: { workspace_id: ws, standard_id: id } },
        body: { licence_confirmed: licence.checked, revision: st.revision },
      });
      if (!response.ok || !data) {
        setFlash({ text: `${t.std.activateFailed} ${detail(error)}`.trim(), error: true });
        return;
      }
      setFlash({ text: t.std.activated });
      render(data);
    });
    const remove = h("button", { type: "button", class: "button" }, t.std.remove);
    remove.addEventListener("click", async () => {
      if (!window.confirm(t.std.confirmRemove)) return;
      const { response } = await api.DELETE("/v1/workspaces/{workspace_id}/standards/{standard_id}", { params: { path: { workspace_id: ws, standard_id: id } } });
      if (!response.ok) {
        setFlash({ text: t.std.saveFailed, error: true });
        return;
      }
      await hooks.scopeChanged();
      hooks.go(["standards"]);
    });
    body.replaceChildren(
      notes.length ? h("section", { class: "card" }, h("h2", {}, t.std.notes), h("ul", {}, ...notes.map((n) => h("li", {}, n)))) : h("span", {}),
      h(
        "section",
        { class: "card" },
        h("p", {}, h("span", { class: `pill pill-${st.status === "active" ? "ok" : "warn"}` }, t.std.status[st.status] ?? st.status), " ", h("span", { class: "sub" }, `${t.std.counts(st.requirements_included, st.requirements_total)} · revision ${st.revision} · ${st.source_name}`)),
        h("div", { class: "field" }, h("label", { for: "rv-name" }, t.std.name.replace(" (optional)", "")), name),
        h("div", { class: "field" }, h("label", { for: "rv-short" }, t.std.shortName), h("span", { class: "hint", id: "rv-short-hint" }, t.std.shortNameHint), short),
      ),
      st.text_hidden ? h("p", { class: "hint", "data-text-hidden": "true" }, t.std.textHidden) : h("span", {}),
      table,
      can
        ? h(
            "section",
            { class: "card" },
            h("div", { class: "form-actions" }, save),
            st.status === "draft" && owner ? h("label", { class: "check-inline", for: "rv-licence" }, licence, t.std.licence) : null,
            st.status === "draft" && owner ? h("div", { class: "form-actions" }, activate) : null,
            st.status === "draft" && !owner ? h("p", { class: "hint" }, t.std.ownerActivates) : null,
            st.status === "active" ? h("p", { class: "hint" }, `${t.std.licence} (${st.licence_confirmed_by ?? ""}, ${fmtDateTime(st.licence_confirmed_at)})`) : null,
            h("div", { class: "form-actions" }, remove),
          )
        : h("p", { class: "hint" }, t.std.readOnly),
    );
  }

  const view = page(ctx, t.std.reviewTitle(id), t.std.reviewLead, [[t.std.title, href(["standards"])], [t.std.review, null]], flashBox, body, h("p", {}, h("a", { href: href(["standards"]) }, t.std.back)));
  void load();
  return view;
}
