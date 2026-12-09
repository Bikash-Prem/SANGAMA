#!/usr/bin/env node
/**
 * Write .gz and .br siblings for text files in dist/ so the edge serves them without compressing
 * per request (nginx gzip_static; a CDN or brotli_static can use the .br files).
 *
 *   node scripts/precompress.mjs [distDir=apps/web/dist]
 */
import { readdirSync, readFileSync, statSync, writeFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import zlib from "node:zlib";

const here = path.dirname(fileURLToPath(import.meta.url));
const dist = path.resolve(process.argv[2] ?? path.join(here, "../apps/web/dist"));
const TEXT = /\.(js|mjs|css|html|svg|json|webmanifest|txt|map)$/;
const MIN = 1024;

let files = 0;
let before = 0;
let afterBr = 0;
function walk(dir) {
  for (const name of readdirSync(dir)) {
    const p = path.join(dir, name);
    if (statSync(p).isDirectory()) walk(p);
    else if (TEXT.test(name) && !name.endsWith(".map") && statSync(p).size >= MIN) {
      const buf = readFileSync(p);
      const gz = zlib.gzipSync(buf, { level: 9 });
      const br = zlib.brotliCompressSync(buf, {
        params: { [zlib.constants.BROTLI_PARAM_QUALITY]: 11, [zlib.constants.BROTLI_PARAM_SIZE_HINT]: buf.length },
      });
      if (gz.length < buf.length) writeFileSync(p + ".gz", gz);
      if (br.length < buf.length) writeFileSync(p + ".br", br);
      files++;
      before += buf.length;
      afterBr += Math.min(br.length, buf.length);
    }
  }
}
walk(dist);
console.log(`precompressed ${files} files: ${(before / 1024).toFixed(0)} KB -> ${(afterBr / 1024).toFixed(0)} KB brotli`);
