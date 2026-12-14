// QA-owned acceptance tests (factory docs/process/qa.md). A config of its own, not imported from
// the product's playwright.config.ts: the implementer edits that file (testIgnore, webServer,
// fake switches), and it must not be able to change what QA's tests run against.
// Fill the web servers for the product once; they belong to QA from then on.
import { existsSync, readFileSync } from "node:fs";
import { defineConfig, devices } from "@playwright/test";

const ROOT = new URL("..", import.meta.url).pathname;
const PORT = 4183; // not the product e2e port, so both suites can run side by side

const pending = readFileSync(new URL("./pending.txt", import.meta.url), "utf8")
  .split("\n")
  .map((l) => (l.split("#")[0] ?? "").trim())
  .filter(Boolean);

// QA_ONLY_PENDING=1 runs just the pending tests: before the lane merges they must FAIL,
// which proves they can fail without anyone reading the implementation (agents/qa.md).
const onlyPending = !!process.env.QA_ONLY_PENDING;
const pendingRe = pending.length ? new RegExp(pending.map((p) => `@${p}\\b`).join("|")) : undefined;

// Open product bugs (qa/known-bugs.txt, factory ADR 0008): a QA test that reproduces bug #N carries
// `@bug<N>` in its title. While the line is listed the test runs apart (QA_ONLY_KNOWN=1, expected to
// fail); the PR that fixes the bug deletes the line, and the test must then pass in the suite. One
// PR for the fix, no QA follow-up PR, and the lane still never edits the test.
const knownFile = new URL("./known-bugs.txt", import.meta.url);
const known = (existsSync(knownFile) ? readFileSync(knownFile, "utf8") : "")
  .split("\n")
  .map((l) => (l.split("#")[0] ?? "").trim())
  .filter(Boolean);
const knownRe = known.length ? new RegExp(known.map((n) => `@bug${n}\\b`).join("|")) : undefined;
const onlyKnown = !!process.env.QA_ONLY_KNOWN;
const skipped = [pendingRe, knownRe].filter((r): r is RegExp => r !== undefined);

export default defineConfig({
  testDir: "./acceptance",
  testMatch: "**/*.qa.ts",
  // fullyParallel lets CI split single tests across shards (qa.yml); workers: 1 keeps one test at a
  // time per runner, so timing-sensitive scenarios never share a CPU with another test.
  fullyParallel: true,
  workers: 1,
  forbidOnly: !!process.env.CI,
  retries: 0,
  ...(onlyPending
    ? { grep: pendingRe ?? /a^/ }
    : onlyKnown
      ? { grep: knownRe ?? /a^/ }
      : { grepInvert: skipped.length ? skipped : undefined }),
  reporter: process.env.CI
    ? [["list"], ["html", { open: "never", outputFolder: "../playwright-report-qa" }]]
    : "list",
  use: { baseURL: `http://127.0.0.1:${PORT}`, trace: "off" },
  projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"] } }],
  webServer: [
    {
      // The built product, started the way production starts it, with test-only fakes if the spec allows them.
      command: "{{START_COMMAND}}",
      cwd: ROOT,
      url: `http://127.0.0.1:${PORT}/{{HEALTH_PATH}}`,
      reuseExistingServer: !process.env.CI,
      timeout: 120_000,
      env: { PORT: String(PORT), HOST: "127.0.0.1" },
    },
  ],
});
