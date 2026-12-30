// The sources panel (what is connected, read-only, how many files, last scan) and the first run of a new
// organisation (connect a source → scan → overview). Every count and state comes from /v1; this only renders.
import type { components } from "./api";
import { fmtDateTime, type Ctx } from "./components";
import { h, icon, type Child } from "./dom";
import { href } from "./router";
import { scanRunning } from "./view-scan";
import { t } from "./strings";

type Source = components["schemas"]["Source"];

/** Before the first scan nothing has been checked; afterwards check_ok says whether the source answered. */
function connection(ctx: Ctx, src: Source): HTMLElement {
  if (ctx.o.scan.state === "none") return h("span", { class: "pill pill-muted" }, icon("not_assessed"), t.src.notChecked);
  return src.check_ok ? h("span", { class: "pill pill-ok" }, icon("check"), t.src.connected) : h("span", { class: "pill pill-warn" }, icon("warn"), t.src.unreachable);
}

function sourceItem(ctx: Ctx, src: Source): HTMLElement {
  const scanned = ctx.o.scan.state !== "none";
  return h(
    "li",
    { class: "src-item", "data-kind": src.kind },
    h("span", { class: "src-icon", "aria-hidden": "true" }, icon("folder")),
    h(
      "div",
      { class: "src-body" },
      h("p", { class: "src-name" }, t.sourceKind[src.kind] ?? src.kind),
      h(
        "p",
        { class: "src-state" },
        connection(ctx, src),
        src.can_write ? h("span", { class: "pill pill-warn" }, icon("warn"), t.src.canWrite) : h("span", { class: "pill pill-ok" }, icon("lock"), t.src.readOnly),
      ),
      h("p", { class: "src-label sub" }, src.label),
    ),
    h("p", { class: "src-count" }, scanned ? h("span", { class: "src-n" }, String(src.seen)) : null, scanned ? ` ${t.src.files(src.seen)}` : null, scanned ? h("span", { class: "sub" }, t.src.readSkipped(src.read, src.skipped)) : null),
  );
}

/** One line per source: "Nextcloud · connected · read-only · 11 files", with the time of the last scan. */
export function sourcesPanel(ctx: Ctx, headingLevel: "h2" | "h3" = "h2"): HTMLElement {
  const o = ctx.o;
  const when = o.scan.state === "none" ? t.src.never : t.src.lastScan(fmtDateTime(o.scan.finished_at ?? o.scan.started_at));
  return h(
    "section",
    { class: "card src-panel", "aria-labelledby": "src-h" },
    h("div", { class: "card-head" }, h(headingLevel, { id: "src-h" }, t.src.title), h("span", { class: "muted src-when" }, when)),
    o.sources.length ? h("ul", { class: "src-list" }, ...o.sources.map((src) => sourceItem(ctx, src))) : h("p", { class: "muted" }, t.src.none),
    h("p", { class: "src-foot" }, h("span", { class: "muted" }, t.src.lead), " ", o.scan.state === "none" ? null : h("a", { href: href(["analysis", "landscape"], { list: "sources" }) }, t.src.all)),
  );
}

type Step = { n: number; title: string; body: Child[]; state: "done" | "now" | "later" };

function step(s: Step): HTMLElement {
  const mark = s.state === "done" ? icon("check") : h("span", {}, String(s.n));
  return h(
    "li",
    { class: "fr-step", "data-state": s.state, "aria-current": s.state === "now" ? "step" : undefined },
    h("span", { class: "fr-n", "aria-hidden": "true" }, mark),
    h("div", { class: "fr-body" }, h("h3", {}, s.title, h("span", { class: "vh" }, ` (${t.fr.stateWord[s.state]})`)), ...s.body),
  );
}

/** A new organisation sees what to do first instead of empty verdicts. */
export function firstRun(ctx: Ctx): HTMLElement {
  const o = ctx.o;
  const caps = o.capabilities;
  const running = scanRunning(ctx.scan);
  const has = o.sources.length > 0;
  const names = o.sources.map((src) => t.sourceKind[src.kind] ?? src.kind).join(", ");
  let scanBody: Child[];
  if (!has) scanBody = [h("p", { class: "muted" }, t.fr.scanNeedsSource)];
  else if (running && ctx.scan) {
    const steps = ctx.scan.steps;
    const done = steps.filter((x) => x.total > 0 && x.done >= x.total).length;
    scanBody = [h("p", {}, h("span", { class: "pill", "data-scan-state": ctx.scan.state }, t.scan.state[ctx.scan.state] ?? ctx.scan.state), " ", t.fr.progress(done, Math.max(steps.length, 7)))];
    if (ctx.scan.chapters_total) scanBody.push(h("p", {}, h("a", { href: href(["dashboard"]) }, t.scan.chaptersReady(ctx.scan.chapters_ready, ctx.scan.chapters_total))));
  } else if (caps.start_scan) {
    const button = h("button", { type: "button", class: "button primary", "data-focus": "scan:start" }, t.scan.start);
    button.addEventListener("click", () => ctx.write.startScan());
    scanBody = [h("p", { class: "muted" }, t.fr.scanCan), h("p", { class: "fr-action" }, button)];
  } else scanBody = [h("p", { class: "muted" }, t.fr.scanCannot)];
  const steps: Step[] = [
    { n: 1, title: t.fr.connect, state: has ? "done" : "now", body: [h("p", { class: "muted" }, has ? t.fr.connected(o.sources.length, names) : t.fr.noSource)] },
    { n: 2, title: t.fr.scan, state: has ? "now" : "later", body: scanBody },
    { n: 3, title: t.fr.read, state: "later", body: [h("p", { class: "muted" }, t.fr.readBody)] },
  ];
  return h(
    "section",
    { class: "card first-run", id: "first-run", "aria-labelledby": "fr-h", "aria-live": "polite" },
    h("p", { class: "eyebrow" }, o.style?.display_name || o.workspace_name),
    h("h2", { id: "fr-h" }, t.fr.title),
    h("p", { class: "muted fr-lead" }, t.fr.lead),
    h("ol", { class: "fr-steps" }, ...steps.map(step)),
  );
}
