// Fails if the maker app's first load (HTML + CSS + JS + manifest, gzipped) exceeds 150 KB.
import { readdirSync, readFileSync, statSync } from "node:fs";
import { join } from "node:path";
import { gzipSync } from "node:zlib";

const BUDGET = 150 * 1024;
const dist = new URL("../apps/maker/dist/", import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, "$1");
const files = [];
const walk = (d) =>
  readdirSync(d).forEach((f) => {
    const p = join(d, f);
    if (statSync(p).isDirectory()) walk(p);
    else files.push(p);
  });
walk(dist);
const first = files.filter((f) => /\.(html|css|js|webmanifest|svg)$/.test(f) && !f.endsWith("sw.js"));
let total = 0;
for (const f of first) {
  const gz = gzipSync(readFileSync(f)).length;
  total += gz;
  console.log(`${(gz / 1024).toFixed(1).padStart(7)} KB  ${f.slice(dist.length)}`);
}
console.log(`maker first load: ${(total / 1024).toFixed(1)} KB gzipped (budget ${BUDGET / 1024} KB)`);
process.exit(total > BUDGET ? 1 : 0);
