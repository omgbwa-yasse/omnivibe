import { formatValue, isDateFormat, readTyped } from "./format";
import { FormulaError, toLocal } from "./formula";
import type { CellData } from "./model";

/** What appears when a cell is opened for editing; typed back unchanged, it gives the same cell. */
export function editText(cell: CellData | undefined, locale: string): string {
  if (!cell) return "";
  if (cell.f) return toLocal(cell.f, locale);
  const { v } = cell;
  if (v === undefined || v === null) return "";
  if (typeof v === "boolean") return formatValue(v, undefined, locale);
  if (typeof v === "string") {
    const odd =
      v.startsWith("=") || v.startsWith("'") || (cell.s?.fmt !== "@" && typeof readTyped(v, locale).v !== "string");
    return odd ? `'${v}` : v;
  }
  const fmt = cell.s?.fmt;
  const plain = (n: number) => String(Number(n.toPrecision(15))).replace(".", locale.startsWith("en") ? "." : ",");
  if (fmt && isDateFormat(fmt) && v >= 0) {
    if (v < 1) return formatValue(v, "hh:mm", locale);
    const day = locale === "en-US" ? "mm/dd/yyyy" : "dd/mm/yyyy";
    return formatValue(v, v % 1 ? `${day} hh:mm` : day, locale);
  }
  if (fmt?.includes("%")) return `${plain(v * 100)}%`;
  return plain(v);
}

export const isNumeric = (v: unknown) => typeof v === "number" || v instanceof FormulaError;
