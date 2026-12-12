import { api } from "./r3lib.mjs";
for (const pp of [3000000]) {
  const r = await api("POST", "/v1/orders/ord_f5aa83bb9061/quote", "coordinator", "coord1", { price_paise: pp });
  console.log(pp, r.status, JSON.stringify(r.body).slice(0, 500));
}
