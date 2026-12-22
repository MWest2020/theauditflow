// Organisation style (owner): display name, logo, primary colour per theme. The contrast check is the
// API's (POST /style/check, the same code that refuses a save); this page shows its answer live.
import type { components } from "./api";
import { api } from "./client";
import { crumbs, status, type Ctx, type Flash } from "./components";
import { h, icon } from "./dom";
import { href } from "./router";
import { t } from "./strings";

type S = components["schemas"];
export type StyleHooks = { styleChanged(flash: Flash): Promise<void>; announce(text: string): void };

const HEX = /^#[0-9a-fA-F]{6}$/;
const MAX = 200 * 1024;

function contrastBox(theme: "light" | "dark", colour: string | null | undefined, derived: boolean, pairs: S["ContrastPair"][]): HTMLElement {
  const swatch = h("span", { class: "swatch" });
  if (colour) swatch.style.setProperty("background", colour);
  return h(
    "div",
    { class: "contrast" },
    h("p", { class: "contrast-head" }, swatch, theme === "light" ? t.style.light : t.style.dark, h("span", { class: "hex" }, (colour ?? "").toUpperCase(), derived && theme === "dark" ? t.style.derived : "")),
    h(
      "ul",
      {},
      ...pairs
        .filter((p) => p.theme === theme)
        .map((p) => h("li", { "data-ok": String(p.ok) }, icon(p.ok ? "check" : "cross"), h("span", {}, t.style.pair(p.pair)), h("span", { class: "ratio" }, `${p.ratio.toFixed(1)}:1`))),
    ),
  );
}

function previewPane(theme: "light" | "dark", name: string, accent: string | null | undefined, ink: string | null | undefined, logo: string | null | undefined): HTMLElement {
  const frame = h(
    "div",
    { class: "preview-frame theme-scope", "data-theme": theme },
    h(
      "div",
      { class: "pv-top" },
      h("span", { class: "brand" }, logo ? h("img", { class: "org-logo", src: logo, alt: "" }) : h("span", { class: "mark", "aria-hidden": "true" }), h("span", { class: "brand-text" }, h("span", { class: "name" }, name))),
      h("span", { class: "nav" }, h("a", { "aria-current": "page" }, t.nav.overview), h("a", {}, t.nav.dashboard)),
    ),
    h(
      "div",
      { class: "pv-body" },
      h("div", { class: "pv-row" }, h("span", { class: "button primary" }, t.style.previewButton), h("span", { class: "button" }, t.style.previewSecondary)),
      h("div", { class: "card" }, h("a", {}, t.style.previewLink)),
    ),
  );
  // Only custom properties, through the CSSOM (the page's CSP allows no inline style attributes).
  if (accent) frame.style.setProperty("--accent", accent);
  if (ink) frame.style.setProperty("--accent-ink", ink);
  return h("div", {}, h("p", { class: "preview-label" }, theme === "light" ? t.style.light : t.style.dark), frame);
}

