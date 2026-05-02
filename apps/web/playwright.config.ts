import { defineConfig } from "@playwright/test";

export default defineConfig({
  testDir: "./e2e",
  webServer: {
    command: "LLM_PROVIDER=stub ADVISOR_ROUTER_MODE=rules pnpm --dir ../.. dev",
    port: 3000,
    reuseExistingServer: true,
    timeout: 120000,
  },
  use: {
    baseURL: "http://localhost:3000",
  },
});
