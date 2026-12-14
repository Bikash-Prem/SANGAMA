/**
 * Shopping cart: kept on this device (localStorage) so it survives reloads and app restarts and
 * works before sign-in. Prices here are for display only; the server prices every order itself.
 */
import { createStore, useStore } from "zustand";
import type { Product, ShopAddress } from "../../api/schemas";

export type CartLine = { product_id: string; title: string; image: string; price_paise: number; qty: number };
type CartState = {
  lines: CartLine[];
  add: (p: Product, qty?: number) => void;
  setQty: (id: string, qty: number) => void;
  remove: (id: string) => void;
  clear: () => void;
};

export const MAX_QTY = 20;
const KEY = "sangama.cart";
const ADDR_KEY = "sangama.address";

function load(): CartLine[] {
  try {
    const raw = localStorage.getItem(KEY);
    const v = raw ? (JSON.parse(raw) as CartLine[]) : [];
    return Array.isArray(v) ? v.filter((l) => l && typeof l.product_id === "string" && l.qty > 0) : [];
  } catch {
    return [];
  }
}

function save(lines: CartLine[]) {
  try {
    localStorage.setItem(KEY, JSON.stringify(lines));
  } catch {
    /* private mode: the cart still works for this visit */
  }
}

export const cart = createStore<CartState>((set, get) => {
  const put = (lines: CartLine[]) => {
    save(lines);
    set({ lines });
  };
  return {
    lines: load(),
    add: (p, qty = 1) => {
      const lines = get().lines;
      const found = lines.find((l) => l.product_id === p.product_id);
      if (found) put(lines.map((l) => (l === found ? { ...l, qty: Math.min(MAX_QTY, l.qty + qty) } : l)));
      else
        put([
          ...lines,
          { product_id: p.product_id, title: p.title, image: p.images[0] ?? "", price_paise: p.price_paise, qty: Math.min(MAX_QTY, qty) },
        ]);
    },
    setQty: (id, qty) => put(get().lines.map((l) => (l.product_id === id ? { ...l, qty: Math.max(1, Math.min(MAX_QTY, qty)) } : l))),
    remove: (id) => put(get().lines.filter((l) => l.product_id !== id)),
    clear: () => put([]),
  };
});

export function useCart<T>(sel: (s: CartState) => T): T {
  return useStore(cart, sel);
}

export const cartCount = (lines: CartLine[]) => lines.reduce((n, l) => n + l.qty, 0);
export const cartTotal = (lines: CartLine[]) => lines.reduce((n, l) => n + l.qty * l.price_paise, 0);

/** The last delivery address, so the next checkout is one tap. Stays on this device only. */
export function savedAddress(): ShopAddress | null {
  try {
    const raw = localStorage.getItem(ADDR_KEY);
    return raw ? (JSON.parse(raw) as ShopAddress) : null;
  } catch {
    return null;
  }
}
export function saveAddress(a: ShopAddress) {
  try {
    localStorage.setItem(ADDR_KEY, JSON.stringify(a));
  } catch {
    /* ignore */
  }
}

/** Delivery promise shown before ordering; the order itself carries the server's date. */
export function deliveryBy(days = 6): string {
  const d = new Date();
  d.setDate(d.getDate() + days);
  return d.toISOString().slice(0, 10);
}
