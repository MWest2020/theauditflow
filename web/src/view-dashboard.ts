// Level 1: where do we stand. Every tile is one link to the list its figure counts.
import type { components } from "./api";
import { fmtDateTime, prio, section, stateBadge, type Ctx, type Standard } from "./components";
import { h, icon, s, vh, type Child } from "./dom";
import { href, targetHref } from "./router";
import { t } from "./strings";
import { scanPanel } from "./view-scan";

type Tile = components["schemas"]["Tile"];

const TILE_ICON: Record<string, string> = {
  actions: "check",
  gaps_major: "major",
  gaps_minor: "minor",
  gaps_unclear: "unclear_interview",
  contradictions: "contradiction",
  interviews: "interview",
  awaiting: "decision",
  documents: "document",
};
function openSuffix(view: string): HTMLElement {
  return vh(t.open(t.targetName[view] ?? view));
}

function countTile(tile: Tile): HTMLElement {
  return h(
    "li",
    { class: `tile-cell tile-${tile.id}` },
    h(
      "a",
      { class: "tile", href: targetHref(tile.target), "data-tone": tile.tone, "data-key": tile.id },
      h("span", { class: "tile-label" }, icon(TILE_ICON[tile.id] ?? ""), h("span", {}, tile.label)),
      h("span", { class: "tile-value" }, String(tile.value), tile.of === null ? null : h("span", { class: "tile-of" }, ` ${t.of} ${tile.of}`)),
      h("span", { class: "tile-sub" }, tile.parts.map((p) => `${p.value} ${p.label}`).join(" · ")),
      openSuffix(tile.target.view),
      h("span", { class: "tile-go" }, icon("chevron")),
    ),
  );
}

/** Readiness meter: the fill width is the score as sent. Text beside it says the same. */
function meter(score: number): SVGElement {
  return s(
    "svg",
    { class: "meter", viewBox: "0 0 100 4", preserveAspectRatio: "none", "aria-hidden": "true", focusable: "false" },
    s("rect", { class: "meter-track", x: "0", y: "0", width: "100", height: "4" }),
    s("rect", { class: "meter-fill", x: "0", y: "0", width: String(score), height: "4" }),
  );
}

function readinessTile(ctx: Ctx, tile: Tile | undefined): HTMLElement {
  const r = ctx.o.dashboard.readiness;
  const director = ctx.r.view === "director";
  return h(
    "li",
    { class: "tile-cell tile-readiness" },
    h(
      "a",
      { class: `tile tile-big${director ? " tile-lead" : ""}`, href: tile ? targetHref(tile.target) : href(["report"]), "data-tone": tile?.tone, "data-key": "readiness" },
      h("span", { class: "tile-label" }, h("span", {}, tile?.label ?? t.dash.readiness)),
      h("span", { class: "tile-value" }, String(tile?.value ?? r.ready), h("span", { class: "tile-of" }, ` ${t.of} ${tile?.of ?? r.in_scope}`)),
      h("span", { class: "tile-verdict" }, icon(tile?.tone === "major" ? "major" : ""), r.verdict),
      h("span", { class: "tile-confirmed" }, t.dash.confirmed(r.confirmed_by_auditor, r.in_scope)),
      h("span", { class: "meter-row" }, meter(r.score), h("span", { class: "meter-text" }, t.dash.score(r.score))),
      h("span", { class: "tile-sub" }, r.explanation),
      director ? h("span", { class: "parts" }, ...r.parts.map((p) => h("span", { class: "part" }, h("span", { class: "part-n" }, String(p.count)), ` ${p.label}`))) : null,
      openSuffix("report"),
      h("span", { class: "tile-go" }, icon("chevron")),
    ),
  );
}

/** One cell per requirement in scope, in API order. No proportions are computed here. */
export function strip(std: Standard): HTMLElement {
  return h("span", { class: "strip", "aria-hidden": "true" }, ...std.strip.map((c) => h("span", { class: "cell", "data-state": c.state })));
}

export function legend(std: Standard): HTMLElement {
  return h(
    "span",
    { class: "legend" },
    ...std.by_state.filter((x) => x.count !== 0).map((x) => h("span", { class: "legend-item", "data-state": x.state }, icon(x.state), ` ${t.state[x.state] ?? x.state} `, h("span", { class: "part-n" }, String(x.count)))),
  );
}

function coverageTile(ctx: Ctx, std: Standard, tile: Tile | undefined): HTMLElement {
  const target = tile?.target ?? { view: "triage.requirements", params: { standard: std.pack_id } };
  return h(
    "li",
    { class: "tile-cell tile-coverage" },
    h(
      "a",
      { class: "tile tile-big", href: targetHref(target), "data-key": `coverage:${std.pack_id}` },
      h("span", { class: "tile-label tile-std" }, h("span", {}, std.standard)),
      h("span", { class: "tile-value" }, String(std.covered), h("span", { class: "tile-of" }, ` ${t.of} ${std.in_scope} ${t.dash.coveredTail}`)),
      h("span", { class: "tile-note" }, t.dash.ofWhich(std.contradicted)),
      strip(std),
      legend(std),
      h("span", { class: "tile-sub" }, std.scope_note),
      openSuffix("triage.requirements"),
      h("span", { class: "tile-go" }, icon("chevron")),
    ),
  );
}

