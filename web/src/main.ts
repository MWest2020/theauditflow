// Shell: session, frame, routing and writes. Renders API responses; every number, state and order comes from /v1.
import { api } from "./client";
import { buildIndex, type Ctx, type Flash, type Index, type Overview, type Writes } from "./components";
import { h } from "./dom";
import { href, refresh, rememberView, route, type ViewPref } from "./router";
import { t } from "./strings";
import { interviewsView, landscapeView, triageView } from "./view-analysis";
import { dashboardView } from "./view-dashboard";
import { scanPanel, scanRunning, type ScanStatus } from "./view-scan";
import { contradictionView, documentView, notFound, requirementView, topicView } from "./view-records";
import { reportView, sheetView } from "./view-report";
import { logView, membersView, type AdminHooks } from "./view-admin";
import type { components } from "./api";

type Me = components["schemas"]["Me"];

const el = (id: string) => document.getElementById(id) as HTMLElement;
const main = () => el("main");

let me: Me | null = null;
let ws: string | null = null;
let overview: Overview | null = null;
let scan: ScanStatus | null = null;
let polling: number | null = null;
let index: Index | null = null;
let flash: Flash | null = null;
let editing: string | null = null;

// How the current navigation started: a link, a filter (history replace), or the browser's back/forward.
let pending: { kind: "link" | "filter"; focus?: string } | null = null;
const remembered = new Map<string, { y: number; key?: string }>();

const LEGACY: Record<string, string[]> = { landscape: ["analysis", "landscape"], triage: ["analysis", "triage"], preparation: ["analysis", "interviews"] };

// ---------- frame ----------

function navLink(label: string, path: string[], on: boolean): HTMLElement {
  return h("a", { href: href(path), "aria-current": on ? "page" : undefined }, label);
}

function frame(o: Overview | null): void {
  const r = route();
  const top = r.path[0] ?? "";
  document.body.dataset.view = r.view;
  const nav = el("nav");
  const sw = el("view-switch");
  const sub = el("subnav");
  nav.setAttribute("aria-label", t.navLabel);
  sw.setAttribute("aria-label", t.viewLabel);
  sub.setAttribute("aria-label", t.subnavLabel);
  if (!o) {
    nav.replaceChildren();
    sw.replaceChildren();
    sub.hidden = true;
    return;
  }
  const record = ["requirement", "document", "contradiction", "topic"].includes(top);
  nav.replaceChildren(
    navLink(t.nav.dashboard, ["dashboard"], top === "dashboard"),
    navLink(t.nav.analysis, ["analysis"], top === "analysis" || top === "sheet" || record),
    navLink(t.nav.report, ["report"], top === "report"),
    ...(o.capabilities.manage_members ? [navLink(t.nav.members, ["members"], top === "members")] : []),
    ...(o.capabilities.read_log ? [navLink(t.nav.log, ["log"], top === "log")] : []),
  );
  const params: Record<string, string> = {};
  r.params.forEach((v, k) => (params[k] = v));
  sw.replaceChildren(
    ...(["auditor", "director"] as ViewPref[]).map((v) => h("a", { href: href(r.path, params, v), "data-replace": "", "data-view-pref": v, "data-focus": `view:${v}`, "aria-current": r.view === v ? "true" : undefined }, t.view[v])),
  );
  sub.hidden = top !== "analysis";
  sub.replaceChildren(
    ...(["landscape", "triage", "interviews"] as const).map((k) => navLink(t.subnav[k], ["analysis", k], r.path[1] === k)),
  );
}

const WS_STORE = "workspace";

function rememberWorkspace(id: string): void {
  try {
    localStorage.setItem(WS_STORE, id);
  } catch {
    /* the first workspace is chosen next time */
  }
}

function rememberedWorkspace(): string | null {
  try {
    return localStorage.getItem(WS_STORE);
  } catch {
    return null;
  }
}

function signOutControl(): HTMLElement {
  if (me?.sign_out) return h("a", { class: "button", href: me.sign_out }, t.signOut);
  const out = h("button", { type: "button", class: "button" }, t.signOut);
  out.addEventListener("click", async () => {
    await api.DELETE("/v1/session");
    location.reload();
  });
  return out;
}

