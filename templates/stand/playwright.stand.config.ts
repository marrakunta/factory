import { defineConfig, devices } from "@playwright/test";

// Post-deploy smoke against the live dev stand (stand-smoke workflow). No local server.
export default defineConfig({
  testDir: "./stand",
  testMatch: "*.stand.ts",
  retries: 2,
  reporter: "list",
  use: {
    baseURL: process.env.STAND_URL,
    trace: "off",
    screenshot: "only-on-failure",
    // Thread sandboxes reach the stand only through their proxy; Actions has none.
    proxy: process.env.HTTPS_PROXY ? { server: process.env.HTTPS_PROXY } : undefined,
  },
  projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"] } }],
});
