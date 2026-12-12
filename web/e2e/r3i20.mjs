import { api, close } from "./r3lib2.mjs";
const r = (await api("GET", "/v1/board", "coordinator", "coord1")).body;
console.log(JSON.stringify(Object.keys(r)), JSON.stringify(r.stats ?? r.summary ?? null));
console.log(JSON.stringify(r.items.map((o) => o.state)));
await close();
