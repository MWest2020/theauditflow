// The page may reach the API only through the generated client (src/client.ts).
import { readdirSync, readFileSync } from "node:fs";

const banned = /\b(fetch|XMLHttpRequest|WebSocket|EventSource|sendBeacon|importScripts)\b\s*\(|new\s+(XMLHttpRequest|WebSocket|EventSource)\b|\.innerHTML\s*=|insertAdjacentHTML|document\.write/;
const bad = [];
for (const f of readdirSync("src")) {
  if (!f.endsWith(".ts") || f === "client.ts" || f.endsWith(".d.ts")) continue;
  readFileSync(`src/${f}`, "utf8").split("\n").forEach((line, i) => {
    if (banned.test(line)) bad.push(`web/src/${f}:${i + 1}: ${line.trim()}`);
  });
}
if (bad.length) {
  console.error("network call or HTML injection outside the generated client:\n" + bad.join("\n"));
  process.exit(1);
}
console.log("web: calls ok");
