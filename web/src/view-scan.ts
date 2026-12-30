// Scan panel on the dashboard: start a scan or ingest only, follow its steps, see every document's status
// and errors, and start the model step of an ingested scan with the masking choice for a cloud model.
// All numbers and states come from /v1/scans; the panel only renders them; the API enforces every rule.
import type { components } from "./api";
import { fmtDateTime, quote, stateBadge, type Ctx } from "./components";
import { h, icon } from "./dom";
import { href } from "./router";
import { t } from "./strings";
import { maskingReport } from "./view-masking";

export type ScanStatus = components["schemas"]["ScanStatus"];
export type ScanChapters = components["schemas"]["ScanChapters"];
type ScanChapter = components["schemas"]["ScanChapter"];

const RUNNING = new Set(["queued", "running"]);
const DOC_TONE: Record<string, string> = { read: "ok", unreadable: "warn", skipped: "muted", failed: "warn", queued: "muted", reading: "muted" };

export function scanRunning(scan: ScanStatus | null): boolean {
  return !!scan && RUNNING.has(scan.state);
}

export type MaskChoice = "on" | "off" | null;
// The choice survives the panel's redraws while a scan runs; null until the user picks one.
let picked: MaskChoice = null;

/** The masking choice to send: only with a cloud model; proposed on when the instance can mask. */
export function maskChoice(caps: Ctx["o"]["capabilities"]): MaskChoice {
  if (caps.scan_location !== "cloud") return null;
  if (caps.masking_on) return "on";
  if (!caps.masking_available) return "off";
  return picked ?? "on";
}

function maskingChoice(caps: Ctx["o"]["capabilities"]): HTMLElement | null {
  if (caps.scan_location !== "cloud" || !caps.start_scan) return null;
  const current = maskChoice(caps);
  const option = (value: "on" | "off", label: string, disabled: boolean): HTMLElement => {
    const input = h("input", { type: "radio", name: "scan-masking", value, id: `scan-masking-${value}`, checked: current === value ? "" : undefined, disabled: disabled ? "" : undefined, "data-focus": `scan-masking:${value}` }) as HTMLInputElement;
    input.addEventListener("change", () => {
      if (input.checked) picked = value;
    });
    return h("label", { class: "choice", for: `scan-masking-${value}` }, input, h("span", {}, label));
  };
  const note = caps.masking_on ? t.scan.maskingFloor : !caps.masking_available ? t.scan.maskingUnavailable : t.scan.maskingProposed;
  return h(
    "fieldset",
    { class: "choices scan-masking" },
    h("legend", {}, t.scan.maskingLegend),
    option("on", t.scan.maskingOn, !caps.masking_available && !caps.masking_on),
    option("off", t.scan.maskingOff, caps.masking_on),
    h("p", { class: "sub" }, note),
  );
}

function ingested(ctx: Ctx, scan: ScanStatus): HTMLElement {
  const read = scan.documents.filter((d) => d.status === "read" && d.primary).length;
  const unreadable = scan.documents.filter((d) => d.status === "unreadable").length;
  const skipped = scan.documents.filter((d) => d.status === "skipped" || d.status === "failed").length;
  const copies = scan.documents.filter((d) => !d.primary).length;
  const box = h(
    "div",
    { class: "scan-ingested", "data-scan-ingested": "true" },
    h("p", { class: "strong" }, t.scan.ingestedTitle),
    h("p", {}, t.scan.ingestedCounts(read, unreadable, skipped, copies)),
    scan.estimate_tokens != null ? h("p", { class: "sub" }, t.scan.estimate(scan.estimate_tokens, scan.token_budget)) : null,
  );
  if (ctx.o.capabilities.start_scan) {
    const go = h("button", { type: "button", class: "button primary", "data-focus": "scan:model" }, t.scan.modelStep);
    go.addEventListener("click", () => ctx.write.startModelStep(scan.id, maskChoice(ctx.o.capabilities)));
    box.append(h("p", { class: "fr-action" }, go));
  } else box.append(h("p", { class: "muted" }, t.scan.modelStepOthers));
  return box;
}

