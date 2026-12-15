/** The few bytes the maker's home needs to know that an agreement is waiting; the rest loads with the screen. */
import { z } from "zod/mini";
import { get } from "../../api/endpoints";

const Waiting = z.looseObject({
  items: z.array(z.looseObject({ id: z.string(), order_id: z.string(), status: z.string() })),
});

export const listAgreements = (signal?: AbortSignal) => get("/v1/order-mandates", Waiting, signal).then((r) => r.items);
