/** The lowest price that covers the maker's own costs: materials plus the day's pay she wants, per piece.
 * Shown as a working aid next to the price field; she decides the price. All amounts in rupees. */
export function costPrice(materialPerPiece: number, piecesPerDay: number, dayPay: number): number | null {
  if (!(materialPerPiece >= 0) || !(piecesPerDay > 0) || !(dayPay >= 0)) return null;
  return Math.ceil(materialPerPiece + dayPay / piecesPerDay);
}

/** Days of work for `qty` pieces at `piecesPerDay`. */
export function workDays(qty: number, piecesPerDay: number): number | null {
  if (!(qty > 0) || !(piecesPerDay > 0)) return null;
  return Math.ceil(qty / piecesPerDay);
}
