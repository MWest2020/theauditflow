// Shell: session, frame, routing and writes. Renders API responses; every number, state and order comes from /v1.
import { api } from "./client";
import { buildIndex, type Ctx, type Flash, type Index, type Overview, type Writes } from "./components";
import { h } from "./dom";
import { href, refresh, rememberView, route, type ViewPref } from "./router";
import { t } from "./strings";
import { interviewsView, landscapeView, triageView } from "./view-analysis";
import { dashboardView } from "./view-dashboard";
import { runningNote, scanPanel, scanRunning, type ScanChapters, type ScanStatus } from "./view-scan";
import { contradictionView, documentView, notFound, requirementView, topicView } from "./view-records";
import { reportView, sheetView } from "./view-report";
import { logView, membersView, type AdminHooks } from "./view-admin";
import { auditView, type AuditHooks } from "./view-audit";
import { overviewView } from "./view-overview";
import { firstRun } from "./view-sources";
import { standardReviewView, standardsView, type StandardsHooks } from "./view-standards";
import { maskingView } from "./view-masking";
import { styleView, type StyleHooks } from "./view-style";
import { icon } from "./dom";
import type { components } from "./api";

type Me = components["schemas"]["Me"];

const el = (id: string) => document.getElementById(id) as HTMLElement;
const main = () => el("main");

let me: Me | null = null;
let ws: string | null = null;
let overview: Overview | null = null;
let scan: ScanStatus | null = null;
let chapters: ScanChapters | null = null;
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
    navLink(t.nav.overview, ["overview"], top === "overview"),
    navLink(t.nav.dashboard, ["dashboard"], top === "dashboard"),
    navLink(t.nav.analysis, ["analysis"], top === "analysis" || top === "sheet" || record),
    navLink(t.nav.report, ["report"], top === "report"),
    navLink(t.nav.audit, ["audit"], top === "audit" || top === "log"),
  );
  const params: Record<string, string> = {};
  r.params.forEach((v, k) => (params[k] = v));
  sw.replaceChildren(...viewLinks(r.path, params, r.view));
  sub.hidden = top !== "analysis";
  sub.replaceChildren(
    ...(["landscape", "triage", "interviews"] as const).map((k) => navLink(t.subnav[k], ["analysis", k], r.path[1] === k)),
  );
}

function viewLinks(path: string[], params: Record<string, string>, current: ViewPref): HTMLElement[] {
  return (["detail", "summary"] as ViewPref[]).map((v) => h("a", { href: href(path, params, v), "data-replace": "", "data-view-pref": v, "data-focus": `view:${v}`, "aria-current": current === v ? "true" : undefined }, t.view[v]));
}

// ---------- the organisation: brand, colours ----------

function brand(o: Overview | null): void {
  const b = el("brand");
  const product = b.dataset.product ?? "";
  const name = o?.style?.display_name || o?.workspace_name || "";
  const logo = o?.style?.logo_url;
  b.replaceChildren(
    logo ? h("img", { class: "org-logo", src: logo, alt: "" }) : h("span", { class: "mark", "aria-hidden": "true" }),
    h("span", { class: "brand-text" }, h("span", { class: "name" }, name || product), name ? h("span", { class: "product" }, product) : null),
  );
  b.setAttribute("href", href(["overview"]));
}

/** The organisation's colours as custom properties on :root; the stylesheet maps them onto the accent. */
function applyStyle(o: Overview | null): void {
  const root = document.documentElement;
  const st = o?.style;
  const props: [string, string | null | undefined][] = [
    ["--org-accent", st?.accent],
    ["--org-accent-ink", st?.accent_ink],
    ["--org-accent-dark", st?.accent_dark],
    ["--org-accent-ink-dark", st?.accent_ink_dark],
  ];
  for (const [k, v] of props) {
    if (v) root.style.setProperty(k, v);
    else root.style.removeProperty(k);
  }
  if (st?.accent) root.dataset.orgStyle = "";
  else delete root.dataset.orgStyle;
}

// ---------- the profile button: who, role, organisations, members, style, log, sign out ----------

function initials(name: string, email: string): string {
  const words = (name || email.split("@")[0] || "?").replace(/[._-]+/g, " ").trim().split(/\s+/);
  const two = words.length > 1 ? (words[0]?.[0] ?? "") + (words[words.length - 1]?.[0] ?? "") : (words[0] ?? "?").slice(0, 2);
  return two.toUpperCase();
}

