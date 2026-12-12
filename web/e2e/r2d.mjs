import { shoot, close, api } from "./r2lib.mjs";
const r = await api("GET", "/v1/orders", "buyer", "buyer1");
console.log(JSON.stringify(r.body).slice(0, 600));
const id = (r.body.items ?? r.body).find((o) => o.state === "SETTLED").order_id;
await shoot("tracker", `/buyer/orders/${id}`, "buyer", { state: "SETTLED with passport link", full: true, wait: "h1" });
await close();
