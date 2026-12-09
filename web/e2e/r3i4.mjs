import { open, board, close } from "./r3lib2.mjs";
const id="ord_f5aa83bb9061";
const p = await open("buyer","buyer1","/buyer/orders/"+id);
console.log(await p.evaluate(()=>[...document.querySelectorAll("main button")].map(e=>e.textContent.trim()).join("|")));
await p.getByRole("button",{name:/accept quote/i}).click(); await p.waitForTimeout(2000);
console.log("net",p.net,"errs",p.errs);
const b=await board(id); console.log(b.state, JSON.stringify(b.lines.map(l=>[l.maker_id,l.qty,l.approved])));
await p.ctx.close();
await close();
