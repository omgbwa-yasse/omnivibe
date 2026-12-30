/** Cell addresses (« B12 ») and the rewriting of references when rows or columns move. */
export type Cell = { r: number; c: number };
export type Range = { r1: number; c1: number; r2: number; c2: number };

export function colName(c: number): string {
  let s = "";
  for (let n = c + 1; n > 0; n = Math.floor((n - 1) / 26)) s = String.fromCharCode(65 + ((n - 1) % 26)) + s;
  return s;
}
export function colIndex(name: string): number {
  let n = 0;
  for (const ch of name.toUpperCase()) n = n * 26 + ch.charCodeAt(0) - 64;
  return n - 1;
}
export const a1 = (r: number, c: number) => `${colName(c)}${r + 1}`;
export function parseA1(s: string): Cell | null {
  const m = /^\$?([A-Za-z]{1,3})\$?(\d{1,7})$/.exec(s.trim());
  return m ? { r: Number(m[2]) - 1, c: colIndex(m[1]) } : null;
}
export function parseRange(s: string): Range | null {
  const [x, y] = s.split(":");
  const a = parseA1(x);
  const b = y === undefined ? a : parseA1(y);
  if (!a || !b) return null;
  return norm(a, b);
}
export const norm = (a: Cell, b: Cell): Range => ({
  r1: Math.min(a.r, b.r),
  c1: Math.min(a.c, b.c),
  r2: Math.max(a.r, b.r),
  c2: Math.max(a.c, b.c),
});
export const rangeName = (x: Range) =>
  x.r1 === x.r2 && x.c1 === x.c2 ? a1(x.r1, x.c1) : `${a1(x.r1, x.c1)}:${a1(x.r2, x.c2)}`;
export const inside = (x: Range, r: number, c: number) => r >= x.r1 && r <= x.r2 && c >= x.c1 && c <= x.c2;

/** Texts between quotes, quoted sheet names, then references with an optional sheet. */
const PARTS =
  /"(?:[^"]|"")*"|((?:'(?:[^']|'')+'|[\p{L}_][\p{L}\p{N}_.]*)!)?(\$?)([A-Za-z]{1,3})(\$?)(\d{1,7})(?::(\$?)([A-Za-z]{1,3})(\$?)(\d{1,7}))?(?![\p{L}\p{N}_(.])/gu;

export const sheetOf = (prefix: string | undefined) =>
  prefix ? prefix.slice(0, -1).replace(/^'|'$/g, "").replace(/''/g, "'") : null;

type Move = (cell: Cell, abs: { r: boolean; c: boolean }) => Cell | null;

function rewrite(
  formula: string,
  move: (sheet: string | null) => ((x: Range, a: Abs, b: Abs) => string | null) | null,
) {
  return formula.replace(PARTS, (all, prefix, c1a, c1, r1a, r1, c2a, c2, r2a, r2, offset: number, whole: string) => {
    if (all.startsWith('"') || c1 === undefined) return all;
    // « LOG10 » or a name glued to the reference is not a reference.
    if (/[\p{L}\p{N}_.]/u.test(whole[offset - 1] ?? "")) return all;
    const fn = move(sheetOf(prefix));
    if (!fn) return all;
    const a = { r: Number(r1) - 1, c: colIndex(c1) };
    const b = c2 ? { r: Number(r2) - 1, c: colIndex(c2) } : a;
    const out = fn(
      { r1: a.r, c1: a.c, r2: b.r, c2: b.c },
      { r: !!r1a, c: !!c1a, pair: !!c2 },
      { r: !!r2a, c: !!c2a, pair: !!c2 },
    );
    return out === null ? "#REF!" : `${prefix ?? ""}${out}`;
  });
}
type Abs = { r: boolean; c: boolean; pair: boolean };
const write = (r: number, c: number, abs: Abs) => `${abs.c ? "$" : ""}${colName(c)}${abs.r ? "$" : ""}${r + 1}`;

/** Copy of a formula `dr` rows lower and `dc` columns to the right: relative references follow. */
export function shiftFormula(formula: string, dr: number, dc: number): string {
  const step: Move = (cell, abs) => {
    const r = abs.r ? cell.r : cell.r + dr;
    const c = abs.c ? cell.c : cell.c + dc;
    return r < 0 || c < 0 ? null : { r, c };
  };
  return rewrite(formula, () => (x, a, b) => {
    const p = step({ r: x.r1, c: x.c1 }, a);
    const q = a.pair ? step({ r: x.r2, c: x.c2 }, b) : p;
    if (!p || !q) return null;
    return a.pair ? `${write(p.r, p.c, a)}:${write(q.r, q.c, b)}` : write(p.r, p.c, a);
  });
}

/** Rows or columns inserted (`count` > 0) or deleted (`count` < 0) at `at`: new place of an index, null = deleted. */
export function moved(i: number, at: number, count: number): number | null {
  if (count > 0) return i >= at ? i + count : i;
  if (i < at) return i;
  return i < at - count ? null : i + count;
}
export function moveRange(x: Range, axis: "r" | "c", at: number, count: number): Range | null {
  const [lo, hi] = axis === "r" ? [x.r1, x.r2] : [x.c1, x.c2];
  let a = moved(lo, at, count);
  let b = moved(hi, at, count);
  if (a === null && b === null && lo >= at && hi < at - count) return null;
  a ??= at;
  b ??= at - 1;
  if (b < a) return null;
  return axis === "r" ? { ...x, r1: a, r2: b } : { ...x, c1: a, c2: b };
}

/** Rewrites a formula written on `own` after rows or columns moved on the sheet `target`. */
export function moveFormula(formula: string, own: string, target: string, axis: "r" | "c", at: number, count: number) {
  return rewrite(formula, (sheet) => {
    if ((sheet ?? own).toLowerCase() !== target.toLowerCase()) return null;
    return (x, a, b) => {
      const m = moveRange(x, axis, at, count);
      if (!m) return null;
      return a.pair ? `${write(m.r1, m.c1, a)}:${write(m.r2, m.c2, b)}` : write(m.r1, m.c1, a);
    };
  });
}

/** References of a formula being written, to show them on the grid. `sheet` is null for the sheet of the formula. */
export function refsOf(formula: string): { sheet: string | null; x: Range }[] {
  const out: { sheet: string | null; x: Range }[] = [];
  rewrite(formula, (sheet) => (x) => {
    out.push({
      sheet,
      x: { r1: Math.min(x.r1, x.r2), r2: Math.max(x.r1, x.r2), c1: Math.min(x.c1, x.c2), c2: Math.max(x.c1, x.c2) },
    });
    return "";
  });
  return out;
}

export function renameInFormula(formula: string, from: string, to: string): string {
  const safe = /^[\p{L}_][\p{L}\p{N}_]*$/u.test(to) && !parseA1(to) ? to : `'${to.replace(/'/g, "''")}'`;
  return formula.replace(
    /"(?:[^"]|"")*"|(?<![\p{L}\p{N}_.])('(?:[^']|'')+'|[\p{L}_][\p{L}\p{N}_.]*)!/gu,
    (all, name?: string) => (name && sheetOf(`${name}!`)!.toLowerCase() === from.toLowerCase() ? `${safe}!` : all),
  );
}
