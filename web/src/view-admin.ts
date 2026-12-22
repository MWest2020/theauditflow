// Workspace administration: members and roles (owner), and the audit log (owner, auditor).
// Both load their own data from /v1 when opened; the API decides who may see them.
import type { components } from "./api";
import { api } from "./client";
import { crumbs, fmtDateTime, status, type Ctx, type Flash } from "./components";
import { h } from "./dom";
import { href } from "./router";
import { t } from "./strings";

type Member = components["schemas"]["MemberInfo"];
type Event = components["schemas"]["Event"];
type RoleName = Member["role"];
const ROLES: RoleName[] = ["owner", "consultant", "auditor", "viewer"];

export type AdminHooks = { workspacesChanged(): Promise<void>; announce(text: string): void };

const problemCode = (error: unknown): string => String((error as { code?: unknown } | undefined)?.code ?? "");

function roleSelect(id: string, label: string, value: RoleName): HTMLSelectElement {
  const sel = h("select", { id, "aria-label": label }, ...ROLES.map((r) => h("option", { value: r, selected: r === value ? "" : undefined }, t.ws.role[r] ?? r))) as HTMLSelectElement;
  return sel;
}

function page(title: string, lead: string, ...body: (HTMLElement | null)[]): HTMLElement {
  return h(
    "div",
    { class: "view view-admin" },
    crumbs([t.nav.dashboard, href(["dashboard"])], [title, null]),
    h("header", { class: "page-head" }, h("h1", { tabindex: "-1" }, title), h("p", { class: "muted" }, lead)),
    ...body,
  );
}

// ---------- members ----------

export function membersView(ctx: Ctx, hooks: AdminHooks): HTMLElement {
  const ws = ctx.ws;
  const list = h("div", { class: "table-wrap" }, h("p", { class: "loading" }, t.loading));
  const flashBox = h("div", {});
  let flash: Flash | null = null;
  const setFlash = (f: Flash | null): void => {
    flash = f;
    flashBox.replaceChildren(status(flash));
    if (f) hooks.announce(f.text);
  };

  const fail = (error: unknown, fallback: string): void => setFlash({ text: problemCode(error) === "last_owner" ? t.members.lastOwner : fallback, error: true });

  async function load(focus?: string): Promise<void> {
    const { data } = await api.GET("/v1/workspaces/{workspace_id}/members", { params: { path: { workspace_id: ws } } });
    if (!data) {
      list.replaceChildren(h("p", { class: "status status-error", role: "alert" }, t.members.loadFailed));
      return;
    }
    list.replaceChildren(table(data));
    if (focus) document.querySelector<HTMLElement>(`[data-focus="${CSS.escape(focus)}"]`)?.focus();
  }

  function table(members: Member[]): HTMLElement {
    return h(
      "table",
      { class: "table" },
      h("caption", { class: "vh" }, t.members.title),
      h("thead", {}, h("tr", {}, h("th", { scope: "col" }, t.members.email), h("th", { scope: "col" }, t.members.name), h("th", { scope: "col" }, t.members.role), h("th", { scope: "col" }, t.members.signedIn), h("th", { scope: "col" }, h("span", { class: "vh" }, t.members.remove)))),
      h(
        "tbody",
        {},
        ...members.map((m) => {
          const sel = roleSelect(`role-${m.user_id}`, t.members.roleLabel(m.email), m.role);
          sel.dataset.focus = `role:${m.user_id}`;
          sel.addEventListener("change", async () => {
            const role = sel.value as RoleName;
            const { response, error } = await api.PATCH("/v1/workspaces/{workspace_id}/members/{user_id}", { params: { path: { workspace_id: ws, user_id: m.user_id } }, body: { role } });
            if (!response.ok) {
              sel.value = m.role;
              return fail(error, t.members.failed);
            }
            setFlash({ text: t.members.changed(m.email) });
            await hooks.workspacesChanged();
            await load(`role:${m.user_id}`);
          });
          const remove = h("button", { type: "button", class: "button small", "aria-label": t.members.removeLabel(m.email), "data-focus": `remove:${m.user_id}` }, t.members.remove);
          remove.addEventListener("click", async () => {
            const { response, error } = await api.DELETE("/v1/workspaces/{workspace_id}/members/{user_id}", { params: { path: { workspace_id: ws, user_id: m.user_id } } });
            if (!response.ok) return fail(error, t.members.failed);
            setFlash({ text: t.members.removed(m.email) });
            await hooks.workspacesChanged();
            await load();
          });
          return h(
            "tr",
            { "data-key": m.user_id },
            h("td", {}, m.email),
            h("td", {}, m.name),
            h("td", {}, sel),
            h("td", { class: "muted" }, m.signed_in ? t.members.yes : t.members.notYet),
            h("td", {}, remove),
          );
        }),
      ),
    );
  }

  // Add by e-mail address: the person gets access at their first sign-in with that (verified) address.
  const email = h("input", { type: "email", id: "member-email", required: "", autocomplete: "off" }) as HTMLInputElement;
  const role = roleSelect("member-role", t.members.addRole, "viewer");
  const add = h(
    "form",
    { class: "editor admin-form" },
    h("h2", {}, t.members.add),
    h("label", { for: "member-email" }, t.members.addEmail),
    email,
    h("label", { for: "member-role" }, t.members.addRole),
    role,
    h("div", { class: "row-actions" }, h("button", { type: "submit", class: "button primary", "data-focus": "member:add" }, t.members.addSave)),
  );
  add.addEventListener("submit", async (e) => {
    e.preventDefault();
    const { response, error } = await api.POST("/v1/workspaces/{workspace_id}/members", { params: { path: { workspace_id: ws } }, body: { email: email.value.trim(), role: role.value as RoleName } });
    if (!response.ok) return fail(error, t.members.failed);
    setFlash({ text: t.members.added(email.value.trim()) });
    email.value = "";
    await load();
    email.focus();
  });

  // Rename the workspace.
  const name = h("input", { type: "text", id: "ws-name", required: "", maxlength: "120", value: ctx.o.workspace_name }) as HTMLInputElement;
  const rename = h(
    "form",
    { class: "editor admin-form" },
    h("label", { for: "ws-name" }, t.members.rename),
    name,
    h("div", { class: "row-actions" }, h("button", { type: "submit", class: "button", "data-focus": "ws:rename" }, t.members.renameSave)),
  );
  rename.addEventListener("submit", async (e) => {
    e.preventDefault();
    const { response, error } = await api.PATCH("/v1/workspaces/{workspace_id}", { params: { path: { workspace_id: ws } }, body: { name: name.value.trim() } });
    if (!response.ok) return fail(error, t.members.failed);
    setFlash({ text: t.members.renamed });
    await hooks.workspacesChanged();
  });

  void load();
  return page(t.members.title, t.members.lead, flashBox, h("section", { class: "card" }, list), h("section", { class: "card" }, add), h("section", { class: "card" }, rename));
}

