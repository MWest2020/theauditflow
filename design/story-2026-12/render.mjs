// Renders the story mockups in this folder to PNG, checks them, and builds one contact sheet per chapter.
//
//   PLAYWRIGHT=/path/to/node_modules/playwright/index.mjs node design/story-2026-12/render.mjs [prefix]
//
// Each mockup declares its own shots, so no list here needs editing:
//   <meta name="shots" content="1280:light 390:light 1280:dark">       widths and themes
//   <meta name="states" content="default chat=open step=2">            query strings, one shot set each
//   <meta name="print" content="a4 4">                                  also print to PDF, fail above 4 pages
// The product name is never written in a mockup: `{{DISPLAY_NAME}}` is filled in here, from the
// DISPLAY_NAME environment variable or the default in src/theauditflow/config.py, as the API does.
// Output: out/png/<name>[-<state>]-<width>-<theme>.png, out/sheets/<chapter>.png, out/print/<name>.pdf.
import { readFileSync, writeFileSync, mkdirSync, readdirSync, copyFileSync, rmSync } from "node:fs";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const repo = join(here, "..", "..");
const out = process.env.OUT || join(here, "out");
const { chromium } = await import(process.env.PLAYWRIGHT || "playwright");
const only = process.argv[2] || "";

const configured = readFileSync(join(repo, "src/theauditflow/config.py"), "utf-8").match(/DEFAULT_DISPLAY_NAME = "([^"]+)"/);
const displayName = process.env.DISPLAY_NAME || (configured && configured[1]) || "Product";

// Build: copy every file with the name filled in, so file:// links between mockups keep working.
const build = join(out, "build");
rmSync(build, { recursive: true, force: true });
mkdirSync(build, { recursive: true });
for (const d of ["png", "sheets", "print"]) mkdirSync(join(out, d), { recursive: true });
const pages = [];
for (const f of readdirSync(here)) {
  if (/\.(html|css|js|svg)$/.test(f)) {
    const text = readFileSync(join(here, f), "utf-8").replaceAll("{{DISPLAY_NAME}}", displayName);
    writeFileSync(join(build, f), text);
    if (f.endsWith(".html") && !f.startsWith("_")) pages.push(f);
  } else if (/\.(png|jpg)$/.test(f)) copyFileSync(join(here, f), join(build, f));
}

const meta = (html, name) => (html.match(new RegExp(`<meta name="${name}" content="([^"]*)"`)) || [])[1];
const browser = await chromium.launch({ executablePath: process.env.CHROME || undefined });
const problems = [];
const made = [];
for (const file of pages.sort()) {
  const base = file.replace(/\.html$/, "");
  if (only && !base.startsWith(only)) continue;
  const html = readFileSync(join(build, file), "utf-8");
  const shots = (meta(html, "shots") || "1280:light 390:light").split(/\s+/).map((s) => s.split(":"));
  const states = (meta(html, "states") || "default").split(/\s+/);
  for (const state of states) {
    for (const [w, theme] of shots) {
      const width = Number(w);
      const tag = `${base}${state === "default" ? "" : "-" + state.replace(/[=&]/g, "-")}-${width}-${theme}`;
      const ctx = await browser.newContext({ viewport: { width, height: 900 }, colorScheme: theme, deviceScaleFactor: 1, hasTouch: width < 640, isMobile: width < 640 });
      const page = await ctx.newPage();
      page.on("console", (m) => { if (m.type() === "error") problems.push(`${tag}: console ${m.text()}`); });
      page.on("pageerror", (e) => problems.push(`${tag}: ${e.message}`));
      const q = `theme=${theme}${state === "default" ? "" : "&" + state}`;
      await page.goto(`file://${join(build, file)}?${q}`);
      const m = await page.evaluate(() => ({
        sw: document.documentElement.scrollWidth,
        h1: document.querySelectorAll("h1").length,
        small: [...document.querySelectorAll("main a, main button, header a, header button, nav a, nav button, aside a, aside button, main input, main summary")]
          .filter((e) => { const r = e.getBoundingClientRect(); return r.width && r.height < 43.5 && !e.closest("[data-mock-ok], .quote, figcaption, p, li.inline, .sheet"); })
          .map((e) => `${e.tagName}:${Math.round(e.getBoundingClientRect().height)} "${e.textContent.trim().slice(0, 24)}"`),
        leftover: document.body.innerHTML.includes("{{"),
      }));
      if (m.sw > width) problems.push(`${tag}: horizontal scroll (${m.sw} px)`);
      if (m.h1 !== 1 && !html.includes('data-mock="flow"')) problems.push(`${tag}: ${m.h1} h1`);
      if (width < 640 && m.small.length) problems.push(`${tag}: targets under 44 px: ${[...new Set(m.small)].slice(0, 6).join(" | ")}`);
      if (m.leftover) problems.push(`${tag}: unfilled placeholder`);
      await page.screenshot({ path: join(out, "png", `${tag}.png`), fullPage: true });
      made.push(tag);
      await ctx.close();
    }
    const print = meta(html, "print");
    if (print) {
      const max = Number(print.split(/\s+/)[1] || 4);
      const ctx = await browser.newContext({ colorScheme: "light" });
      const page = await ctx.newPage();
      await page.goto(`file://${join(build, file)}?theme=light${state === "default" ? "" : "&" + state}`);
      const pdf = join(out, "print", `${base}${state === "default" ? "" : "-" + state.replace(/[=&]/g, "-")}.pdf`);
      await page.pdf({ path: pdf, format: "A4", printBackground: true, preferCSSPageSize: true });
      const n = (readFileSync(pdf, "latin1").match(/\/Type\s*\/Page[^s]/g) || []).length;
      if (n > max) problems.push(`${base}: prints to ${n} pages, more than ${max}`);
      console.log(`${base}${state === "default" ? "" : " " + state}: ${n} A4 pages`);
      await ctx.close();
    }
  }
}

