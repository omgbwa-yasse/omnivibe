/** Reading helpers of a sheet: displayed text, table around a cell, visible rows, blocks of text. */
import { colName, type Range } from "./address";
import { formatValue, isDateFormat } from "./format";
import { FormulaError } from "./formula";
import type { Sheet, Workbook } from "./model";

export function shown(book: Workbook, s: Sheet, r: number, c: number, locale: string): string {
  const v = book.value(s, r, c);
  if (v instanceof FormulaError) return v.code;
  return formatValue(v, s.cell(r, c)?.s?.fmt, locale);
}
const filled = (book: Workbook, s: Sheet, r: number, c: number) => {
  const v = book.value(s, r, c);
  return v !== null && v !== "";
};

/** The table that touches a cell, up to the first empty row and column around it. */
export function tableAround(book: Workbook, s: Sheet, r: number, c: number): Range {
  const x = { r1: r, r2: r, c1: c, c2: c };
  const row = (i: number) => {
    if (i < 0 || i >= s.rows.length) return false;
    for (let j = Math.max(0, x.c1 - 1); j <= x.c2 + 1; j++) if (filled(book, s, i, j)) return true;
    return false;
  };
  const col = (j: number) => {
    if (j < 0 || j >= s.cols.length) return false;
    for (let i = Math.max(0, x.r1 - 1); i <= x.r2 + 1; i++) if (filled(book, s, i, j)) return true;
    return false;
  };
  for (let size = -1; size !== x.r2 - x.r1 + x.c2 - x.c1;) {
    size = x.r2 - x.r1 + x.c2 - x.c1;
    while (row(x.r1 - 1)) x.r1--;
    while (row(x.r2 + 1)) x.r2++;
    while (col(x.c1 - 1)) x.c1--;
    while (col(x.c2 + 1)) x.c2++;
  }
  // Empty edges reached through a diagonal.
  const emptyRow = (i: number) =>
    !Array.from({ length: x.c2 - x.c1 + 1 }, (_, k) => k).some((k) => filled(book, s, i, x.c1 + k));
  while (x.r1 < x.r2 && emptyRow(x.r1)) x.r1++;
  while (x.r2 > x.r1 && emptyRow(x.r2)) x.r2--;
  return x;
}

/** Is the first row of a table made of titles? All texts, above something that is not. */
export function hasHeader(book: Workbook, s: Sheet, x: Range): boolean {
  if (x.r2 <= x.r1) return false;
  let other = false;
  for (let c = x.c1; c <= x.c2; c++) {
    const v = book.value(s, x.r1, c);
    if (typeof v !== "string") return false;
    if (typeof book.value(s, x.r1 + 1, c) !== "string" || (s.cell(x.r1, c)?.s?.b && !s.cell(x.r1 + 1, c)?.s?.b))
      other = true;
  }
  return other;
}

/** Rows left by the filter. */
export function visibleRows(book: Workbook, s: Sheet, locale: string): number[] {
  const all = s.rowOff.size ? s.rows.flatMap((_, i) => (s.rowOff.has(i) ? [] : [i])) : s.rows.map((_, i) => i);
  const f = s.filter;
  const head = f ? s.rows.indexOf(f.row) : -1;
  if (!f || head < 0) return all;
  const rules = Object.entries(f.hidden)
    .map(([id, values]) => ({ c: s.cols.indexOf(id), hide: new Set(values) }))
    .filter((x) => x.c >= 0 && x.hide.size);
  if (!rules.length) return all;
  const end = tableAround(book, s, head, rules[0].c).r2;
  return all.filter((r) => r <= head || r > end || rules.every((x) => !x.hide.has(shown(book, s, r, x.c, locale))));
}

export const quoteTsv = (t: string) => (/[\t\n"]/.test(t) ? `"${t.replace(/"/g, '""')}"` : t);

/** Text copied from a spreadsheet: tabs, line breaks, and quoted cells. */
export function parseTsv(text: string): string[][] {
  const t = text.replace(/\r\n?/g, "\n").replace(/\n$/, "");
  const out: string[][] = [[]];
  const cell = /"((?:[^"]|"")*)"(?=[\t\n]|$)|[^\t\n]*/y;
  for (let i = 0; i <= t.length;) {
    cell.lastIndex = i;
    const m = cell.exec(t)!;
    out[out.length - 1].push(m[1] !== undefined ? m[1].replace(/""/g, '"') : m[0]);
    i += m[0].length;
    if (t[i] === "\n") out.push([]);
    i++;
  }
  return out;
}

/** Table proposed by the assistant: Markdown table, tabs, semicolons, or a simple list. */
export function parseTable(text: string): string[][] {
  const lines = text
    .trim()
    .split("\n")
    .filter((l) => l.trim());
  const md = lines.filter((l) => /^\s*\|.*\|\s*$/.test(l));
  if (md.length)
    return md
      .filter((l) => !/^\s*\|[\s:|-]+\|\s*$/.test(l))
      .map((l) =>
        l
          .trim()
          .slice(1, -1)
          .split(/(?<!\\)\|/)
          .map((c) =>
            c
              .trim()
              .replace(/\\\|/g, "|")
              .replace(/\*\*|`/g, ""),
          ),
      );
  const sep = text.includes("\t") ? "\t" : lines.every((l) => l.includes(";") && !l.startsWith("=")) ? ";" : null;
  return lines.map((l) =>
    sep ? l.split(sep).map((c) => c.trim()) : [l.replace(/^[-*]\s+/, "").replace(/^`|`$/g, "")],
  );
}

/** What the assistant reads: every sheet, with the letters of the columns and the numbers of the rows. */
export function bookText(book: Workbook, locale: string, max = 30_000): string {
  let out = "";
  for (const s of book.all()) {
    const { rows, cols } = s.used();
    out += `\n[${s.name}]\n\t${Array.from({ length: cols }, (_, c) => colName(c)).join("\t")}\n`;
    for (let r = 0; r < rows && out.length < max; r++) {
      const line = Array.from({ length: cols }, (_, c) => {
        const cell = s.cell(r, c);
        return cell?.f ? `${shown(book, s, r, c, locale)} {${cell.f}}` : shown(book, s, r, c, locale);
      });
      if (line.some(Boolean)) out += `${r + 1}\t${line.join("\t")}\n`;
    }
  }
  return out.trim();
}

const DATES = ["dd/mm/yyyy", "d mmmm yyyy", "dd/mm/yyyy hh:mm", "hh:mm"];
export const FORMATS = {
  general: undefined,
  number: "#,##0.00",
  integer: "#,##0",
  percent: "0%",
  fcfa: '#,##0 "FCFA"',
  euro: '#,##0.00 "€"',
  dollar: '"$"#,##0.00',
  date: DATES[0],
  longDate: DATES[1],
  dateTime: DATES[2],
  time: DATES[3],
  asText: "@",
} as const;

/** One decimal more or less in a number format. */
export function decimals(fmt: string | undefined, by: 1 | -1): string | undefined {
  const f = fmt && fmt !== "@" ? fmt : by > 0 ? "0" : "0.0";
  if (isDateFormat(f)) return fmt;
  return f.replace(/0(\.0*)?(?=[^0.]*$)/, (_, d: string | undefined) => {
    const n = Math.max(0, Math.min(10, (d ? d.length - 1 : 0) + by));
    return n ? `0.${"0".repeat(n)}` : "0";
  });
}