let closeProfile: (() => void) | null = null;

function profile(o: Overview | null): HTMLElement | null {
  if (!me) return null;
  const who = me;
  const box = h("div", { class: "profile" });
  const btn = h("button", { type: "button", class: "profile-btn", "aria-expanded": "false", "aria-controls": "profile-panel", "aria-label": t.profile.button(who.name || who.email), "data-focus": "profile" }, h("span", { class: "avatar", "aria-hidden": "true" }, initials(who.name, who.email)), h("span", { class: "profile-caret", "aria-hidden": "true" }, icon("chevron")));
  const panel = h("div", { class: "profile-panel", id: "profile-panel", role: "group", "aria-label": t.profile.button(who.name || who.email), hidden: "" });
  const scrim = h("div", { class: "scrim", hidden: "" });
  const role = o?.capabilities.role;
  const item = (label: string, iconName: string, link: string): HTMLElement => h("li", {}, h("a", { class: "pp-item", href: link }, icon(iconName), h("span", { class: "pp-item-text" }, label)));
  const sections: (HTMLElement | null)[] = [
    h(
      "div",
      { class: "pp-sec" },
      h("div", { class: "pp-id" }, h("span", { class: "avatar avatar-l", "aria-hidden": "true" }, initials(who.name, who.email)), h("div", { class: "pp-id-text" }, h("p", { class: "pp-name" }, who.name || who.email), h("p", { class: "pp-mail" }, who.email))),
      role ? h("p", { class: "pp-role" }, h("span", { class: "tag" }, t.ws.role[role] ?? role), h("span", {}, t.profile.roleHint[role] ?? "")) : null,
    ),
  ];
  if (o) {
    const r = route();
    const params: Record<string, string> = {};
    r.params.forEach((v, k) => (params[k] = v));
    sections.push(h("div", { class: "pp-sec pp-view" }, h("p", { class: "pp-label" }, t.profile.view), h("nav", { class: "view-switch", "aria-label": t.viewLabel }, ...viewLinks(r.path, params, r.view))));
  }
  const orgs: HTMLElement[] = [];
  if (who.workspaces.length > 1) {
    orgs.push(h("p", { class: "pp-label", id: "pp-orgs" }, t.profile.switchOrg));
    const list = h("ul", { "aria-labelledby": "pp-orgs" });
    for (const w of who.workspaces) {
      const on = w.id === ws;
      const a = h("a", { class: "pp-item", href: href(["overview"]), "aria-current": on ? "true" : undefined, "data-ws": w.id }, h("span", { class: "pp-org-mark", "aria-hidden": "true" }, (w.name[0] ?? "?").toUpperCase()), h("span", { class: "pp-item-text" }, w.name), h("span", { class: "pp-item-meta" }, t.ws.role[w.role] ?? w.role), on ? icon("check") : null, on ? h("span", { class: "vh" }, ` (${t.profile.current})`) : null);
      a.addEventListener("click", (e) => {
        e.preventDefault();
        close();
        if (!on) void switchTo(w.id);
      });
      list.append(h("li", {}, a));
    }
    orgs.push(list);
  }
  if (who.can_create_workspace) {
    const toggle = h("button", { type: "button", class: "pp-item", "aria-expanded": "false", "aria-controls": "ws-new" }, icon("plus"), h("span", { class: "pp-item-text" }, t.profile.newOrg));
    const form = createForm("ws-new-name");
    form.id = "ws-new";
    form.hidden = true;
    form.classList.add("pp-form");
    toggle.addEventListener("click", () => {
      form.hidden = !form.hidden;
      toggle.setAttribute("aria-expanded", form.hidden ? "false" : "true");
      if (!form.hidden) form.querySelector("input")?.focus();
    });
    orgs.push(toggle, form);
  }
  if (orgs.length) sections.push(h("div", { class: "pp-menu" }, ...orgs));
  const admin = [
    o?.capabilities.manage_members ? item(t.nav.members, "members", href(["members"])) : null,
    o ? item(t.nav.standards, "document", href(["standards"])) : null,
    o && o.data_origin === "scan" ? item(t.nav.masking, "lock", href(["masking"])) : null,
    o?.capabilities.manage_style ? item(t.nav.style, "style", href(["style"])) : null,
    o?.capabilities.read_log ? item(t.nav.log, "log", href(["log"])) : null,
  ].filter((x): x is HTMLElement => !!x);
  if (admin.length) sections.push(h("ul", { class: "pp-menu" }, ...admin));
  const out = me.sign_out ? h("a", { class: "pp-item", href: me.sign_out }, icon("signout"), h("span", { class: "pp-item-text" }, t.signOut)) : h("button", { type: "button", class: "pp-item" }, icon("signout"), h("span", { class: "pp-item-text" }, t.signOut));
  if (!me.sign_out)
    out.addEventListener("click", async () => {
      await api.DELETE("/v1/session");
      location.reload();
    });
  const docs = h("a", { class: "pp-item", href: "https://github.com/MWest2020/theauditflow/blob/main/docs/index.md#using-it", target: "_blank", rel: "noopener" }, icon("document"), h("span", { class: "pp-item-text" }, t.profile.docs));
  sections.push(h("div", { class: "pp-menu" }, docs, out));
  panel.append(...sections.filter((x): x is HTMLElement => !!x));
  panel.addEventListener("click", (e) => {
    const a = (e.target as Element).closest("a[href^='#/']");
    if (a && !a.hasAttribute("data-ws")) close();
  });

  function onKey(e: KeyboardEvent): void {
    if (e.key === "Escape") {
      close();
      btn.focus();
    }
  }
  function onOutside(e: MouseEvent): void {
    if (!box.contains(e.target as Node)) close();
  }
  box.addEventListener("focusout", (e) => {
    if (!panel.hidden && e.relatedTarget instanceof Node && !box.contains(e.relatedTarget)) close();
  });
  function close(): void {
    panel.hidden = true;
    scrim.hidden = true;
    btn.setAttribute("aria-expanded", "false");
    document.removeEventListener("keydown", onKey);
    document.removeEventListener("mousedown", onOutside);
    closeProfile = null;
  }
  btn.addEventListener("click", () => {
    if (!panel.hidden) return close();
    closeProfile?.();
    panel.hidden = false;
    scrim.hidden = false;
    btn.setAttribute("aria-expanded", "true");
    document.addEventListener("keydown", onKey);
    document.addEventListener("mousedown", onOutside);
    closeProfile = close;
    panel.querySelector<HTMLElement>("a, button")?.focus();
  });
  box.append(btn, panel, scrim);
  return box;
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
  closeProfile?.();
  brand(o);
  applyStyle(o);
  box.replaceChildren();
  if (signedIn) {
    const p = profile(o);
    if (p) box.append(p);
  }
}

