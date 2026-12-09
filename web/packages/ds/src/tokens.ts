/** Design tokens for code (charts, canvas, tests). Mirrors tokens.css. */
export const color = {
  rust: "#A13E26",
  rustDeep: "#7D2F1C",
  cream: "#FFF4EF",
  creamDeep: "#F7E3D9",
  mint: "#47FFAA",
  orange: "#F4702A",
  navy: "#2B2A7E",
  navySoft: "#4A4994",
} as const;

/** Stripe colours for makers in the capacity band, in order. Each pairs with navy text. */
export const stripe = [color.rust, color.orange, color.navySoft, color.mint, color.rustDeep, "#C9A227"] as const;

export const touch = { min: 48, maker: 72 } as const;

/** WCAG 2.1 relative luminance and contrast ratio. */
export function luminance(hex: string): number {
  const v = hex.replace("#", "");
  const [r, g, b] = [0, 2, 4].map((i) => parseInt(v.slice(i, i + 2), 16) / 255);
  const lin = (c: number) => (c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4);
  return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b);
}

export function contrast(a: string, b: string): number {
  const [x, y] = [luminance(a), luminance(b)].sort((p, q) => q - p);
  return (x + 0.05) / (y + 0.05);
}
