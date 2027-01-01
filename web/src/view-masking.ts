// Masking before the model (ADR 0014): the owner's on/off setting, the dictionary (always replaced) and
// the never-mask list (names the recogniser should leave), and a test field that masks a sample text
// without storing it or calling a model. Data comes from /v1; the API decides who may change what.
import type { components } from "./api";
import { api } from "./client";
import { crumbs, fmtDateTime, status, type Ctx, type Flash } from "./components";
import { h, icon } from "./dom";
import { href } from "./router";
import { t } from "./strings";

type S = components["schemas"];
const MODELS_DOC = "https://github.com/MWest2020/theauditflow/blob/main/docs/reference/models-and-tokens.md";
export type MaskingHooks = { announce(text: string): void };

const code = (error: unknown): string => String((error as { code?: unknown } | undefined)?.code ?? "");
const detail = (error: unknown): string => String((error as { detail?: unknown } | undefined)?.detail ?? "");

export function maskingView(ctx: Ctx, hooks: MaskingHooks): HTMLElement {
  const ws = ctx.ws;
  const flashBox = h("div", {});
  const setFlash = (f: Flash): void => {
    flashBox.replaceChildren(status(f));
    hooks.announce(f.text);
  };
  const settingBox = h("div", {}, h("p", { class: "loading" }, t.loading));
  const listsBox = h("div", {});
  const testBox = h("div", {});

  async function load(focus?: string): Promise<void> {
    const { data } = await api.GET("/v1/workspaces/{workspace_id}/masking", { params: { path: { workspace_id: ws } } });
    if (!data) {
      settingBox.replaceChildren(h("p", { class: "status status-error", role: "alert" }, t.loadFailed));
      return;
    }
    settingBox.replaceChildren(setting(data));
    listsBox.replaceChildren(...(data.may_edit ? [list(data, "dictionary"), list(data, "never_mask")] : [h("p", { class: "muted" }, t.mask.listsHidden)]));
    testBox.replaceChildren(data.may_edit ? tester() : h("span", {}));
    if (focus) document.querySelector<HTMLElement>(`[data-focus="${CSS.escape(focus)}"]`)?.focus();
  }

  function setting(info: S["MaskingInfo"]): HTMLElement {
    const box = h("input", { type: "checkbox", id: "masking-on", checked: info.enabled ? "" : undefined, disabled: info.may_switch ? undefined : "", "data-focus": "masking:switch" }) as HTMLInputElement;
    box.addEventListener("change", async () => {
      const { response, error } = await api.PUT("/v1/workspaces/{workspace_id}/masking", { params: { path: { workspace_id: ws } }, body: { enabled: box.checked } });
      if (!response.ok) {
        box.checked = !box.checked;
        return setFlash({ text: code(error) === "masking_unavailable" ? t.mask.unavailable : t.mask.failed, error: true });
      }
      setFlash({ text: box.checked ? t.mask.switchedOn : t.mask.switchedOff });
      await load("masking:switch");
    });
    return h(
      "section",
      { class: "card" },
      h("h2", {}, t.mask.settingTitle),
      h("label", { class: "check-inline", for: "masking-on" }, box, h("strong", {}, t.mask.setting)),
      h("p", { class: "muted" }, ...(info.enabled ? [t.mask.onLead] : [t.mask.offLead, " ", h("a", { href: MODELS_DOC, target: "_blank", rel: "noopener" }, t.mask.offProviderLink)])),
      info.may_switch ? null : h("p", { class: "sub" }, t.mask.ownerOnly),
      info.available ? null : h("p", { class: "pill pill-warn" }, icon("warn"), t.mask.unavailable),
      h("p", { class: "sub" }, t.mask.layers(info.patterns, info.recogniser || t.mask.noRecogniser, info.version)),
      h("p", { class: "aid" }, t.mask.notAnonymous),
    );
  }

  function list(info: S["MaskingInfo"], which: "dictionary" | "never_mask"): HTMLElement {
    const rows = which === "dictionary" ? info.dictionary : info.never_mask;
    const term = h("input", { type: "text", id: `${which}-term`, required: "", maxlength: "200", autocomplete: "off" }) as HTMLInputElement;
    const kind = h("input", { type: "text", id: `${which}-kind`, maxlength: "24", value: "ORG", autocomplete: "off" }) as HTMLInputElement;
    const pattern = h("input", { type: "checkbox", id: `${which}-pattern` }) as HTMLInputElement;
    const cs = h("input", { type: "checkbox", id: `${which}-cs` }) as HTMLInputElement;
    const form = h(
      "form",
      { class: "editor admin-form" },
      h("label", { for: `${which}-term` }, t.mask.term),
      term,
      ...(which === "dictionary"
        ? [
            h("label", { for: `${which}-kind` }, t.mask.kind),
            kind,
            h("p", { class: "sub" }, t.mask.kindHint),
            h("label", { class: "check-inline", for: `${which}-pattern` }, pattern, t.mask.pattern),
            h("label", { class: "check-inline", for: `${which}-cs` }, cs, t.mask.caseSensitive),
          ]
        : []),
      h("div", { class: "row-actions" }, h("button", { type: "submit", class: "button primary", "data-focus": `${which}:add` }, t.mask.add)),
    );
    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      const body = { list: which, term: term.value.trim(), kind: which === "dictionary" ? kind.value.trim() : "", pattern: pattern.checked, case_sensitive: cs.checked, whole_word: true };
      const { response, error } = await api.POST("/v1/workspaces/{workspace_id}/masking/entries", { params: { path: { workspace_id: ws } }, body });
      if (!response.ok) return setFlash({ text: detail(error) || t.mask.failed, error: true });
      setFlash({ text: t.mask.added });
      await load(`${which}:add`);
    });
    return h(
      "section",
      { class: "card" },
      h("h2", {}, which === "dictionary" ? t.mask.dictTitle : t.mask.neverTitle),
      h("p", { class: "muted" }, which === "dictionary" ? t.mask.dictLead : t.mask.neverLead),
      rows.length
        ? h(
            "div",
            { class: "table-wrap" },
            h(
              "table",
              { class: "table" },
              h("caption", { class: "vh" }, which === "dictionary" ? t.mask.dictTitle : t.mask.neverTitle),
              h("thead", {}, h("tr", {}, h("th", { scope: "col" }, t.mask.term), ...(which === "dictionary" ? [h("th", { scope: "col" }, t.mask.kind)] : []), h("th", { scope: "col" }, t.mask.added_by), h("th", { scope: "col" }, h("span", { class: "vh" }, t.mask.remove)))),
              h(
                "tbody",
                {},
                ...rows.map((r) => {
                  const del = h("button", { type: "button", class: "button small", "aria-label": t.mask.removeLabel(r.term) }, t.mask.remove);
                  del.addEventListener("click", async () => {
                    const { response } = await api.DELETE("/v1/workspaces/{workspace_id}/masking/entries/{entry_id}", { params: { path: { workspace_id: ws, entry_id: r.id } } });
                    if (!response.ok) return setFlash({ text: t.mask.failed, error: true });
                    setFlash({ text: t.mask.removed });
                    await load(`${which}:add`);
                  });
                  return h(
                    "tr",
                    { "data-key": String(r.id) },
                    h("td", {}, h("code", {}, r.term), r.pattern ? h("span", { class: "sub" }, ` ${t.mask.isPattern}`) : null, r.case_sensitive ? h("span", { class: "sub" }, ` ${t.mask.isCase}`) : null),
                    ...(which === "dictionary" ? [h("td", {}, r.kind)] : []),
                    h("td", { class: "muted" }, `${r.created_by} · ${fmtDateTime(r.created_at)}`),
                    h("td", {}, del),
                  );
                }),
              ),
            ),
          )
        : h("p", { class: "empty" }, t.mask.empty),
      form,
    );
  }

  function tester(): HTMLElement {
    const area = h("textarea", { id: "masking-sample", rows: "6", maxlength: "20000" }) as HTMLTextAreaElement;
    const out = h("div", { "aria-live": "polite" });
    const form = h(
      "form",
      { class: "editor admin-form" },
      h("label", { for: "masking-sample" }, t.mask.testLabel),
      area,
      h("div", { class: "row-actions" }, h("button", { type: "submit", class: "button" }, t.mask.testRun)),
      out,
    );
    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      if (!area.value.trim()) return;
      const { data } = await api.POST("/v1/workspaces/{workspace_id}/masking/test", { params: { path: { workspace_id: ws } }, body: { text: area.value } });
      if (!data) return setFlash({ text: t.mask.failed, error: true });
      const counts = Object.entries(data.counts).map(([k, v]) => `${k} ${v}`).join(" · ");
      out.replaceChildren(h("h3", {}, t.mask.testResult), h("pre", { class: "masked-text" }, data.masked), h("p", { class: "sub" }, counts || t.mask.nothing), ...(data.note ? [h("p", { class: "muted" }, data.note)] : []));
    });
    return h("section", { class: "card" }, h("h2", {}, t.mask.testTitle), h("p", { class: "muted" }, t.mask.testLead), form);
  }

  void load();
  return h(
    "div",
    { class: "view view-admin" },
    crumbs([t.nav.dashboard, href(["dashboard"])], [t.mask.title, null]),
    h("header", { class: "page-head" }, h("h1", { tabindex: "-1" }, t.mask.title), h("p", { class: "muted" }, t.mask.lead)),
    flashBox,
    settingBox,
    listsBox,
    testBox,
  );
}

