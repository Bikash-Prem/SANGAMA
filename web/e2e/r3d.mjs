import { shoot, step, close, api } from "./r3lib.mjs";
const S = async (n) => {
  const r = await step(n);
  console.log("step", n, r.status, JSON.stringify(r.body).slice(0, 300));
  return r;
};
await S("maker_approvals");
await shoot("kanban-confirmed", "/coordinator", "coordinator", { state: "probe", full: true, wait: "h1" });
const id = "ord_b5d129782ece";
const b = await api("GET", `/v1/board/${id}`, "coordinator", "coord1");
console.log(JSON.stringify(b.body).slice(0, 1500));
await close();