function blockers(ctx: Ctx): HTMLElement {
  const director = ctx.r.view === "director";
  return h(
    "ol",
    { class: "blockers" },
    ...ctx.o.dashboard.blockers.map((b) => {
      const state = b.kind === "requirement" ? ctx.ix.req.get(b.key)?.effective_state : undefined;
      return h(
        "li",
        {},
        h(
          "a",
          { class: "blocker", href: targetHref(b.target), "data-tone": b.tone, "data-key": b.key },
          h("span", { class: "rank" }, String(b.rank)),
          h(
            "span",
            { class: "blocker-body" },
            h("span", { class: "blocker-title" }, b.title),
            h("span", { class: "blocker-detail" }, b.detail),
          ),
          h("span", { class: "blocker-meta" }, state ? stateBadge(state) : b.kind === "contradiction" ? h("span", { class: "badge", "data-state": "contradiction" }, icon("contradiction"), h("span", {}, t.rec.contradiction)) : null, director ? null : prio(b.priority)),
          openSuffix(b.target.view),
          h("span", { class: "tile-go" }, icon("chevron")),
        ),
      );
    }),
  );
}

function sources(ctx: Ctx): HTMLElement {
  return h(
    "section",
    { class: "dash-sources" },
    h("h2", {}, t.dash.sources),
    h("p", { class: "muted" }, t.dash.sourcesLead),
    h(
      "ul",
      { class: "source-row" },
      ...ctx.o.sources.map((src) =>
        h(
          "li",
          { class: "source" },
          h("span", { class: "source-kind" }, t.sourceKind[src.kind] ?? src.kind),
          src.can_write
            ? h("span", { class: "pill pill-warn" }, icon("warn"), t.dash.canWrite)
            : h("span", { class: "pill pill-ok" }, icon("lock"), t.dash.readOnly),
          src.check_ok ? null : h("span", { class: "pill pill-warn" }, icon("warn"), t.dash.unreachable),
          h("span", { class: "source-label" }, src.label),
          h("span", { class: "sub" }, t.dash.seenRead(src.seen, src.read)),
        ),
      ),
    ),
    h("p", {}, h("a", { href: href(["analysis", "landscape"], { list: "sources" }) }, t.dash.sourcesAll)),
  );
}

const GAP_TILES = ["gaps_major", "gaps_minor", "gaps_unclear", "contradictions"];

/** The answer in one line, above everything else: ready, verdict, major gaps, confirmed. */
function standing(ctx: Ctx, tile: Tile | undefined): HTMLElement {
  const r = ctx.o.dashboard.readiness;
  const major = tile?.tone === "major";
  return h(
    "section",
    { class: "standing", "data-tone": tile?.tone, "aria-label": t.dash.standingLabel },
    h("p", { class: "standing-main" }, h("span", { class: "standing-n" }, String(tile?.value ?? r.ready)), ` ${t.of} ${tile?.of ?? r.in_scope} ${t.dash.ready}`),
    h("p", { class: "standing-verdict" }, major ? icon("major") : null, r.verdict),
    ...(tile?.parts ?? []).map((p) => h("p", { class: "standing-part" }, h("span", { class: "part-n" }, String(p.value)), ` ${p.label}`)),
    h("a", { class: "standing-link", href: tile ? targetHref(tile.target) : href(["report"]) }, t.nav.report),
  );
}

export function dashboardView(ctx: Ctx): HTMLElement {
  const o = ctx.o;
  const view = ctx.r.view;
  const byId = new Map(o.dashboard.tiles.map((x) => [x.id, x]));
  // Tiles in the order the API sends them, in two fixed groups; readiness and coverage have their own block.
  const work = o.dashboard.tiles.filter((x) => x.id !== "readiness" && !x.id.startsWith("coverage:"));
  const gaps = work.filter((x) => GAP_TILES.includes(x.id));
  const todo = work.filter((x) => !GAP_TILES.includes(x.id));

  const head = h(
    "header",
    { class: "page-head" },
    h("p", { class: "eyebrow" }, o.workspace_name),
    h("h1", { tabindex: "-1" }, `${t.dash.title}: ${o.standards.map((x) => x.standard).join(" · ")}`),
    h("p", { class: "muted" }, o.scan.state === "none" ? t.dash.notScanned : t.dash.scanned(fmtDateTime(o.scan.finished_at ?? o.scan.started_at)), " · ", t.dash.promise),
  );
  const openWork = h(
    "section",
    { class: "dash-work" },
    h("div", { class: "section-head" }, h("h2", {}, t.dash.openWork[view]), h("a", { href: href(["analysis", "interviews"], { list: "actions" }) }, t.dash.allActions)),
    h("h3", { class: "group-label" }, t.dash.gapsGroup),
    h("ul", { class: "tiles tiles-work" }, ...gaps.map((x) => countTile(x))),
    h("h3", { class: "group-label" }, t.dash.todoGroup),
    h("ul", { class: "tiles tiles-work" }, ...todo.map((x) => countTile(x))),
  );
  const block = section(t.dash.blockers[view], "dash-blockers", blockers(ctx));
  const cover = section(
    t.dash.standing[view],
    "dash-standing",
    h("ul", { class: "tiles tiles-standing" }, readinessTile(ctx, byId.get("readiness")), ...o.standards.map((std) => coverageTile(ctx, std, byId.get(`coverage:${std.pack_id}`)))),
  );
  const src = sources(ctx);
  const order: Child[] = view === "director" ? [cover, block, src, openWork] : [openWork, block, src, cover];
  return h("div", { class: "view view-dashboard" }, head, scanPanel(ctx), standing(ctx, byId.get("readiness")), ...order);
}