// The scan's masking report on the scan panel: counts only, never a value.
export function maskingReport(report: S["MaskingReport"] | null | undefined, names: Map<string, string>): HTMLElement | null {
  if (!report) return null;
  if (report.stopped) return h("p", { class: "pill pill-warn" }, icon("warn"), report.preview ? t.mask.previewStopped(report.stopped) : t.mask.stopped(report.stopped));
  const types = Object.entries(report.by_type).map(([k, v]) => h("li", {}, `${k}: ${v}`));
  const docs = Object.entries(report.by_document).map(([id, v]) => h("li", {}, `${names.get(id) ?? id}: ${v}`));
  return h(
    "details",
    { class: "scan-docs", "data-masking": report.preview ? "preview" : "on" },
    h("summary", {}, report.preview ? t.mask.previewSummary(report.placeholders) : t.mask.reportSummary(report.placeholders, report.refused_requests)),
    h("p", { class: "sub" }, t.mask.reportLead),
    h("h3", {}, t.mask.byType),
    h("ul", {}, ...types),
    h("h3", {}, t.mask.byDocument),
    h("ul", {}, ...docs),
    h("p", { class: "sub" }, t.mask.reportCounts(report.never_mask_used, report.unknown_references, report.unbracketed_restored, report.quotes_cut_by_placeholder, report.items_refused)),
  );
}