/** Workspace switcher with each workspace's role, and a small form for a new one. */
function workspaceSwitcher(): HTMLElement | null {
  if (!me) return null;
  const box = h("div", { class: "ws-switch" });
  if (me.workspaces.length) {
    const sel = h(
      "select",
      { id: "ws-select", "aria-label": t.ws.switchLabel, "data-focus": "ws:switch" },
      ...me.workspaces.map((w) => h("option", { value: w.id, selected: w.id === ws ? "" : undefined }, `${w.name} · ${t.ws.role[w.role] ?? w.role}`)),
    ) as HTMLSelectElement;
    sel.addEventListener("change", () => void switchTo(sel.value));
    box.append(h("label", { for: "ws-select", class: "vh" }, t.ws.label), sel);
  }
  if (me.can_create_workspace) {
    const toggle = h("button", { type: "button", class: "button small", "aria-expanded": "false", "aria-controls": "ws-new" }, t.ws.create);
    const form = createForm("ws-new-name");
    form.id = "ws-new";
    form.hidden = true;
    form.classList.add("ws-new-pop");
    toggle.addEventListener("click", () => {
      form.hidden = !form.hidden;
      toggle.setAttribute("aria-expanded", form.hidden ? "false" : "true");
      if (!form.hidden) form.querySelector("input")?.focus();
    });
    box.append(toggle, form);
  }
  return box;
}

function createForm(id: string): HTMLFormElement {
  const name = h("input", { type: "text", id, required: "", maxlength: "120", autocomplete: "off" }) as HTMLInputElement;
  const msg = h("p", { class: "status status-error", role: "alert" });
  const form = h(
    "form",
    { class: "editor ws-create" },
    h("label", { for: id }, t.ws.createName),
    name,
    h("div", { class: "row-actions" }, h("button", { type: "submit", class: "button primary" }, t.ws.createSave)),
    msg,
  ) as HTMLFormElement;
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    msg.textContent = "";
    const { data, error } = await api.POST("/v1/workspaces", { body: { name: name.value.trim() } });
    if (!data) {
      msg.textContent = problem(error, t.ws.createFailed);
      return;
    }
    await loadMe();
    await switchTo(data.id, t.ws.created(data.name));
  });
  return form;
}

function topActions(o: Overview | null, signedIn: boolean): void {
  const box = el("top-actions");
  box.replaceChildren();
  if (signedIn) {
    const sw = workspaceSwitcher();
    if (sw) box.append(sw);
  }
  if (o) {
    const role = o.capabilities.role;
    box.append(h("span", { class: "tag role-tag", title: t.ws.roleHint[role] ?? "" }, t.ws.yourRole(t.ws.role[role] ?? role)));
    box.append(h("a", { class: "button primary", href: o.links.export_xlsx, download: "" }, h("span", { class: "wide-only" }, t.export), h("span", { class: "narrow-only" }, t.exportShort)));
  }
  if (signedIn) box.append(signOutControl());
}

function announce(text: string): void {
  el("live").textContent = text;
}

// ---------- routing ----------

function viewFor(ctx: Ctx): HTMLElement | null {
  const [a, b] = ctx.r.path;
  if (a === "dashboard") return dashboardView(ctx);
  if (a === "analysis" && b === "landscape") return landscapeView(ctx);
  if (a === "analysis" && b === "triage") return triageView(ctx);
  if (a === "analysis" && b === "interviews") return interviewsView(ctx);
  if (a === "requirement" && b) return requirementView(ctx, b);
  if (a === "document" && b) return documentView(ctx, b);
  if (a === "contradiction" && b) return contradictionView(ctx, b);
  if (a === "topic" && b) return topicView(ctx, b);
  if (a === "report") return reportView(ctx);
  if (a === "sheet" && b) return sheetView(ctx, b);
  if (a === "members" && ctx.o.capabilities.manage_members) return membersView(ctx, hooks);
  if (a === "log" && ctx.o.capabilities.read_log) return logView(ctx, hooks);
  return null;
}

/** Redirects are history replaces, so Back never lands on them. */
function redirect(): void {
  const r = route();
  const [a, b] = r.path;
  let to: string[] | null = null;
  if (!a) to = ["dashboard"];
  else if (a === "analysis" && !b) to = ["analysis", r.view === "director" ? "landscape" : "triage"];
  else if (!b && LEGACY[a]) to = LEGACY[a] ?? null;
  if (!to && r.explicit) return;
  const params: Record<string, string> = {};
  r.params.forEach((v, k) => (params[k] = v));
  history.replaceState(null, "", to ? href(to) : href(r.path, params));
  refresh();
}

