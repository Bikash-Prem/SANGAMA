/** Money is integer paise end to end. Indian digit grouping (1,23,456). */
export function rupees(paise: number, opts: { decimals?: boolean; lang?: string } = {}): string {
  const fmt = new Intl.NumberFormat(opts.lang === "kn" ? "kn-IN" : "en-IN", {
    style: "currency",
    currency: "INR",
    minimumFractionDigits: opts.decimals ? 2 : 0,
    maximumFractionDigits: opts.decimals ? 2 : 0,
  });
  return fmt.format(paise / 100);
}

export function count(n: number, lang = "en"): string {
  return new Intl.NumberFormat(lang === "kn" ? "kn-IN" : "en-IN").format(n);
}

export function day(iso: string | null | undefined, lang = "en"): string {
  if (!iso) return "";
  const d = new Date(iso.length === 10 ? iso + "T00:00:00" : iso);
  return new Intl.DateTimeFormat(lang === "kn" ? "kn-IN" : "en-IN", { day: "numeric", month: "long", year: "numeric" }).format(d);
}
