// Hash router. The path selects the view; the query holds filters and the view preference.
// This is the only module that builds internal URLs.

export type ViewPref = "detail" | "summary";

// Older links and stored preferences used the role names; they map onto the same two views.
const LEGACY_VIEW: Record<string, ViewPref> = { detail: "detail", summary: "summary", auditor: "detail", director: "summary" };
export type Route = { path: string[]; params: URLSearchParams; view: ViewPref; explicit: boolean };

const STORE = "view";

function stored(): ViewPref {
  try {
    return LEGACY_VIEW[localStorage.getItem(STORE) ?? ""] ?? "detail";
  } catch {
    return "detail";
  }
}

export function parse(hash: string = location.hash): Route {
  const raw = hash.startsWith("#") ? hash.slice(1) : hash;
  const q = raw.indexOf("?");
  const pathPart = q === -1 ? raw : raw.slice(0, q);
  const params = new URLSearchParams(q === -1 ? "" : raw.slice(q + 1));
  const path = pathPart.split("/").filter(Boolean).map(decodeURIComponent);
  const v = params.get("view");
  const named = v ? LEGACY_VIEW[v] : undefined;
  const explicit = named !== undefined && named === v;
  // The stored preference counts only on a bare entry; any other URL says which view it is.
  const view: ViewPref = named ?? (path.length ? "detail" : stored());
  params.delete("view");
  return { path, params, view, explicit };
}

let current: Route = parse();
export const route = (): Route => current;
export const refresh = (): Route => (current = parse());

export function rememberView(view: ViewPref): void {
  try {
    localStorage.setItem(STORE, view);
  } catch {
    /* the URL alone decides */
  }
}

/** Build an internal link. Empty values are dropped; the view is always in the URL, so a shared link opens the same way. */
export function href(path: string[], params: Record<string, string | undefined> = {}, view: ViewPref = current.view): string {
  const q = new URLSearchParams();
  for (const [k, v] of Object.entries(params)) if (v) q.set(k, v);
  q.set("view", view);
  return `#/${path.map(encodeURIComponent).join("/")}?${q.toString()}`;
}

/** Same view, one filter changed (undefined clears it). */
export function withParam(changes: Record<string, string | undefined>): string {
  const next: Record<string, string | undefined> = {};
  current.params.forEach((v, k) => (next[k] = v));
  return href(current.path, { ...next, ...changes });
}

// View ids used by the API in tile and blocker targets.
const TARGETS: Record<string, { path: string[]; list?: string }> = {
  overview: { path: ["overview"] },
  dashboard: { path: ["dashboard"] },
  audit: { path: ["audit"] },
  report: { path: ["report"] },
  "landscape.topics": { path: ["analysis", "landscape"], list: "topics" },
  "landscape.documents": { path: ["analysis", "landscape"], list: "documents" },
  "landscape.duplicates": { path: ["analysis", "landscape"], list: "duplicates" },
  "landscape.sources": { path: ["analysis", "landscape"], list: "sources" },
  "triage.requirements": { path: ["analysis", "triage"], list: "requirements" },
  "triage.contradictions": { path: ["analysis", "triage"], list: "contradictions" },
  "interviews.actions": { path: ["analysis", "interviews"], list: "actions" },
  "interviews.questions": { path: ["analysis", "interviews"], list: "questions" },
  "interviews.decisions": { path: ["analysis", "triage"], list: "requirements" },
};
const RECORDS: Record<string, string> = { requirement: "key", contradiction: "id", document: "id", topic: "key" };

export function targetHref(target: { view: string; params: Record<string, string> }): string {
  const record = RECORDS[target.view];
  if (record) return href([target.view, target.params[record] ?? ""]);
  const t = TARGETS[target.view];
  if (!t) return href(["dashboard"]);
  return href(t.path, { ...target.params, list: t.list });
}
