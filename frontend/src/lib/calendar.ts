/**
 * Date arithmetic of the agenda on wall-clock strings of the entity's zone (RG11).
 * The API returns ISO strings already in the entity's zone, so the wall time is read from the
 * characters (no conversion through the browser's or the server's own zone).
 */

export type View = "day" | "week" | "month" | "list";
const DAY = 86_400_000;

export const wallDate = (iso: string) => iso.slice(0, 10);
export const wallTime = (iso: string) => iso.slice(11, 16);
export const minutesOf = (iso: string) => Number(iso.slice(11, 13)) * 60 + Number(iso.slice(14, 16));

const toUtc = (date: string) => Date.UTC(+date.slice(0, 4), +date.slice(5, 7) - 1, +date.slice(8, 10));
const fromUtc = (ms: number) => new Date(ms).toISOString().slice(0, 10);

export const addDays = (date: string, n: number) => fromUtc(toUtc(date) + n * DAY);
export const weekday = (date: string) => new Date(toUtc(date)).getUTCDay(); // 0 = Sunday

export function isDate(value: string | undefined): value is string {
  return !!value && /^\d{4}-\d{2}-\d{2}$/.test(value) && !Number.isNaN(toUtc(value));
}

/** Today in the entity's time zone (P11). */
export function todayIn(timeZone: string): string {
  try {
    return new Intl.DateTimeFormat("sv-SE", { timeZone }).format(new Date());
  } catch {
    return new Date().toISOString().slice(0, 10);
  }
}

const FIRST = { sunday: 0, monday: 1, saturday: 6 } as const;

export function startOfWeek(date: string, weekStart: keyof typeof FIRST): string {
  return addDays(date, -((weekday(date) - FIRST[weekStart] + 7) % 7));
}

/** Visible days [from, to) of a view around `date`. */
export function range(view: View, date: string, weekStart: keyof typeof FIRST): { from: string; to: string } {
  if (view === "day") return { from: date, to: addDays(date, 1) };
  if (view === "week") {
    const from = startOfWeek(date, weekStart);
    return { from, to: addDays(from, 7) };
  }
  if (view === "month") {
    const from = startOfWeek(`${date.slice(0, 8)}01`, weekStart);
    return { from, to: addDays(from, 42) };
  }
  return { from: date, to: addDays(date, 30) };
}

/** Previous / next anchor for the navigation buttons. */
export function shift(view: View, date: string, dir: 1 | -1): string {
  if (view === "day") return addDays(date, dir);
  if (view === "week") return addDays(date, 7 * dir);
  if (view === "list") return addDays(date, 30 * dir);
  const y = +date.slice(0, 4);
  const m = +date.slice(5, 7) - 1 + dir;
  return fromUtc(Date.UTC(y + Math.floor(m / 12), ((m % 12) + 12) % 12, 1));
}

export function days(from: string, to: string): string[] {
  const out: string[] = [];
  for (let d = from; d < to; d = addDays(d, 1)) out.push(d);
  return out;
}

/** Does the event touch this day (all-day events end at midnight of the next day, exclusive)? */
export function onDay(ev: { start: string; end: string }, day: string): boolean {
  return wallDate(ev.start) <= day && (wallDate(ev.end) > day || (wallDate(ev.end) === day && minutesOf(ev.end) > 0));
}

/** Last day an all-day event covers. */
export const lastDay = (ev: { end: string }) =>
  minutesOf(ev.end) === 0 ? addDays(wallDate(ev.end), -1) : wallDate(ev.end);

/** Side-by-side layout of overlapping timed events of one day: column and number of columns per event. */
export function layoutDay<T extends { id: string; start: string; end: string }>(
  events: T[],
): Map<string, { col: number; cols: number }> {
  const sorted = [...events].sort(
    (a, b) => minutesOf(a.start) - minutesOf(b.start) || minutesOf(b.end) - minutesOf(a.end),
  );
  const out = new Map<string, { col: number; cols: number }>();
  let cluster: T[] = [];
  let columnsEnd: number[] = [];
  let clusterEnd = -1;
  const flush = () => {
    for (const e of cluster) out.set(e.id, { col: out.get(e.id)!.col, cols: columnsEnd.length });
    cluster = [];
    columnsEnd = [];
  };
  for (const e of sorted) {
    const s = minutesOf(e.start);
    if (s >= clusterEnd && cluster.length) flush();
    let col = columnsEnd.findIndex((end) => end <= s);
    if (col === -1) {
      col = columnsEnd.length;
      columnsEnd.push(0);
    }
    columnsEnd[col] = minutesOf(e.end);
    clusterEnd = Math.max(clusterEnd, minutesOf(e.end));
    out.set(e.id, { col, cols: 1 });
    cluster.push(e);
  }
  if (cluster.length) flush();
  return out;
}