function announce(text: string): void {
  el("live").textContent = text;
}

// ---------- routing ----------

function viewFor(ctx: Ctx): HTMLElement | null {
  const [a, b] = ctx.r.path;
  if (a === "overview") return overviewView(ctx);
  if (a === "audit") return auditView(ctx, auditHooks);
  if (a === "style" && ctx.o.capabilities.manage_style) return styleView(ctx, styleHooks);
  if (a === "standards" && b) return standardReviewView(ctx, b, standardsHooks);
  if (a === "standards") return standardsView(ctx, standardsHooks);
  if (a === "masking") return maskingView(ctx, { announce: (text) => standardsHooks.announce(text) });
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
  if (!a) to = ["overview"];
  else if (a === "analysis" && !b) to = ["analysis", r.view === "summary" ? "landscape" : "triage"];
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
  const ctx: Ctx = { o: overview, ix: index, r: route(), flash, editing, write, scan, chapters, ws: ws ?? "" };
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
    if (pref === "detail" || pref === "summary") rememberView(pref);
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
  if (!overview || !index) return;
  const ctx: Ctx = { o: overview, ix: index, r: route(), flash, editing, write, scan, chapters, ws: ws ?? "" };
  const focus = activeFocus();
  document.getElementById("first-run")?.replaceWith(firstRun(ctx));
  document.getElementById("scan-note")?.replaceWith(runningNote(ctx));
  const old = document.getElementById("scan-panel");
  const fresh = old && scanPanel(ctx);
  if (old && fresh) {
    // What the reader opened or closed stays that way when the panel is drawn again.
    const was = new Map([...old.querySelectorAll<HTMLDetailsElement>("details[data-keep]")].map((d) => [d.dataset.keep, d.open]));
    for (const d of fresh.querySelectorAll<HTMLDetailsElement>("details[data-keep]")) d.open = was.get(d.dataset.keep) ?? d.open;
    old.replaceWith(fresh);
  }
  if (focus && !document.activeElement?.closest("[data-focus]")) focusFirst(`[data-focus="${esc(focus)}"]`);
}

