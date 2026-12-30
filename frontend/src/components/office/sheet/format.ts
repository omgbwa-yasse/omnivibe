/** Number formats (Excel codes), dates as serial numbers, and the reading of what a person types. */
const DAY = 86_400_000;
const EPOCH = Date.UTC(1899, 11, 30);

export const toSerial = (y: number, m: number, d: number) => Math.round((Date.UTC(y, m - 1, d) - EPOCH) / DAY);
export const fromSerial = (n: number) => new Date(EPOCH + Math.round(n * DAY));
export function nowSerial(): number {
  const d = new Date();
  return toSerial(d.getFullYear(), d.getMonth() + 1, d.getDate()) + (d.getHours() * 60 + d.getMinutes()) / 1440;
}

const strip = (f: string) => f.replace(/"[^"]*"|\\.|\[[^\]]*\]/g, "");
export const isDateFormat = (f: string) => /[dyh]|m{1,4}/i.test(strip(f)) && !/[0#]/.test(strip(f));

function literal(part: string): string {
  return part.replace(/\[\$([^\]-]*)[^\]]*\]/g, "$1").replace(/"([^"]*)"|\\(.)|_.|\*./g, (_, q, e) => q ?? e ?? "");
}

export function formatValue(v: unknown, format: string | undefined, locale: string): string {
  if (v === null || v === undefined || v === "") return "";
  if (typeof v === "boolean") return locale.startsWith("en") ? (v ? "TRUE" : "FALSE") : v ? "VRAI" : "FAUX";
  if (typeof v !== "number") return String(v);
  if (!Number.isFinite(v)) return "#NUM!";
  const f = format && format !== "General" && format !== "@" ? format : "";
  if (!f) {
    const big = Math.abs(v) >= 1e15 || (v !== 0 && Math.abs(v) < 1e-9);
    if (big) return v.toExponential(5);
    return Number(v.toPrecision(12)).toLocaleString(locale, { maximumFractionDigits: 10, useGrouping: false });
  }
  if (isDateFormat(f)) return formatDate(v, f, locale);
  const sections = f.split(/;(?=(?:[^"]*"[^"]*")*[^"]*$)/);
  let code = sections[0];
  let n = v;
  if (v < 0 && sections[1]) {
    code = sections[1];
    n = -v;
  } else if (v === 0 && sections[2]) code = sections[2];
  const m = /[0#?][0#?., ]*/.exec(
    code.replace(/"[^"]*"|\[[^\]]*\]/g, (x) => " ".repeat(x.length).replace(/ /g, "\u0001")),
  );
  if (!m) return literal(code);
  const digits = m[0].replace(/[ ,.]+$/, (x) => (x.includes(".") ? "." : ""));
  const [whole, part = ""] = digits.split(".");
  const before = code.slice(0, m.index);
  const after = code.slice(m.index + m[0].trimEnd().length);
  if (code.includes("%")) n *= 100;
  const min = (part.match(/0/g) ?? []).length;
  const text = Math.abs(n).toLocaleString(locale, {
    minimumFractionDigits: min,
    maximumFractionDigits: part.replace(/[^0#?]/g, "").length,
    minimumIntegerDigits: Math.max(1, whole.replace(/[^0]/g, "").length),
    useGrouping: whole.includes(",") || whole.includes(" "),
  });
  return `${n < 0 ? "-" : ""}${literal(before)}${text}${literal(after)}`;
}

function formatDate(v: number, f: string, locale: string): string {
  const d = fromSerial(v);
  const two = (n: number) => String(n).padStart(2, "0");
  const name = (o: Intl.DateTimeFormatOptions) => d.toLocaleDateString(locale, { ...o, timeZone: "UTC" });
  let hour = false;
  const pm = /am\/pm/i.test(f);
  return f.split(";")[0].replace(/"([^"]*)"|\\(.)|\[[^\]]*\]|am\/pm|y+|m+|d+|h+|s+/gi, (t, q?: string, e?: string) => {
    if (q !== undefined) return q;
    if (e !== undefined) return e;
    const k = t.toLowerCase();
    if (k === "am/pm") return d.getUTCHours() < 12 ? "AM" : "PM";
    if (k[0] === "[") return "";
    if (k[0] === "y") return k.length > 2 ? String(d.getUTCFullYear()) : two(d.getUTCFullYear() % 100);
    if (k[0] === "d")
      return k.length > 3
        ? name({ weekday: "long" })
        : k.length === 3
          ? name({ weekday: "short" })
          : k.length === 2
            ? two(d.getUTCDate())
            : String(d.getUTCDate());
    if (k[0] === "h") {
      hour = true;
      const h = pm ? d.getUTCHours() % 12 || 12 : d.getUTCHours();
      return k.length > 1 ? two(h) : String(h);
    }
    if (k[0] === "s") return two(d.getUTCSeconds());
    if (hour) {
      hour = false;
      return two(d.getUTCMinutes());
    }
    return k.length > 3
      ? name({ month: "long" })
      : k.length === 3
        ? name({ month: "short" })
        : k.length === 2
          ? two(d.getUTCMonth() + 1)
          : String(d.getUTCMonth() + 1);
  });
}

const validDate = (y: number, m: number, d: number) => {
  const t = new Date(Date.UTC(y, m - 1, d));
  return t.getUTCMonth() === m - 1 && t.getUTCDate() === d && y >= 1900;
};

/** Typed text → value and the format it suggests: « 12,5 », « 15 % », « 25/12/2026 », « VRAI ». */
export function readTyped(raw: string, locale: string): { v: string | number | boolean; fmt?: string } {
  if (raw.startsWith("'")) return { v: raw.slice(1), fmt: "@" };
  const s = raw.trim();
  if (/^(vrai|true)$/i.test(s)) return { v: true };
  if (/^(faux|false)$/i.test(s)) return { v: false };
  const day = /^(\d{1,2})[/.-](\d{1,2})[/.-](\d{4}|\d{2})$/.exec(s);
  if (day) {
    const [a, b] = [Number(day[1]), Number(day[2])];
    const y = Number(day[3]) + (day[3].length === 2 ? 2000 : 0);
    const [d, m] = locale === "en-US" ? [b, a] : [a, b];
    if (validDate(y, m, d)) return { v: toSerial(y, m, d), fmt: "dd/mm/yyyy" };
  }
  const iso = /^(\d{4})-(\d{2})-(\d{2})$/.exec(s);
  if (iso && validDate(+iso[1], +iso[2], +iso[3])) return { v: toSerial(+iso[1], +iso[2], +iso[3]), fmt: "dd/mm/yyyy" };
  const both = /^(\S+) (\d{1,2}:\d{2})$/.exec(s);
  if (both) {
    const [d, h] = [readTyped(both[1], locale), readTyped(both[2], locale)];
    if (d.fmt === "dd/mm/yyyy" && h.fmt === "hh:mm") return { v: Number(d.v) + Number(h.v), fmt: "dd/mm/yyyy hh:mm" };
  }
  const time = /^(\d{1,2}):(\d{2})$/.exec(s);
  if (time && +time[1] < 24 && +time[2] < 60) return { v: (+time[1] * 60 + +time[2]) / 1440, fmt: "hh:mm" };
  const percent = s.endsWith("%");
  let t = (percent ? s.slice(0, -1) : s).replace(/[\s\u00a0\u202f]/g, "");
  // A leading zero (code, phone number) is a text, not a number.
  if (/^[-+]?0\d/.test(t)) return { v: raw };
  if (locale.startsWith("en")) t = /^[-+]?\d{1,3}(,\d{3})+(\.\d+)?$/.test(t) ? t.replace(/,/g, "") : t;
  else t = /^[-+]?\d+,\d+$/.test(t) ? t.replace(",", ".") : t;
  if (/^[-+]?(\d+\.?\d*|\.\d+)(e[-+]?\d+)?$/i.test(t)) {
    const n = Number(t);
    if (Number.isFinite(n) && t.replace(/\D/g, "").length <= 15)
      return percent ? { v: n / 100, fmt: t.includes(".") ? "0.00%" : "0%" } : { v: n };
  }
  return { v: raw };
}
