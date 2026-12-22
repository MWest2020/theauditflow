// DOM helpers. Everything on the page is built with these; no HTML strings, no inline styles.

export type Child = Node | string | null | undefined | false;
type Attrs = Record<string, string | undefined | false>;

function fill(el: Element, attrs: Attrs, children: Child[]): void {
  for (const [k, v] of Object.entries(attrs)) if (v !== undefined && v !== false) el.setAttribute(k, v);
  for (const c of children) {
    if (c === null || c === undefined || c === false) continue;
    el.append(typeof c === "string" ? document.createTextNode(c) : c);
  }
}

export function h(tag: string, attrs: Attrs = {}, ...children: Child[]): HTMLElement {
  const el = document.createElement(tag);
  fill(el, attrs, children);
  return el;
}

export function s(tag: string, attrs: Attrs = {}, ...children: Child[]): SVGElement {
  const el = document.createElementNS("http://www.w3.org/2000/svg", tag);
  fill(el, attrs, children);
  return el;
}

/** Text for screen readers only. */
export const vh = (text: string): HTMLElement => h("span", { class: "vh" }, text);

type Shape = { d: string; fill?: boolean; cut?: boolean; dash?: boolean };

// 16 px grid, 1.5 px stroke, currentColor. "cut" draws in the surface colour on top of a filled shape.
const ICONS: Record<string, Shape[]> = {
  conform: [{ d: "M8 1.75a6.25 6.25 0 1 0 0 12.5a6.25 6.25 0 0 0 0-12.5z" }, { d: "M5.2 8.3l1.9 1.9 3.7-4.1" }],
  minor: [{ d: "M8 2.25l6.25 11H1.75z" }, { d: "M8 6.5v3.2M8 11.4v.1" }],
  major: [{ d: "M5.3 1.5h5.4l3.8 3.8v5.4l-3.8 3.8H5.3l-3.8-3.8V5.3z", fill: true }, { d: "M8 4.6v4.2M8 11.2v.1", cut: true }],
  unclear_interview: [
    { d: "M8 1.75a6.25 6.25 0 1 0 0 12.5a6.25 6.25 0 0 0 0-12.5z" },
    { d: "M6.2 6.4a1.85 1.85 0 1 1 2.7 1.65c-.6.3-.9.7-.9 1.3M8 11.5v.1" },
  ],
  not_applicable: [{ d: "M8 1.75a6.25 6.25 0 1 0 0 12.5a6.25 6.25 0 0 0 0-12.5z" }, { d: "M5.2 8h5.6" }],
  not_assessed: [{ d: "M8 1.75a6.25 6.25 0 1 0 0 12.5a6.25 6.25 0 0 0 0-12.5z", dash: true }],
  contradiction: [{ d: "M3 6h10M3 10h10M10.6 3.2L5.4 12.8" }],
  document: [{ d: "M3.75 1.75h5.5l3 3v9.5h-8.5z" }, { d: "M9.25 1.75v3h3M6 8.5h4M6 11h4" }],
  interview: [{ d: "M2.25 2.75h11.5v8H7.5l-3.25 2.75V10.75h-2z" }],
  decision: [{ d: "M8 1.75a6.25 6.25 0 1 0 0 12.5a6.25 6.25 0 0 0 0-12.5z" }, { d: "M8 4.5V8l2.4 1.6" }],
  folder: [{ d: "M1.75 3.75h4.5l1.5 1.75h6.5v7.75H1.75z" }, { d: "M1.75 7h12.5" }],
  lock: [{ d: "M3.75 7.25h8.5v6.5h-8.5z" }, { d: "M5.5 7.25V5.4a2.5 2.5 0 0 1 5 0v1.85" }],
  warn: [{ d: "M8 2.25l6.25 11H1.75z", fill: true }, { d: "M8 6.5v3.2M8 11.4v.1", cut: true }],
  chevron: [{ d: "M6 3.5l4.5 4.5L6 12.5" }],
  check: [{ d: "M3 8.5l3.2 3.2L13 4.5" }],
  cross: [{ d: "M4 4l8 8M12 4l-8 8" }],
  verdict_in_control: [{ d: "M8 1.25a6.75 6.75 0 1 0 0 13.5a6.75 6.75 0 0 0 0-13.5z", fill: true }, { d: "M4.9 8.3l2.1 2.1 4.1-4.6", cut: true }],
  verdict_not_yet: [{ d: "M8 1.25a6.75 6.75 0 1 0 0 13.5a6.75 6.75 0 0 0 0-13.5z", fill: true }, { d: "M5.6 5.6l4.8 4.8M10.4 5.6l-4.8 4.8", cut: true }],
  verdict_unknown: [{ d: "M8 1.75a6.25 6.25 0 1 0 0 12.5a6.25 6.25 0 0 0 0-12.5z", dash: true }, { d: "M6.2 6.4a1.85 1.85 0 1 1 2.7 1.65c-.6.3-.9.7-.9 1.3M8 11.5v.1" }],
  members: [{ d: "M5.75 7a2.25 2.25 0 1 0 0-4.5a2.25 2.25 0 0 0 0 4.5z" }, { d: "M1.75 13.25c0-2.2 1.8-3.75 4-3.75s4 1.55 4 3.75" }, { d: "M10.5 2.9a2.25 2.25 0 0 1 0 3.9M11.6 9.7c1.6.4 2.65 1.75 2.65 3.55" }],
  style: [{ d: "M8 1.9c2.4 2.9 4.25 5 4.25 7.3a4.25 4.25 0 0 1-8.5 0C3.75 6.9 5.6 4.8 8 1.9z" }],
  log: [{ d: "M5.5 4h8M5.5 8h8M5.5 12h8M2.5 4h.1M2.5 8h.1M2.5 12h.1" }],
  signout: [{ d: "M6.25 2.25h-3.5v11.5h3.5" }, { d: "M6.5 8h7M10.75 5.25L13.5 8l-2.75 2.75" }],
  plus: [{ d: "M8 3v10M3 8h10" }],
  calendar: [{ d: "M2.25 3.75h11.5v10h-11.5z" }, { d: "M2.25 6.75h11.5M5.25 2v3M10.75 2v3" }],
  download: [{ d: "M8 2.25v8M4.75 7.25L8 10.5l3.25-3.25M2.75 13.25h10.5" }],
  upload: [{ d: "M8 10.5v-8M4.75 5.5L8 2.25l3.25 3.25M2.75 13.25h10.5" }],
  edit: [{ d: "M2.75 13.25l.6-2.9 7.6-7.6 2.3 2.3-7.6 7.6z" }],
};

export function icon(name: string): SVGElement | null {
  const shapes = ICONS[name];
  if (!shapes) return null;
  return s(
    "svg",
    { class: `icon icon-${name}`, viewBox: "0 0 16 16", width: "16", height: "16", "aria-hidden": "true", focusable: "false" },
    ...shapes.map((p) => s("path", { d: p.d, class: p.fill ? "i-fill" : p.cut ? "i-cut" : p.dash ? "i-dash" : "i-line" })),
  );
}

/** Priority as a three-bar signal: shape, not hue. */
export function prioGlyph(priority: string): SVGElement {
  const lit: Record<string, number> = { high: 3, medium: 2, low: 1, none: 0 };
  const on = lit[priority] ?? 0;
  const bars: [string, string, string][] = [
    ["2", "9", "5"],
    ["6.5", "5.5", "8.5"],
    ["11", "2", "12"],
  ];
  return s(
    "svg",
    { class: "icon prio-glyph", viewBox: "0 0 16 16", width: "16", height: "16", "aria-hidden": "true", focusable: "false" },
    ...bars.map(([x, y, height], i) => s("rect", { x, y, width: "3", height, rx: "0.75", class: i < on ? "bar-on" : "bar-off" })),
  );
}