function steps(scan: ScanStatus): HTMLElement {
  return h(
    "ol",
    { class: "scan-steps" },
    ...scan.steps.map((st) =>
      h(
        "li",
        { "data-done": st.total > 0 && st.done >= st.total ? "true" : undefined, "data-current": scan.step === st.step && RUNNING.has(scan.state) ? "true" : undefined },
        h("span", { class: "scan-step-name" }, t.scan.step[st.step] ?? st.step),
        h("span", { class: "scan-step-n" }, t.scan.doneOf(st.done, st.total)),
      ),
    ),
  );
}

const chapterKey = (c: ScanChapter): string => `${c.pack_id}:${c.chapter}`;

/** One chapter: closed with its states as a summary; open with each finding and its quotes. */
function chapter(ctx: Ctx, c: ScanChapter): HTMLElement {
  const name = [h("span", { class: "tag" }, c.standard_short), h("span", { class: "chapter-name" }, c.chapter)];
  if (!c.ready) return h("li", { class: "chapter", "data-ready": "false" }, h("div", { class: "chapter-head" }, ...name, h("span", { class: "sub" }, t.scan.chapterWaiting(c.requirements))));
  const states = new Map<string, number>();
  for (const f of c.findings) states.set(f.state, (states.get(f.state) ?? 0) + 1);
  return h(
    "li",
    { class: "chapter", "data-ready": "true" },
    h(
      "details",
      { "data-keep": `chapter:${chapterKey(c)}` },
      h("summary", { class: "chapter-head", "data-focus": `chapter:${chapterKey(c)}` }, ...name, h("span", { class: "sub" }, [...states].map(([st, n]) => `${n} × ${t.state[st] ?? st}`).join(" · "))),
      h(
        "ul",
        { class: "chapter-findings" },
        // No link to the requirement's record: that one still shows the last finished scan.
        ...c.findings.map((f) =>
          h("li", { "data-finding": f.key }, h("p", { class: "finding-head" }, h("span", { class: "strong" }, f.clause), h("span", {}, f.label), stateBadge(f.state)), h("p", {}, f.rationale), ...f.quotes.map((q) => quote(ctx, q, false))),
        ),
      ),
    ),
  );
}

/** Findings of the running scan, each chapter as soon as it is triaged; provisional until the scan ends. */
function chapterFindings(ctx: Ctx): HTMLElement | null {
  const scan = ctx.scan;
  const got = ctx.chapters;
  if (!scan || !scanRunning(scan) || !got || got.scan_id !== scan.id || !got.chapters.length) return null;
  const ready = got.chapters.filter((c) => c.ready).length;
  return h(
    "section",
    // The panel is a live region; a new chapter is announced in one line instead of read out in full.
    { class: "scan-chapters", "aria-live": "off", "aria-labelledby": "scan-chapters-h" },
    h("h3", { id: "scan-chapters-h" }, t.scan.chaptersTitle, " ", h("span", { class: "pill pill-warn" }, t.scan.provisional)),
    h("p", { class: "sub" }, t.scan.chaptersLead(ready, got.chapters.length)),
    h("ul", { class: "chapter-list" }, ...got.chapters.map((c) => chapter(ctx, c))),
  );
}

/** On pages with readiness and totals while a scan runs: they do not include the running scan. */
export function runningNote(ctx: Ctx): HTMLElement {
  const box = h("p", { class: "scan-note", id: "scan-note", hidden: "" });
  const scan = ctx.scan;
  if (!scan || !scanRunning(scan)) return box;
  const last = ctx.o.scan;
  box.removeAttribute("hidden");
  box.append(h("span", { class: "pill", "data-scan-state": scan.state }, t.scan.running), " ", last.state === "none" ? t.scan.figuresLater : t.scan.figuresOld(fmtDateTime(last.finished_at ?? last.started_at)));
  if (scan.chapters_total) box.append(" ", ctx.r.path[0] === "dashboard" ? t.scan.chaptersReady(scan.chapters_ready, scan.chapters_total) : h("a", { href: href(["dashboard"]) }, t.scan.chaptersReady(scan.chapters_ready, scan.chapters_total)));
  return box;
}