/** The running scan's findings per chapter, fetched only when another chapter is ready. */
async function loadChapters(): Promise<void> {
  if (!scan || !scanRunning(scan) || !scan.chapters_total) {
    chapters = null;
    return;
  }
  const ready = (c: ScanChapters | null): number => (c && c.scan_id === scan?.id ? c.chapters.filter((x) => x.ready).length : -1);
  const before = ready(chapters);
  if (before === scan.chapters_ready) return;
  const { data } = await api.GET("/v1/workspaces/{workspace_id}/scans/{scan_id}/chapters", { params: { path: { ...wsPath(), scan_id: scan.id } } });
  if (!data) return;
  chapters = data;
  if (ready(data) > Math.max(before, 0)) announce(t.scan.chaptersReady(ready(data), data.chapters.length));
}

function poll(id: string): void {
  if (polling !== null) window.clearTimeout(polling);
  polling = window.setTimeout(async () => {
    polling = null;
    const { data } = await api.GET("/v1/workspaces/{workspace_id}/scans/{scan_id}", { params: { path: { ...wsPath(), scan_id: id } } });
    if (data) scan = data;
    await loadChapters();
    if (scanRunning(scan)) {
      redrawScan();
      poll(id);
    } else {
      await reload({ text: t.scan.finishedFlash((t.scan.state[scan?.state ?? ""] ?? "").toLowerCase()) }, "scan:start");
    }
  }, 2000);
}

async function followScan(id: string, text: string): Promise<void> {
  const got = await api.GET("/v1/workspaces/{workspace_id}/scans/{scan_id}", { params: { path: { ...wsPath(), scan_id: id } } });
  scan = got.data ?? null;
  await loadChapters();
  flash = { text };
  redrawScan();
  announce(text);
  poll(id);
}

async function loadScan(): Promise<void> {
  scan = null;
  chapters = null;
  if (!overview?.capabilities.scan_provider) return;
  const { data } = await api.GET("/v1/workspaces/{workspace_id}/scans/latest", { params: { path: wsPath() } });
  scan = data ?? null;
  await loadChapters();
  if (scan && scanRunning(scan)) poll(scan.id);
}

const write: Writes = {
  async startScan(mode = "full", masking = null) {
    const { data, response, error } = await api.POST("/v1/workspaces/{workspace_id}/scans", { params: { path: wsPath() }, body: { mode, masking } });
    if (!response.ok || !data) {
      if (response.status === 409) await loadScan();
      return fail(problem(error, t.scan.startFailed));
    }
    await followScan(data.id, mode === "ingest" ? t.scan.ingestStartedFlash : t.scan.startedFlash);
  },
  async startModelStep(scanId, masking) {
    const { data, response, error } = await api.POST("/v1/workspaces/{workspace_id}/scans/{scan_id}/model", { params: { path: { ...wsPath(), scan_id: scanId } }, body: { masking } });
    if (!response.ok || !data) {
      if (response.status === 409) await loadScan();
      return fail(problem(error, t.scan.startFailed));
    }
    await followScan(data.id, t.scan.modelStartedFlash);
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

async function refreshOverview(done: Flash): Promise<void> {
  const { data } = await api.GET("/v1/workspaces/{workspace_id}/overview", { params: { path: wsPath() } });
  if (data) {
    overview = data;
    index = buildIndex(data);
  }
  topActions(overview, true);
  flash = data ? done : { text: t.loadFailed, error: true };
  render();
  focusFirst(".status", "h1");
  announce(flash.text);
}

const auditHooks: AuditHooks = {
  async planChanged(done) {
    if (route().params.get("edit")) history.replaceState(null, "", href(["audit"]));
    refresh();
    await refreshOverview(done);
  },
};

const styleHooks: StyleHooks = {
  styleChanged: refreshOverview,
  announce,
};

const standardsHooks: StandardsHooks = {
  async scopeChanged() {
    const { data } = await api.GET("/v1/workspaces/{workspace_id}/overview", { params: { path: wsPath() } });
    if (data) {
      overview = data;
      index = buildIndex(data);
    }
  },
  announce,
  go(path) {
    location.hash = href(path);
  },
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
  if (note === undefined) document.querySelector<HTMLElement>("[data-focus='profile']")?.focus();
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
