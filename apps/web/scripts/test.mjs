import { spawnSync } from "node:child_process";

const args = process.argv.slice(2).map((arg) => {
  if (arg.startsWith("apps/web/")) {
    return arg.slice("apps/web/".length);
  }

  return arg;
});

const result = spawnSync("vitest", ["run", ...args], {
  stdio: "inherit",
});

process.exit(result.status ?? 1);