// Contact sheets: one per chapter prefix (00, 01, ... or the part before the first dash).
const chapters = new Map();
for (const f of readdirSync(join(out, "png")).filter((f) => f.endsWith(".png")).sort()) {
  const key = f.split("-")[0];
  if (!chapters.has(key)) chapters.set(key, []);
  chapters.get(key).push(f);
}
for (const [key, files] of chapters) {
  if (only && !key.startsWith(only.split("-")[0])) continue;
  const cells = files.map((f) => {
    const narrow = /-390-/.test(f);
    return `<figure class="${narrow ? "n" : "w"}"><div class="img"><img src="file://${join(out, "png", f)}"></div><figcaption>${f.replace(/\.png$/, "")}</figcaption></figure>`;
  }).join("");
  const sheet = `<!doctype html><meta charset="utf-8"><style>
    body{margin:0;padding:24px;background:#e9ebef;font:13px/1.4 system-ui,sans-serif;color:#15181c}
    h1{font-size:18px;margin:0 0 16px}
    .grid{display:flex;flex-wrap:wrap;gap:16px;align-items:flex-start}
    figure{margin:0;background:#fff;border:1px solid #c9ced6;border-radius:6px;padding:8px}
    figure.w{width:420px} figure.n{width:170px}
    .img{max-height:760px;overflow:hidden;border:1px solid #d7dbe1}
    img{display:block;width:100%}
    figcaption{margin-top:6px;color:#48515c;font-size:12px;overflow-wrap:anywhere}
  </style><h1>Story previews · ${key} · ${files.length} screens · tall screens cut at the sheet, see the PNG for all of it</h1><div class="grid">${cells}</div>`;
  const path = join(out, "build", `_sheet-${key}.html`);
  writeFileSync(path, sheet);
  const ctx = await browser.newContext({ viewport: { width: 1360, height: 800 } });
  const page = await ctx.newPage();
  await page.goto(`file://${path}`);
  await page.waitForLoadState("load");
  await page.screenshot({ path: join(out, "sheets", `${key}.png`), fullPage: true });
  await ctx.close();
}
await browser.close();
console.log(`${made.length} shots`);
console.log(problems.length ? problems.join("\n") : "checks: no horizontal scroll, one h1 each, targets 44 px at 390, names filled in");
process.exitCode = problems.length ? 1 : 0;