export function styleView(ctx: Ctx, hooks: StyleHooks): HTMLElement {
  const st = ctx.o.style;
  const ws = ctx.ws;
  const flashBox = h("div", {}, status(ctx.flash));
  const setFlash = (f: Flash): void => {
    flashBox.replaceChildren(status(f));
    hooks.announce(f.text);
  };

  // ---- name ----
  const name = h("input", { type: "text", id: "style-name", maxlength: "80", value: st?.display_name ?? ctx.o.workspace_name, "aria-describedby": "style-name-hint" }) as HTMLInputElement;

  // ---- logo ----
  const file = h("input", { type: "file", id: "style-logo", class: "vh", accept: "image/png,image/jpeg,image/svg+xml" }) as HTMLInputElement;
  const logoError = h("p", { class: "field-error", role: "alert" });
  const well = (url: string | null | undefined): HTMLElement =>
    h("span", { class: "logo-well" }, ...["light", "dark"].map(() => h("span", {}, url ? h("img", { class: "org-logo", src: url, alt: "" }) : h("span", { class: "none" }, "—"))));
  const remove = h("button", { type: "button", class: "button small", hidden: st?.logo_url ? undefined : "" }, t.style.remove);
  file.addEventListener("change", () => {
    const f = file.files?.[0];
    logoError.textContent = "";
    if (!f) return;
    if (!["image/png", "image/jpeg", "image/svg+xml"].includes(f.type)) {
      logoError.textContent = t.style.wrongType;
      return;
    }
    if (f.size > MAX) {
      logoError.textContent = t.style.tooLarge(f.name, Math.ceil(f.size / 1024));
      return;
    }
    const reader = new FileReader();
    reader.addEventListener("load", async () => {
      const data = String(reader.result ?? "").split(",", 2)[1] ?? "";
      const { response, error } = await api.PUT("/v1/workspaces/{workspace_id}/style/logo", {
        params: { path: { workspace_id: ws } },
        body: { content_type: f.type as "image/png" | "image/jpeg" | "image/svg+xml", data_base64: data },
      });
      if (!response.ok) {
        const detail = (error as { detail?: string } | undefined)?.detail;
        logoError.textContent = detail ? `${t.style.logoFailed} ${detail}` : t.style.logoFailed;
        return;
      }
      await hooks.styleChanged({ text: t.style.logoSaved });
    });
    reader.readAsDataURL(f);
  });
  remove.addEventListener("click", async () => {
    const { response } = await api.DELETE("/v1/workspaces/{workspace_id}/style/logo", { params: { path: { workspace_id: ws } } });
    if (!response.ok) {
      logoError.textContent = t.style.logoFailed;
      return;
    }
    await hooks.styleChanged({ text: t.style.logoRemoved });
  });

  // ---- colour ----
  const start = (st?.accent ?? "#175e59").toUpperCase();
  const picker = h("input", { type: "color", id: "style-colour-pick", value: start.toLowerCase(), "aria-label": t.style.colourLabel }) as HTMLInputElement;
  const hex = h("input", { type: "text", id: "style-colour", value: st?.accent ? start : "", placeholder: "#175E59", maxlength: "7", autocomplete: "off", spellcheck: "false", "aria-describedby": "style-colour-hint style-colour-error" }) as HTMLInputElement;
  const ownDark = h("input", { type: "checkbox", id: "style-own-dark" }) as HTMLInputElement;
  if (st?.accent && !st.accent_dark_derived) ownDark.checked = true;
  const darkStart = (st?.accent_dark ?? "#6fc2ba").toUpperCase();
  const darkPicker = h("input", { type: "color", id: "style-dark-pick", value: darkStart.toLowerCase(), "aria-label": t.style.darkLabel }) as HTMLInputElement;
  const darkHex = h("input", { type: "text", id: "style-dark", value: ownDark.checked ? darkStart : "", placeholder: "#6FC2BA", maxlength: "7", autocomplete: "off", spellcheck: "false" }) as HTMLInputElement;
  const darkRow = h("div", { class: "field", hidden: ownDark.checked ? undefined : "" }, h("label", { for: "style-dark" }, t.style.darkLabel), h("div", { class: "colour-row" }, darkPicker, darkHex));
  const colourError = h("p", { class: "field-error", id: "style-colour-error", role: "alert", tabindex: "-1" });
  const report = h("div", { class: "stack" });
  const preview = h("div", { class: "preview-panes" });
  const save = h("button", { type: "submit", class: "button primary", "data-focus": "style:save", "aria-describedby": "style-save-note" }, t.style.save) as HTMLButtonElement;
  const saveNote = h("span", { class: "hint", id: "style-save-note", "aria-live": "polite" });

  const current = (): { accent: string | null; accent_dark: string | null } => ({
    accent: HEX.test(hex.value.trim()) ? hex.value.trim() : null,
    accent_dark: ownDark.checked && HEX.test(darkHex.value.trim()) ? darkHex.value.trim() : null,
  });

  let seq = 0;
  async function recheck(): Promise<void> {
    const mine = ++seq;
    const raw = hex.value.trim();
    const badHex = (raw !== "" && !HEX.test(raw)) || (ownDark.checked && darkHex.value.trim() !== "" && !HEX.test(darkHex.value.trim()));
    hex.setAttribute("aria-invalid", raw !== "" && !HEX.test(raw) ? "true" : "false");
    const logo = ctx.o.style?.logo_url;
    if (badHex) {
      colourError.textContent = t.style.badHex;
      save.setAttribute("aria-disabled", "true");
      saveNote.textContent = t.style.fixFirst;
      return;
    }
    const body = current();
    if (!body.accent) {
      colourError.textContent = "";
      report.replaceChildren();
      preview.replaceChildren(previewPane("light", name.value, null, null, logo), previewPane("dark", name.value, null, null, logo));
      save.setAttribute("aria-disabled", "false");
      saveNote.textContent = "";
      return;
    }
    const { data } = await api.POST("/v1/workspaces/{workspace_id}/style/check", { params: { path: { workspace_id: ws } }, body: { display_name: "", ...body } });
    if (mine !== seq || !data) return;
    const failing = data.pairs.filter((p) => !p.ok);
    const worst = failing.reduce<S["ContrastPair"] | null>((a, p) => (!a || p.ratio < a.ratio ? p : a), null);
    colourError.textContent = worst ? t.style.refused((worst.theme === "light" ? data.accent : data.accent_dark) ?? "", worst.theme, worst.ratio.toFixed(1), worst.pair) : "";
    hex.setAttribute("aria-invalid", data.pairs.some((p) => !p.ok && p.theme === "light") ? "true" : "false");
    report.replaceChildren(contrastBox("light", data.accent, false, data.pairs), contrastBox("dark", data.accent_dark, !body.accent_dark, data.pairs));
    const ink = (theme: "light" | "dark") => data.pairs.find((p) => p.theme === theme && p.pair.startsWith("text"))?.foreground;
    preview.replaceChildren(previewPane("light", name.value, data.accent, ink("light"), logo), previewPane("dark", name.value, data.accent_dark, ink("dark"), logo));
    save.setAttribute("aria-disabled", data.ok ? "false" : "true");
    saveNote.textContent = data.ok ? "" : t.style.fixFirst;
  }
  let timer: number | null = null;
  const soon = (): void => {
    if (timer !== null) window.clearTimeout(timer);
    timer = window.setTimeout(() => void recheck(), 200);
  };
  picker.addEventListener("input", () => {
    hex.value = picker.value.toUpperCase();
    soon();
  });
  hex.addEventListener("input", () => {
    if (HEX.test(hex.value.trim())) picker.value = hex.value.trim().toLowerCase();
    soon();
  });
  darkPicker.addEventListener("input", () => {
    darkHex.value = darkPicker.value.toUpperCase();
    soon();
  });
  darkHex.addEventListener("input", () => {
    if (HEX.test(darkHex.value.trim())) darkPicker.value = darkHex.value.trim().toLowerCase();
    soon();
  });
  ownDark.addEventListener("change", () => {
    darkRow.hidden = !ownDark.checked;
    if (ownDark.checked && !darkHex.value) darkHex.value = darkPicker.value.toUpperCase();
    soon();
  });
  name.addEventListener("input", soon);

  const reset = h("button", { type: "button", class: "button" }, t.style.useDefault);
  reset.addEventListener("click", () => {
    hex.value = "";
    ownDark.checked = false;
    darkRow.hidden = true;
    void recheck();
  });

  const form = h(
    "form",
    { class: "style-grid" },
    h(
      "div",
      { class: "stack" },
      h(
        "section",
        { class: "card" },
        h("h2", {}, t.style.nameLogo),
        h("div", { class: "field" }, h("label", { for: "style-name" }, t.style.displayName), h("span", { class: "hint", id: "style-name-hint" }, t.style.displayNameHint), name),
        h(
          "div",
          { class: "field" },
          h("span", { class: "label-like strong" }, t.style.logo),
          h("div", { class: "logo-row" }, well(st?.logo_url), file, h("label", { for: "style-logo", class: "button small" }, icon("upload"), st?.logo_url ? t.style.replace : t.style.upload), remove),
          h("p", { class: "hint" }, st?.logo_url ? t.style.logoHint : `${t.style.noLogo} ${t.style.logoHint}`),
          logoError,
        ),
      ),
      h(
        "section",
        { class: "card" },
        h("h2", {}, t.style.colour),
        h("p", { class: "muted" }, t.style.colourIntro),
        h("div", { class: "field" }, h("label", { for: "style-colour" }, t.style.colourLabel), h("span", { class: "hint", id: "style-colour-hint" }, t.style.colourHint), h("div", { class: "colour-row" }, picker, hex), colourError),
        report,
        h("p", { class: "hint" }, t.style.darkIntro),
        h("label", { class: "check-inline", for: "style-own-dark" }, ownDark, t.style.darkOwn),
        darkRow,
      ),
      h("div", { class: "form-actions" }, save, reset, saveNote),
    ),
    h("section", { class: "card style-preview" }, h("h2", {}, t.style.preview), h("p", { class: "hint" }, t.style.previewLead), preview),
  );
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (save.getAttribute("aria-disabled") === "true") {
      colourError.focus();
      hooks.announce(t.style.fixFirst);
      return;
    }
    const { response, error } = await api.PUT("/v1/workspaces/{workspace_id}/style", { params: { path: { workspace_id: ws } }, body: { display_name: name.value.trim(), ...current() } });
    if (!response.ok) {
      const detail = (error as { detail?: string } | undefined)?.detail;
      setFlash({ text: detail ? `${t.style.failed} ${detail}` : t.style.failed, error: true });
      return;
    }
    await hooks.styleChanged({ text: t.style.saved });
  });
  void recheck();
  return h(
    "div",
    { class: "view view-style" },
    crumbs([t.nav.overview, href(["overview"])], [t.style.title, null]),
    h("header", { class: "page-head" }, h("p", { class: "eyebrow" }, t.style.eyebrow), h("h1", { tabindex: "-1" }, t.style.title), h("p", { class: "muted" }, t.style.lead(st?.display_name ?? ctx.o.workspace_name))),
    flashBox,
    form,
  );
}
