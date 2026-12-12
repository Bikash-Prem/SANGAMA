import { open, close, reset } from "./r3lib2.mjs";
await reset();
const p = await open("admin", "admin1", "/admin");
console.log((await p.locator("main").innerText()).match(/\d+%/g));
await p.ctx.close();
await close();