function documents(scan: ScanStatus, open: boolean): HTMLElement {
  const sources = new Map(scan.sources.map((s) => [s.id, s.label]));
  const problems = scan.documents.filter((d) => d.status !== "read").length;
  return h(
    "details",
    { class: "scan-docs", "data-keep": "documents", open: open ? "" : undefined },
    h("summary", {}, t.scan.documents(scan.documents.length, problems)),
    h(
      "div",
      { class: "table-scroll" },
      h(
      "table",
      { class: "table" },
      h("thead", {}, h("tr", {}, h("th", { scope: "col" }, t.scan.colDocument), h("th", { scope: "col" }, t.scan.colSource), h("th", { scope: "col" }, t.scan.colStatus))),
      h(
        "tbody",
        {},
        ...scan.documents.map((d) =>
          h(
            "tr",
            { "data-key": d.id },
            h("td", {}, d.name, d.primary ? null : h("span", { class: "sub" }, ` ${t.scan.notPrimary}`)),
            h("td", {}, sources.get(d.source_id) ?? d.source_id),
            h(
              "td",
              {},
              h("span", { class: `pill pill-${DOC_TONE[d.status] ?? "muted"}` }, t.scan.docStatus[d.status] ?? d.status),
              d.skip_reason ? h("span", { class: "sub" }, ` ${t.skipReason[d.skip_reason] ?? d.skip_reason}`) : null,
              d.detail ? h("span", { class: "sub" }, ` · ${d.detail}`) : null,
            ),
          ),
        ),
      ),
    ),
    ),
  );
}

export function scanPanel(ctx: Ctx): HTMLElement | null {
  const caps = ctx.o.capabilities;
  // Every role sees the scan state on a scanning instance; only roles that may scan get the button.
  if (!caps.scan_provider) return null;
  const scan = ctx.scan;
  const running = scanRunning(scan);
  const button = h("button", { type: "button", class: "button primary", disabled: running ? "" : undefined, "data-focus": "scan:start" }, running ? t.scan.running : t.scan.start);
  button.addEventListener("click", () => ctx.write.startScan("full", maskChoice(caps)));
  const ingest = h("button", { type: "button", class: "button", disabled: running ? "" : undefined, "data-focus": "scan:ingest", title: t.scan.ingestHint }, t.scan.ingest);
  ingest.addEventListener("click", () => ctx.write.startScan("ingest", null));
  const provider = caps.scan_provider === "fake" ? t.scan.providerFake : t.scan.providerModel(caps.scan_provider);
  const body: (HTMLElement | null)[] = [];
  if (!scan) {
    body.push(h("p", {}, t.scan.never));
  } else {
    body.push(
      h(
        "p",
        { class: "scan-line" },
        h("span", { class: "pill", "data-scan-state": scan.state }, t.scan.state[scan.state] ?? scan.state),
        ` ${t.scan.started(fmtDateTime(scan.started_at), scan.started_by)}`,
        scan.finished_at ? ` · ${t.scan.finished(fmtDateTime(scan.finished_at))}` : "",
      ),
    );
    if (scan.reason) body.push(h("p", { class: "pill pill-warn scan-reason" }, icon("warn"), scan.reason));
    if (scan.state === "ingested") body.push(ingested(ctx, scan));
    else if (scan.mode === "ingest" && scan.model_requested_by) body.push(h("p", { class: "sub" }, t.scan.modelStepBy(scan.model_requested_by, scan.masking_choice ?? "")));
    body.push(steps(scan));
    body.push(chapterFindings(ctx));
    if (scan.state !== "ingested") body.push(h("p", { class: "sub" }, t.scan.usage(scan.llm_calls, scan.cached_calls, scan.input_tokens + scan.output_tokens, scan.token_budget, scan.failed_calls, scan.cost_usd)));
    if (scan.sources.some((s) => s.state === "failed" || s.check_ok === false)) {
      body.push(...scan.sources.filter((s) => s.state === "failed" || s.check_ok === false).map((s) => h("p", { class: "pill pill-warn" }, icon("warn"), t.scan.sourceFailed(s.label, s.stop_code ?? ""))));
    }
    body.push(maskingReport(scan.masking, new Map(scan.documents.map((d) => [d.id, d.name]))) ?? h("span", {}));
    body.push(documents(scan, running));
  }
  return h(
    "section",
    { class: "dash-scan card", id: "scan-panel", "aria-live": "polite", "aria-busy": running ? "true" : "false" },
    h("div", { class: "card-head" }, h("h2", {}, t.scan.title), caps.start_scan ? h("div", { class: "row-actions" }, ingest, button) : null),
    h("p", { class: "muted" }, provider),
    maskingChoice(caps),
    ...body,
  );
}