// ---------- audit log ----------

export function logView(ctx: Ctx, hooks: AdminHooks): HTMLElement {
  const ws = ctx.ws;
  const action = h("input", { type: "text", id: "log-action", autocomplete: "off", placeholder: "decision.state" }) as HTMLInputElement;
  const actor = h("input", { type: "text", id: "log-actor", autocomplete: "off" }) as HTMLInputElement;
  const body = h("tbody", {});
  const tableBox = h(
    "div",
    { class: "table-wrap" },
    h(
      "table",
      { class: "table" },
      h("caption", { class: "vh" }, t.log.title),
      h("thead", {}, h("tr", {}, h("th", { scope: "col" }, t.log.at), h("th", { scope: "col" }, t.log.actor), h("th", { scope: "col" }, t.log.action), h("th", { scope: "col" }, t.log.object), h("th", { scope: "col" }, t.log.outcome))),
      body,
    ),
  );
  const note = h("div", {});
  const older = h("button", { type: "button", class: "button", hidden: "", "data-focus": "log:older" }, t.log.older);
  let before: number | null = null;

  const row = (e: Event): HTMLElement =>
    h(
      "tr",
      { "data-key": String(e.id) },
      h("td", {}, h("time", { datetime: e.at }, fmtDateTime(e.at))),
      h("td", {}, e.actor),
      h("td", {}, h("code", {}, e.action)),
      h("td", {}, `${e.object_type} `, h("span", { class: "sub" }, e.object_id)),
      h("td", {}, h("span", { class: `pill pill-${e.outcome === "ok" ? "ok" : "warn"}` }, t.log.outcomeLabel[e.outcome] ?? e.outcome)),
    );

  async function load(more: boolean): Promise<void> {
    const query: { action?: string; actor?: string; before?: number; limit: number } = { limit: 50 };
    if (action.value.trim()) query.action = action.value.trim();
    if (actor.value.trim()) query.actor = actor.value.trim();
    if (more && before !== null) query.before = before;
    const { data } = await api.GET("/v1/workspaces/{workspace_id}/events", { params: { path: { workspace_id: ws }, query } });
    if (!data) {
      note.replaceChildren(h("p", { class: "status status-error", role: "alert" }, t.log.loadFailed));
      return;
    }
    if (!more) body.replaceChildren();
    body.append(...data.events.map(row));
    before = data.next_before ?? null;
    older.hidden = before === null;
    note.replaceChildren(body.children.length ? "" : h("p", { class: "empty" }, t.log.none));
    tableBox.hidden = !body.children.length;
    hooks.announce(t.listUpdated);
  }

  const clear = h("button", { type: "button", class: "button" }, t.log.clear);
  clear.addEventListener("click", () => {
    action.value = "";
    actor.value = "";
    void load(false);
  });
  const filters = h(
    "form",
    { class: "filters log-filters" },
    h("div", {}, h("label", { for: "log-action" }, t.log.filterAction), action),
    h("div", {}, h("label", { for: "log-actor" }, t.log.filterActor), actor),
    h("div", { class: "row-actions" }, h("button", { type: "submit", class: "button primary" }, t.log.apply), clear),
  );
  filters.addEventListener("submit", (e) => {
    e.preventDefault();
    void load(false);
  });
  older.addEventListener("click", () => void load(true));

  void load(false);
  return page(t.log.title, t.log.lead, h("section", { class: "card" }, filters, note, tableBox, h("div", { class: "row-actions" }, older)));
}
