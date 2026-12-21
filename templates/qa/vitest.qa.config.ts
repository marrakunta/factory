// QA-owned config for the virtual-clock scenarios in qa/sim/ (factory ADR 0021). Not the product's
// vitest config: the implementer edits that one (include globs, setup files), and it must not be able
// to change what QA's scenarios run against.
import { defineConfig } from "vitest/config";

export default defineConfig({
  test: {
    include: ["qa/sim/**/*.sim.ts"],
    environment: "node",
  },
});
