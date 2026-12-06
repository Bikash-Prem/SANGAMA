import { clsx, type ClassValue } from "clsx";
import { extendTailwindMerge } from "tailwind-merge";

// Our type-scale tokens (text-body, text-h2, ...) are font sizes, not colours. Without this,
// tailwind-merge treats "text-body" as a colour and drops "text-on-brand" next to it.
const twMerge = extendTailwindMerge({
  extend: {
    classGroups: {
      "font-size": [{ text: ["display", "h1", "h2", "h3", "body", "sm", "xs", "maker-number"] }],
    },
  },
});

export function cn(...v: ClassValue[]) {
  return twMerge(clsx(v));
}