function render(): void {
  if (!overview || !index) return;
  redirect();
  const ctx: Ctx = { o: overview, ix: index, r: route(), flash, editing, write, scan, ws: ws ?? "" };
  frame(overview);
  const view = viewFor(ctx) ?? notFound();
  main().replaceChildren(view);
  const title = main().querySelector("h1")?.textContent ?? "";
  document.title = title ? `${title} · ${overview.display_name}` : overview.display_name;
}

function focusFirst(...selectors: (string | undefined)[]): void {
  for (const sel of selectors) {
    const target = sel ? document.querySelector<HTMLElement>(sel) : null;
    if (target) {
      target.focus({ preventScroll: true });
      return;
    }
  }
}

const esc = (v: string): string => CSS.escape(v);

function onRoute(): void {
  const how = pending;
  pending = null;
  refresh();
  if (!overview) return;
  flash = null;
  editing = null;
  render();
  const title = main().querySelector("h1")?.textContent ?? "";
  if (how?.kind === "filter") {
    focusFirst(how.focus ? `[data-focus="${esc(how.focus)}"]` : undefined, "h1");
    announce(t.listUpdated);
  } else if (how?.kind === "link") {
    window.scrollTo(0, 0);
    focusFirst("h1");
    announce(title);
  } else {
    const saved = remembered.get(location.hash);
    window.scrollTo(0, saved?.y ?? 0);
    const key = saved?.key ? `[data-key="${esc(saved.key)}"]` : undefined;
    focusFirst(key ? `a${key}` : undefined, key ? `${key} a` : undefined, "h1");
    announce(title);
  }
}

