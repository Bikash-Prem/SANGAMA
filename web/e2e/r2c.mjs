import { shoot, reset, step, close, api } from "./r2lib.mjs";
const S = async (n) => {
  const r = await step(n);
  console.log("step", n, r.status, JSON.stringify(r.body).slice(0, 160));
  return r;
};
const oid = async () => {
  const r = await api("GET", "/v1/orders", "buyer", "buyer1");
  const l = r.body.items ?? r.body.orders ?? r.body;
  return l[0]?.order_id ?? l[l.length - 1]?.order_id;
};
await reset();
await S("request_300");
const id = await oid();
console.log("order", id);
const T = `/buyer/orders/${id}`;
await shoot("tracker-refused", T, "buyer", { state: "SOURCING after 240/300 refusal", full: true, wait: "h1" });
await shoot("kanban-sourcing-tmp", "/coordinator", "coordinator", { wait: "h1", state: "tmp" });
await S("fifth_maker_signs");
await S("quote");
await shoot("tracker-quoted", T, "buyer", { state: "QUOTED approved quote", full: true, wait: "h1" });
await S("buyer_accept");
await shoot("maker-approval", "/maker", "maker", { state: "maker1 awaiting approval", full: true, wait: "h1" });
await S("maker_approvals");
await shoot("maker-active", "/maker", "maker", { state: "maker1 active job", full: true, wait: "h1" });
await S("withdrawal");
await S("replan");
// extra orders for variety
for (const [q, d] of [
  [40, "2027-03-20"],
  [90, "2027-04-10"],
]) {
  const r = await api("POST", "/v1/orders", "buyer", "buyer1", { design_class: "channapatna-rattle-v1", qty: q, deadline: d });
  console.log("extra", r.status, JSON.stringify(r.body).slice(0, 100));
}
await shoot("tracker-production", T, "buyer", { state: "IN_PRODUCTION after replan", full: true, wait: "h1" });
await shoot("kanban", "/coordinator", "coordinator", { state: "orders in several columns", wait: "h1", full: true });
await shoot("kanban-drawer", `/coordinator/orders/${id}`, "coordinator", { state: "drawer, production order", wait: "[role=dialog]" });
await shoot("buyer-home", "/buyer", "buyer", { state: "3 orders", full: true, wait: "h1" });
await S("quality");
await S("settle");
await shoot("tracker", T, "buyer", { state: "SETTLED", full: true, wait: "h1" });
await shoot("maker-earnings", "/maker/earnings", "maker", { state: "after settle", full: true, wait: "h1" });
const p = await S("passport");
const pid = p.body?.result?.passport_id ?? p.body?.passport_id;
console.log("pid", pid);
if (pid) await shoot("passport", `/passport/${pid}`, "-", { state: "issued", full: true, wait: "h1" });
await close();
