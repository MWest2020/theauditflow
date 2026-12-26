// Scan panel on the dashboard: start a scan, follow its steps, see every document's status and errors.
// All numbers and states come from /v1/scans; the panel only renders them.
import type { components } from "./api";
import { fmtDateTime, type Ctx } from "./components";
import { h, icon } from "./dom";
import { t } from "./strings";
import { maskingReport } from "./view-masking";

export type ScanStatus = components["schemas"]["ScanStatus"];

const RUNNING = new Set(["queued", "running"]);
const DOC_TONE: Record<string, string> = { read: "ok", unreadable: "warn", skipped: "muted", failed: "warn", queued: "muted", reading: "muted" };

export function scanRunning(scan: ScanStatus | null): boolean {
  return !!scan && RUNNING.has(scan.state);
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

function documents(scan: ScanStatus, open: boolean): HTMLElement {
  const sources = new Map(scan.sources.map((s) => [s.id, s.label]));
  const problems = scan.documents.filter((d) => d.status !== "read").length;
  return h(
    "details",
    { class: "scan-docs", open: open ? "" : undefined },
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
  button.addEventListener("click", () => ctx.write.startScan());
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
    body.push(steps(scan));
    body.push(h("p", { class: "sub" }, t.scan.usage(scan.llm_calls, scan.cached_calls, scan.input_tokens + scan.output_tokens, scan.token_budget, scan.failed_calls)));
    if (scan.sources.some((s) => s.state === "failed" || s.check_ok === false)) {
      body.push(...scan.sources.filter((s) => s.state === "failed" || s.check_ok === false).map((s) => h("p", { class: "pill pill-warn" }, icon("warn"), t.scan.sourceFailed(s.label, s.stop_code ?? ""))));
    }
    body.push(maskingReport(scan.masking, new Map(scan.documents.map((d) => [d.id, d.name]))) ?? h("span", {}));
    body.push(documents(scan, running));
  }
  return h(
    "section",
    { class: "dash-scan card", id: "scan-panel", "aria-live": "polite", "aria-busy": running ? "true" : "false" },
    h("div", { class: "card-head" }, h("h2", {}, t.scan.title), caps.start_scan ? button : null),
    h("p", { class: "muted" }, provider),
    ...body,
  );
}