document.addEventListener(
  "click",
  (e) => {
    if (e.defaultPrevented || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
    const a = (e.target as Element | null)?.closest?.("a");
    if (!a) return;
    const target = a.getAttribute("href") ?? "";
    if (a.id === "skip") {
      e.preventDefault();
      main().focus();
      return;
    }
    if (!target.startsWith("#/")) return;
    const scrollTo = a.getAttribute("data-scroll");
    if (scrollTo) {
      // In-page link (report contents): the hash is the route, so scroll by hand.
      e.preventDefault();
      const section = document.getElementById(scrollTo);
      section?.scrollIntoView();
      section?.focus({ preventScroll: true });
      return;
    }
    const pref = a.getAttribute("data-view-pref");
    if (pref === "auditor" || pref === "director") rememberView(pref);
    if (a.hasAttribute("data-replace")) {
      e.preventDefault();
      if (target === location.hash) return;
      pending = { kind: "filter", focus: a.getAttribute("data-focus") ?? undefined };
      location.replace(target);
      return;
    }
    const holder = a.closest("[data-key]");
    remembered.set(location.hash, { y: window.scrollY, key: holder?.getAttribute("data-key") ?? undefined });
    pending = target === location.hash ? null : { kind: "link" };
  },
  true,
);
window.addEventListener("hashchange", onRoute);

// ---------- writes (through the generated client), then a fresh overview ----------

const wsPath = () => ({ workspace_id: ws ?? "" });

async function reload(done: Flash, focus: string | undefined): Promise<void> {
  const { data } = await api.GET("/v1/workspaces/{workspace_id}/overview", { params: { path: wsPath() } });
  if (data) {
    overview = data;
    index = buildIndex(data);
  }
  flash = data ? done : { text: t.loadFailed, error: true };
  const y = window.scrollY;
  render();
  window.scrollTo(0, y);
  focusFirst(focus ? `[data-focus="${esc(focus)}"]` : undefined, ".status");
  announce(flash.text);
}

function fail(text: string): void {
  flash = { text, error: true };
  const focus = (document.activeElement as HTMLElement | null)?.dataset?.focus;
  render();
  focusFirst(focus ? `[data-focus="${esc(focus)}"]` : undefined, ".status");
}

const activeFocus = (): string | undefined => (document.activeElement as HTMLElement | null)?.dataset?.focus;

// ---------- scans: start, then poll until the scan ends; only the panel re-renders while it runs ----------

function redrawScan(): void {
  const old = document.getElementById("scan-panel");
  if (!old || !overview || !index) return;
  const fresh = scanPanel({ o: overview, ix: index, r: route(), flash, editing, write, scan, ws: ws ?? "" });
  if (fresh) {
    const wasOpen = old.querySelector("details")?.hasAttribute("open");
    if (wasOpen) fresh.querySelector("details")?.setAttribute("open", "");
    old.replaceWith(fresh);
  }
}

function poll(id: string): void {
  if (polling !== null) window.clearTimeout(polling);
  polling = window.setTimeout(async () => {
    polling = null;
    const { data } = await api.GET("/v1/workspaces/{workspace_id}/scans/{scan_id}", { params: { path: { ...wsPath(), scan_id: id } } });
    if (data) scan = data;
    if (scanRunning(scan)) {
      redrawScan();
      poll(id);
    } else {
      await reload({ text: t.scan.finishedFlash((t.scan.state[scan?.state ?? ""] ?? "").toLowerCase()) }, "scan:start");
    }
  }, 2000);
}

async function loadScan(): Promise<void> {
  scan = null;
  if (!overview?.capabilities.scan_provider) return;
  const { data } = await api.GET("/v1/workspaces/{workspace_id}/scans/latest", { params: { path: wsPath() } });
  scan = data ?? null;
  if (scan && scanRunning(scan)) poll(scan.id);
}

const write: Writes = {
  async startScan() {
    const { data, response, error } = await api.POST("/v1/workspaces/{workspace_id}/scans", { params: { path: wsPath() } });
    if (!response.ok || !data) {
      if (response.status === 409) await loadScan();
      return fail(problem(error, t.scan.startFailed));
    }
    const got = await api.GET("/v1/workspaces/{workspace_id}/scans/{scan_id}", { params: { path: { ...wsPath(), scan_id: data.id } } });
    scan = got.data ?? null;
    flash = { text: t.scan.startedFlash };
    redrawScan();
    announce(t.scan.startedFlash);
    poll(data.id);
  },
  async decideRequirement(key, state, note, label) {
    if (!overview) return;
    const focus = activeFocus();
    const { response, error } = await api.POST("/v1/workspaces/{workspace_id}/audits/{audit_id}/requirements/{key}/decisions", {
      params: { path: { ...wsPath(), audit_id: overview.audit_id, key } },
      body: { state, note },
    });
    if (!response.ok) return fail(problem(error, t.rec.decisionFailed));
    await reload({ text: state === "proposal" ? t.rec.undone : t.rec.recorded(label) }, focus);
  },
  async decideContradiction(id, status, note, label) {
    const focus = activeFocus();
    const { response, error } = await api.POST("/v1/workspaces/{workspace_id}/contradictions/{contradiction_id}/decisions", {
      params: { path: { ...wsPath(), contradiction_id: id } },
      body: { status, note },
    });
    if (!response.ok) return fail(problem(error, t.rec.decisionFailed));
    await reload({ text: t.rec.recorded(label) }, focus);
  },
  async changeAction(id, change) {
    if (!overview) return;
    const focus = change.text === undefined ? activeFocus() : `edit:${id}`;
    const { response, error } = await api.POST("/v1/workspaces/{workspace_id}/audits/{audit_id}/actions/{action_id}/changes", {
      params: { path: { ...wsPath(), audit_id: overview.audit_id, action_id: id } },
      body: { note: "", ...change },
    });
    if (!response.ok) return fail(problem(error, t.prep.saveFailed));
    editing = null;
    await reload({ text: t.prep.saved }, focus);
  },
  editAction(id) {
    editing = id;
    flash = null;
    const y = window.scrollY;
    render();
    window.scrollTo(0, y);
    focusFirst(id ? "[data-autofocus]" : undefined, ".status");
  },
  async confirm(target, key, verdict, note) {
    if (!overview) return;
    const focus = activeFocus();
    const label = t.conf.value[verdict] ?? verdict;
    const { response, error } =
      target === "requirement"
        ? await api.POST("/v1/workspaces/{workspace_id}/audits/{audit_id}/requirements/{key}/confirmations", {
            params: { path: { ...wsPath(), audit_id: overview.audit_id, key } },
            body: { verdict, note },
          })
        : await api.POST("/v1/workspaces/{workspace_id}/contradictions/{contradiction_id}/confirmations", {
            params: { path: { ...wsPath(), contradiction_id: key } },
            body: { verdict, note },
          });
    if (!response.ok) return fail(problem(error, t.conf.failed));
    await reload({ text: t.conf.recorded(label) }, focus);
  },
  async choosePrimary(documentId) {
    const { response, error } = await api.POST("/v1/workspaces/{workspace_id}/documents/{document_id}/primary", {
      params: { path: { ...wsPath(), document_id: documentId } },
      body: { note: "" },
    });
    if (!response.ok) return fail(problem(error, t.primary.failed));
    await reload({ text: t.primary.saved }, undefined);
  },
  fail,
  done(text) {
    flash = { text };
    announce(text);
  },
};

const hooks: AdminHooks = {
  async workspacesChanged() {
    await loadMe();
    topActions(overview, true);
    const { data } = await api.GET("/v1/workspaces/{workspace_id}/overview", { params: { path: wsPath() } });
    if (data) {
      overview = data;
      index = buildIndex(data);
      topActions(overview, true);
      frame(overview);
    }
  },
  announce,
};

function problem(error: unknown, fallback: string): string {
  const detail = (error as { detail?: unknown } | undefined)?.detail;
  return typeof detail === "string" && detail ? `${fallback} ${detail}` : fallback;
}

// ---------- session ----------

function loginForm(): HTMLElement {
  const input = h("input", { type: "password", id: "pw", name: "password", autocomplete: "current-password", required: "" }) as HTMLInputElement;
  const msg = h("p", { class: "status status-error", role: "alert" });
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

function card(...children: (HTMLElement | null)[]): HTMLElement {
  return h("div", { class: "login card" }, ...children);
}

async function loadMe(): Promise<{ status: number; code?: string; detail?: string }> {
  const { data, error, response } = await api.GET("/v1/me");
  me = data ?? null;
  const err = error as { code?: string; detail?: string } | undefined;
  return { status: response.status, code: err?.code, detail: err?.detail };
}

/** Open a workspace: its overview and scan state. */
async function switchTo(id: string, note?: string): Promise<void> {
  ws = id;
  rememberWorkspace(id);
  if (polling !== null) window.clearTimeout(polling);
  polling = null;
  overview = null;
  index = null;
  scan = null;
  flash = null;
  editing = null;
  const { data } = await api.GET("/v1/workspaces/{workspace_id}/overview", { params: { path: wsPath() } });
  if (!data) {
    topActions(null, true);
    const again = h("button", { type: "button", class: "button" }, t.tryAgain);
    again.addEventListener("click", () => void start());
    main().replaceChildren(card(h("p", { class: "status status-error", role: "alert" }, t.loadFailed), again));
    return;
  }
  overview = data;
  index = buildIndex(data);
  el("banner").replaceChildren(
    h("span", { class: "banner-long" }, h("strong", {}, data.data_origin === "sample" ? t.sampleLead : t.syntheticLead), data.data_notice),
    h("span", { class: "banner-short" }, data.data_origin === "sample" ? t.bannerShort : `${t.syntheticLead}${data.data_notice}`),
  );
  topActions(data, true);
  await loadScan();
  refresh();
  render();
  const name = me?.workspaces.find((w) => w.id === id)?.name ?? data.workspace_name;
  const text = note ?? t.ws.switched(name);
  if (note) flash = { text };
  if (text) announce(text);
  if (note === undefined) document.getElementById("ws-select")?.focus();
}

async function start(): Promise<void> {
  const got = await loadMe();
  if (got.status === 401 && got.code === "not_allowed") {
    frame(null);
    topActions(null, false);
    main().replaceChildren(card(h("h1", {}, t.noAccessTitle), h("p", {}, t.noAccess(got.detail ?? "")), h("a", { class: "button", href: "/oauth2/sign_out" }, t.signOut)));
    return;
  }
  if (got.status === 401) {
    frame(null);
    topActions(null, false);
    // The password form is for local development; behind the login proxy, sign in there again.
    const again = h("p", {}, h("a", { class: "button", href: "/oauth2/start" }, t.signInOidc), " ", h("span", { class: "muted" }, t.signInOidcIntro));
    main().replaceChildren(loginForm(), again);
    return;
  }
  if (!me) {
    const again = h("button", { type: "button", class: "button" }, t.tryAgain);
    again.addEventListener("click", () => void start());
    main().replaceChildren(card(h("p", { class: "status status-error", role: "alert" }, t.loadFailed), again));
    return;
  }
  if (!me.workspaces.length) {
    frame(null);
    topActions(null, true);
    main().replaceChildren(card(h("h1", { tabindex: "-1" }, t.ws.none), h("p", {}, me.can_create_workspace ? t.ws.noneLead : t.ws.noneAsk), me.can_create_workspace ? createForm("ws-first-name") : null));
    return;
  }
  const remembered = rememberedWorkspace();
  const pick = me.workspaces.find((w) => w.id === remembered) ?? me.workspaces[0];
  if (pick) await switchTo(pick.id, "");
}

history.scrollRestoration = "manual";
void start();