// "What the model saw" on a requirement: the cited passages masked next to the original, on request.
export function modelView(ctx: Ctx, key: string): HTMLElement {
  const body = h("div", {}, h("p", { class: "loading" }, t.loading));
  const box = h("details", { class: "rec-sec model-view" }, h("summary", {}, t.mask.sawTitle), body);
  let loaded = false;
  box.addEventListener("toggle", async () => {
    if (!(box as HTMLDetailsElement).open || loaded) return;
    loaded = true;
    const { data } = await api.GET("/v1/workspaces/{workspace_id}/requirements/{key}/model-view", { params: { path: { workspace_id: ctx.ws, key } } });
    if (!data) {
      body.replaceChildren(h("p", { class: "status status-error", role: "alert" }, t.loadFailed));
      return;
    }
    body.replaceChildren(
      h("p", { class: "muted" }, data.masked ? t.mask.sawLead : t.mask.sawUnmasked),
      ...(data.note ? [h("p", { class: "sub" }, data.note)] : []),
      ...data.passages.map((p) =>
        h(
          "div",
          { class: "saw-pair" },
          h("p", { class: "strong" }, `${p.document_name} · ${p.label}`),
          data.masked ? h("p", { class: "sub" }, t.mask.sawName(p.document_name_sent, p.label_sent)) : null,
          h("div", { class: "saw-cols" }, h("div", {}, h("h4", {}, t.mask.sawModel), h("pre", { class: "masked-text" }, p.masked)), h("div", {}, h("h4", {}, t.mask.sawOriginal), h("pre", { class: "masked-text" }, p.original))),
        ),
      ),
    );
  });
  return box;
}
