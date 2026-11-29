// Runs a node_modules/.bin tool from the current directory with the drive letter upper-cased.
// Windows + lower-case "d:\" cwd makes vitest/playwright load modules twice
// ("Cannot read properties of undefined (reading 'config')"). No-op elsewhere.
import { spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import path from "node:path";

const up = (p) => p.replace(/^[a-z]:/, (m) => m.toUpperCase());
const root = up(path.resolve(fileURLToPath(new URL("..", import.meta.url))));
const [tool, ...args] = process.argv.slice(2);
const bin = path.join(root, "node_modules", ".bin", process.platform === "win32" ? `${tool}.cmd` : tool);
const r = spawnSync(`"${bin}"`, args, { cwd: up(process.cwd()), stdio: "inherit", shell: true });
process.exit(r.status ?? 1);
