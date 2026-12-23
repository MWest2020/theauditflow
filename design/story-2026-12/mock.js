// Shared helper for the story mockups. No dependencies. Load it in <head> without defer, so the theme is set before paint.
//   ?theme=dark|light  -> <html data-theme>
//   ?chat=open         -> <html data-chat="open">   (the chat panel; [data-chat-toggle] elements toggle it)
//   ?menu=open         -> <html data-menu="open">   (the chapter list at 390; [data-menu-toggle] toggles it)
//   ?state=…           -> <html data-state="…">     (page-specific states, style them with html[data-state="…"])
// It also injects the icon sprite, so pages write <svg class="icon" aria-hidden="true"><use href="#i-check"/></svg>.
(function () {
  var root = document.documentElement;
  var q = new URLSearchParams(location.search);
  ["theme", "chat", "menu", "state"].forEach(function (k) {
    if (q.get(k)) root.setAttribute("data-" + k, q.get(k));
  });

  // 16 px grid, 1.5 px stroke, currentColor (same shapes as web/src/dom.ts). f = filled, c = cut out of a filled shape, d = dashed.
  var L = 'fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"';
  var kinds = {
    l: L,
    d: L + ' stroke-dasharray="2 2.4"',
    f: 'fill="currentColor" stroke="currentColor" stroke-width="1" stroke-linejoin="round"',
    c: 'fill="none" stroke-width="1.6" stroke-linecap="round" style="stroke:var(--icon-cut,var(--surface))"',
  };
  var circle = "M8 1.75a6.25 6.25 0 1 0 0 12.5a6.25 6.25 0 0 0 0-12.5z";
  var icons = {
    // triage states
    conform: [["l", circle], ["l", "M5.2 8.3l1.9 1.9 3.7-4.1"]],
    minor: [["l", "M8 2.25l6.25 11H1.75z"], ["l", "M8 6.5v3.2M8 11.4v.1"]],
    major: [["f", "M5.3 1.5h5.4l3.8 3.8v5.4l-3.8 3.8H5.3l-3.8-3.8V5.3z"], ["c", "M8 4.6v4.2M8 11.2v.1"]],
    ask: [["l", circle], ["l", "M6.2 6.4a1.85 1.85 0 1 1 2.7 1.65c-.6.3-.9.7-.9 1.3M8 11.5v.1"]],
    na: [["l", circle], ["l", "M5.2 8h5.6"]],
    todo: [["d", circle]],
    contradiction: [["l", "M3 6h10M3 10h10M10.6 3.2L5.4 12.8"]],
    // chapter status and the three measures
    check: [["l", "M3 8.5l3.2 3.2L13 4.5"]],
    progress: [["l", circle], ["f", "M8 3.5a4.5 4.5 0 0 1 0 9z"]],
    decided: [["l", "M8 7.5a2.6 2.6 0 1 0 0-5.2a2.6 2.6 0 0 0 0 5.2z"], ["l", "M2.75 14c0-2.6 2.3-4.25 5.25-4.25S13.25 11.4 13.25 14"]],
    confirmed: [["l", "M8 1.5l5.25 1.9v4.1c0 3.1-2.1 5.5-5.25 6.9C4.85 13 2.75 10.6 2.75 7.5V3.4z"], ["l", "M5.6 7.9l1.7 1.7 3.2-3.5"]],
    // things
    document: [["l", "M3.75 1.75h5.5l3 3v9.5h-8.5z"], ["l", "M9.25 1.75v3h3M6 8.5h4M6 11h4"]],
    folder: [["l", "M1.75 3.75h4.5l1.5 1.75h6.5v7.75H1.75z"], ["l", "M1.75 7h12.5"]],
    lock: [["l", "M3.75 7.25h8.5v6.5h-8.5z"], ["l", "M5.5 7.25V5.4a2.5 2.5 0 0 1 5 0v1.85"]],
    calendar: [["l", "M2.25 3.75h11.5v10h-11.5z"], ["l", "M2.25 6.75h11.5M5.25 2v3M10.75 2v3"]],
    clock: [["l", circle], ["l", "M8 4.5V8l2.4 1.6"]],
    members: [["l", "M5.75 7a2.25 2.25 0 1 0 0-4.5a2.25 2.25 0 0 0 0 4.5z"], ["l", "M1.75 13.25c0-2.2 1.8-3.75 4-3.75s4 1.55 4 3.75"], ["l", "M10.5 2.9a2.25 2.25 0 0 1 0 3.9M11.6 9.7c1.6.4 2.65 1.75 2.65 3.55"]],
    note: [["l", "M2.75 2.75h10.5v7.5l-3 3h-7.5z"], ["l", "M10.25 13.25v-3h3M5.5 6h5M5.5 8.5h3"]],
    info: [["l", circle], ["l", "M8 7.4v3.6M8 5v.1"]],
    warn: [["f", "M8 2.25l6.25 11H1.75z"], ["c", "M8 6.5v3.2M8 11.4v.1"]],
    flag: [["l", "M3.5 14V2.25M3.5 2.75h8.75l-2 2.9 2 2.9H3.5"]],
    // actions
    ask_chat: [["l", "M2.25 2.75h11.5v8H7.5l-3.25 2.75V10.75h-2z"], ["l", "M5.5 5.75h5M5.5 8h3"]],
    send: [["l", "M2.25 8L13.5 2.75 10.5 13.5 8 9z"], ["l", "M8 9l5.5-6.25"]],
    chevron: [["l", "M6 3.5l4.5 4.5L6 12.5"]],
    caret: [["l", "M3.5 6l4.5 4.5L12.5 6"]],
    arrow: [["l", "M2.75 8h10.5M9.5 4.25L13.25 8 9.5 11.75"]],
    back: [["l", "M13.25 8H2.75M6.5 4.25L2.75 8l3.75 3.75"]],
    cross: [["l", "M4 4l8 8M12 4l-8 8"]],
    plus: [["l", "M8 3v10M3 8h10"]],
    download: [["l", "M8 2.25v8M4.75 7.25L8 10.5l3.25-3.25M2.75 13.25h10.5"]],
    edit: [["l", "M2.75 13.25l.6-2.9 7.6-7.6 2.3 2.3-7.6 7.6z"]],
    print: [["l", "M4.25 5.75v-3.5h7.5v3.5M4.25 11.25h-2v-5.5h11.5v5.5h-2"], ["l", "M4.25 9.25h7.5v4.5h-7.5z"]],
    search: [["l", "M7 2.5a4.5 4.5 0 1 0 0 9a4.5 4.5 0 0 0 0-9z"], ["l", "M10.4 10.4l3.1 3.1"]],
  };
  var sprite = '<svg xmlns="http://www.w3.org/2000/svg" width="0" height="0" style="position:absolute" aria-hidden="true" focusable="false">';
  Object.keys(icons).forEach(function (name) {
    sprite += '<symbol id="i-' + name.replace("_", "-") + '" viewBox="0 0 16 16">';
    icons[name].forEach(function (p) { sprite += "<path " + kinds[p[0]] + ' d="' + p[1] + '"/>'; });
    sprite += "</symbol>";
  });
  sprite += "</svg>";

  function toggle(attr, button) {
    var open = root.getAttribute(attr) !== "open";
    if (open) root.setAttribute(attr, "open"); else root.removeAttribute(attr);
    if (button && button.hasAttribute("aria-expanded")) button.setAttribute("aria-expanded", String(open));
  }
  document.addEventListener("DOMContentLoaded", function () {
    document.body.insertAdjacentHTML("afterbegin", sprite);
    document.querySelectorAll("[aria-expanded][data-menu-toggle]").forEach(function (b) { b.setAttribute("aria-expanded", String(root.getAttribute("data-menu") === "open")); });
    document.querySelectorAll("[aria-expanded][data-chat-toggle]").forEach(function (b) { b.setAttribute("aria-expanded", String(root.getAttribute("data-chat") === "open")); });
    document.addEventListener("click", function (e) {
      var t = e.target.closest("[data-chat-toggle], [data-menu-toggle]");
      if (!t) return;
      e.preventDefault();
      toggle(t.hasAttribute("data-chat-toggle") ? "data-chat" : "data-menu", t);
    });
  });
})();
