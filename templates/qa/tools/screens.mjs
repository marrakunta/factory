#!/usr/bin/env node
/* global process, console, URL, document, window */
// Screenshots of the given pages at phone, tablet and desktop width, light and dark (factory ADR 0006 D6).
// Lanes attach them to UI PRs; QA explore scores them against the spec's layout (§2b) and the prototype.
//
// Usage: node qa/tools/screens.mjs <base url> [path ...] [--out dir] [--full]
//   node qa/tools/screens.mjs http://localhost:4183 / "/station/abc?debug=1" --out screens/T2b
// Writes <out>/<page>-<width>-<theme>.png and prints console errors per page; exit 1 if a page fails to load.
import { chromium } from "@playwright/test";
import { mkdirSync } from "node:fs";
import { join } from "node:path";

const SIZES = [
  { name: "360", width: 360, height: 780, mobile: true },
  { name: "768", width: 768, height: 1024, mobile: true },
  { name: "1440", width: 1440, height: 900, mobile: false },
];
const THEMES = ["light", "dark"];

const args = process.argv.slice(2);
const flag = (name) => {
  const i = args.indexOf(name);
  if (i < 0) return undefined;
  const [, value] = args.splice(i, 2);
  return value;
};
const full = args.includes("--full");
if (full) args.splice(args.indexOf("--full"), 1);
const out = flag("--out") ?? "screens";
const [base, ...paths] = args;
if (!base || !/^https?:\/\//.test(base)) {
  console.error("usage: node qa/tools/screens.mjs <base url> [path ...] [--out dir] [--full]");
  process.exit(2);
}
mkdirSync(out, { recursive: true });

const slug = (p) => (p.replace(/^\/+/, "").replace(/[^\w-]+/g, "_") || "home").slice(0, 60);
const browser = await chromium.launch();
let failed = 0;
for (const path of paths.length ? paths : ["/"]) {
  for (const size of SIZES) {
    for (const theme of THEMES) {
      const context = await browser.newContext({
        viewport: { width: size.width, height: size.height },
        isMobile: size.mobile,
        hasTouch: size.mobile,
        colorScheme: theme,
        deviceScaleFactor: 2,
      });
      const page = await context.newPage();
      const errors = [];
      page.on("console", (m) => m.type() === "error" && errors.push(m.text()));
      page.on("pageerror", (e) => errors.push(String(e)));
      const file = join(out, `${slug(path)}-${size.name}-${theme}.png`);
      try {
        await page.goto(new URL(path, base).toString(), {
          waitUntil: "networkidle",
          timeout: 30_000,
        });
        await page.screenshot({ path: file, fullPage: full });
        const wide = await page.evaluate(
          () => document.documentElement.scrollWidth > window.innerWidth,
        );
        console.log(
          `${file}${wide ? "  WARNING horizontal scroll" : ""}${errors.length ? `  console errors: ${errors.join(" | ")}` : ""}`,
        );
      } catch (e) {
        failed += 1;
        console.log(`${file}  FAILED ${e.message.split("\n")[0]}`);
      }
      await context.close();
    }
  }
}
await browser.close();
process.exit(failed ? 1 : 0);
