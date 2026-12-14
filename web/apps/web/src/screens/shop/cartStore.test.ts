import { beforeEach, describe, expect, it } from "vitest";
import type { Product } from "../../api/schemas";
import { cart, cartCount, cartTotal, MAX_QTY } from "./cartStore";

const P = (id: string, price: number): Product => ({
  product_id: id,
  title: id,
  category: "toys",
  craft_id: "channapatna",
  cluster_id: "channapatna",
  price_paise: price,
  mrp_paise: null,
  images: [`/products/${id}.jpg`],
  description: "",
  highlights: [],
  in_stock: true,
  stock_left: 10,
});

beforeEach(() => {
  localStorage.clear();
  cart.getState().clear();
});

describe("cart", () => {
  it("adds, merges the same product, and totals", () => {
    cart.getState().add(P("top", 14_900), 2);
    cart.getState().add(P("top", 14_900));
    cart.getState().add(P("car", 34_900));
    const lines = cart.getState().lines;
    expect(lines.map((l) => [l.product_id, l.qty])).toEqual([
      ["top", 3],
      ["car", 1],
    ]);
    expect(cartCount(lines)).toBe(4);
    expect(cartTotal(lines)).toBe(3 * 14_900 + 34_900);
  });

  it("keeps quantity between 1 and the maximum", () => {
    cart.getState().add(P("top", 100), 50);
    expect(cart.getState().lines[0].qty).toBe(MAX_QTY);
    cart.getState().setQty("top", 0);
    expect(cart.getState().lines[0].qty).toBe(1);
  });

  it("survives a reload through localStorage and can be cleared", () => {
    cart.getState().add(P("top", 100));
    expect(JSON.parse(localStorage.getItem("sangama.cart") ?? "[]")).toHaveLength(1);
    cart.getState().remove("top");
    expect(cart.getState().lines).toEqual([]);
  });
});
