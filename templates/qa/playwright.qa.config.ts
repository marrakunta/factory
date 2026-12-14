// QA-owned acceptance tests (factory QA process). Same servers as the product e2e, but the
// tests live in qa/acceptance and are written by the QA thread from the spec only.
// Scenarios listed in qa/pending.txt are not run yet: their lane has not merged.
import { readFileSync } from "node:fs";
import { defineConfig } from "@playwright/test";
import base from "../playwright.config.js";

const pending = readFileSync(new URL("./pending.txt", import.meta.url), "utf8")
  .split("\n")
  .map((l) => (l.split("#")[0] ?? "").trim())
  .filter(Boolean);

// webServer commands run from the config's folder by default; the product root is one up.
const root = new URL("..", import.meta.url).pathname;
const servers = [base.webServer ?? []].flat().map((s) => ({ ...s, cwd: s.cwd ?? root }));

export default defineConfig({
  ...base,
  webServer: servers,
  testDir: "./acceptance",
  testMatch: "**/*.qa.ts",
  grepInvert: pending.length ? new RegExp(pending.map((p) => `@${p}\\b`).join("|")) : undefined,
  reporter: process.env.CI
    ? [["list"], ["html", { open: "never", outputFolder: "../playwright-report-qa" }]]
    : "list",
});
