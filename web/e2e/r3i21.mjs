import { api, close, reset, step } from "./r3lib2.mjs";
await reset();
const S = async (n) => {
  await step(n);
  const r = await api("GET", "/v1/board/summary", "coordinator", "coord1");
  console.log(n, JSON.stringify(r.body).slice(0, 300));
};
await S("request_300");
await S("fifth_maker_signs");
await S("quote");
await S("buyer_accept");
await S("maker_approvals");
await close();
