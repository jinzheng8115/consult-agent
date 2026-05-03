import { spawnSync } from "node:child_process";

const args = process.argv
  .slice(2)
  .filter((arg) => arg !== "--")
  .map((arg) => {
    if (arg.startsWith("apps/web/")) {
      return arg.slice("apps/web/".length);
    }

    return arg;
  });

const vitestArgs = args.length > 0 ? args : ["src"];

const result = spawnSync("vitest", ["run", ...vitestArgs], {
  stdio: "inherit",
});

process.exit(result.status ?? 1);
