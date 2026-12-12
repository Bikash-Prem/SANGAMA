import { shoot, close } from "./r3lib.mjs";
await shoot("kanban-drawer", `/coordinator/orders/ord_b5d129782ece`, "coordinator", {
  state: "drawer, settled+passport",
  wait: "[role=dialog]",
});
await close();
