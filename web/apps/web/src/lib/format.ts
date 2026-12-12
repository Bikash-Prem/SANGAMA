/** Formatting helpers. Money arrives in paise (integers); dates as ISO strings. */
export function rupees(paise: number | null | undefined, lang = "en"): string {
  if (paise == null) return "—";
  return new Intl.NumberFormat(lang === "kn" ? "kn-IN" : "en-IN", { style: "currency", currency: "INR", maximumFractionDigits: 0 }).format(
    paise / 100,
  );
}
export function num(n: number | null | undefined, lang = "en"): string {
  if (n == null) return "—";
  return new Intl.NumberFormat(lang === "kn" ? "kn-IN" : "en-IN").format(n);
}
export function day(iso: string | null | undefined, lang = "en"): string {
  if (!iso) return "—";
  const d = new Date(iso.length === 10 ? `${iso}T00:00:00` : iso);
  if (Number.isNaN(d.getTime())) return iso;
  return new Intl.DateTimeFormat(lang === "kn" ? "kn-IN" : "en-GB", { day: "numeric", month: "short", year: "numeric" }).format(d);
}
export function time(iso: string | null | undefined, lang = "en"): string {
  if (!iso) return "—";
  const d = new Date(iso);
  return new Intl.DateTimeFormat(lang === "kn" ? "kn-IN" : "en-GB", { hour: "2-digit", minute: "2-digit" }).format(d);
}
export function pct(p: number | null | undefined): string {
  return p == null ? "—" : `${Math.round(p * 100)}%`;
}
