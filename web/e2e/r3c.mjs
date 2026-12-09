import { shoot, close } from "./r3lib.mjs";
await shoot("landing", "/", "-", { wait: "#cap-title", full: true, state: "live, mid-flow" });
await shoot("signin", "/signin", "-", { state: "dev sign-in" });
await shoot("buyer-home", "/buyer", "buyer", { state: "1 order QUOTED", full: true, wait: "h1" });
await close();
