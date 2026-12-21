// Generated types must match openapi/openapi.json.
import { execFileSync } from "node:child_process";
import { readFileSync, mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

const out = join(mkdtempSync(join(tmpdir(), "gen-")), "api.d.ts");
execFileSync("npx", ["openapi-typescript", "../openapi/openapi.json", "-o", out], { stdio: "ignore" });
if (readFileSync(out, "utf8") !== readFileSync("src/api.d.ts", "utf8")) {
  console.error("web/src/api.d.ts is stale: run `npm run gen` in web/");
  process.exit(1);
}
console.log("web: generated types ok");
