// Bundle the page: one script, one stylesheet, one HTML shell. No framework.
import { build } from "esbuild";
import { copyFileSync, mkdirSync, rmSync } from "node:fs";

rmSync("dist", { recursive: true, force: true });
mkdirSync("dist/assets", { recursive: true });
await build({
  entryPoints: ["src/main.ts"],
  bundle: true,
  minify: true,
  format: "esm",
  target: "es2022",
  outfile: "dist/assets/app.js",
  legalComments: "none",
});
copyFileSync("src/styles.css", "dist/assets/app.css");
copyFileSync("index.html", "dist/index.html");
console.log("web: built dist/");
