import type { JSONContent } from "@tiptap/core";

import {
  docText,
  emptyDoc,
  layoutElements,
  LAYOUTS,
  type Box,
  type ElJson,
  type Layout,
  type SlideJson,
} from "./model";

/** Places computed for several elements: pure functions, tested without a screen. */
export type Side = "left" | "center" | "right" | "top" | "middle" | "bottom";

export function outer(list: Box[]): Box {
  const [x, y] = [Math.min(...list.map((e) => e.x)), Math.min(...list.map((e) => e.y))];
  return { x, y, w: Math.max(...list.map((e) => e.x + e.w)) - x, h: Math.max(...list.map((e) => e.y + e.h)) - y };
}

/** Groups move as one block. */
function blocks(list: ElJson[]): ElJson[][] {
  const out = new Map<string, ElJson[]>();
  for (const e of list) out.set(e.grp ?? e.id, [...(out.get(e.grp ?? e.id) ?? []), e]);
  return [...out.values()];
}
type Places = Record<string, { x: number; y: number }>;
const shift = (list: ElJson[], dx: number, dy: number): Places =>
  Object.fromEntries(list.map((e) => [e.id, { x: Math.round(e.x + dx), y: Math.round(e.y + dy) }]));

/** Several blocks line up with each other; a single one lines up with the slide. */
export function aligned(list: ElJson[], side: Side, slide: Box): Places {
  const all = blocks(list);
  const to = all.length > 1 ? outer(list) : slide;
  return Object.assign(
    {},
    ...all.map((b) => {
      const o = outer(b);
      const dx = { left: to.x - o.x, center: to.x + (to.w - o.w) / 2 - o.x, right: to.x + to.w - o.w - o.x };
      const dy = { top: to.y - o.y, middle: to.y + (to.h - o.h) / 2 - o.y, bottom: to.y + to.h - o.h - o.y };
      return shift(b, side in dx ? dx[side as "left"] : 0, side in dy ? dy[side as "top"] : 0);
    }),
  ) as Places;
}

/** The same gap between the blocks; the first and the last one stay where they are. */
export function spread(list: ElJson[], axis: "x" | "y"): Places {
  const size = axis === "x" ? "w" : "h";
  const all = blocks(list)
    .map((b) => ({ b, o: outer(b) }))
    .sort((p, q) => p.o[axis] - q.o[axis]);
  if (all.length < 3) return {};
  const whole = outer(list);
  const gap = (whole[size] - all.reduce((n, p) => n + p.o[size], 0)) / (all.length - 1);
  let at = whole[axis];
  const out: Places = {};
  for (const { b, o } of all) {
    Object.assign(out, axis === "x" ? shift(b, at - o.x, 0) : shift(b, 0, at - o.y));
    at += o[size] + gap;
  }
  return out;
}

const same = (a: Partial<ElJson>, b: Partial<ElJson>) =>
  a.type === b.type && a.x === b.x && a.y === b.y && a.w === b.w && a.h === b.h && a.fill === b.fill;
const decor = LAYOUTS.flatMap((l) => layoutElements(l).filter((e) => !e.role));

/** The same texts in another layout. What was added by hand stays in place; empty places that no longer exist go. */
export function relaid(s: SlideJson, layout: Layout): ElJson[] {
  const kept = s.elements.filter((e) => e.role || !decor.some((d) => same(d, e)));
  const free = kept.filter((e) => e.role);
  const placed: ElJson[] = [];
  layoutElements(layout).forEach((slot, i) => {
    const at = slot.role ? free.findIndex((e) => e.role === slot.role) : -1;
    const old = at < 0 ? undefined : free.splice(at, 1)[0];
    placed.push({
      ...old,
      ...slot,
      color: slot.color,
      id: old?.id ?? `n${i}`,
      z: i,
      ...(slot.role ? { doc: old?.doc ?? emptyDoc() } : {}),
    });
  });
  const lost = new Set(free.filter((e) => !docText(e.doc).trim()).map((e) => e.id));
  const used = new Set(placed.map((e) => e.id));
  const rest = kept.filter((e) => !used.has(e.id) && !lost.has(e.id));
  return [...placed, ...rest].map((e, z) => ({ ...e, z }));
}

/** The click at which every animated element appears (0: with the slide), and its delay in seconds. */
export function steps(s: SlideJson): { last: number; of: Record<string, { step: number; delay: number }> } {
  const of: Record<string, { step: number; delay: number }> = {};
  let [step, delay] = [0, 0];
  for (const e of animated(s)) {
    if (e.animOn === "after") delay += 0.5;
    else if (e.animOn !== "with") [step, delay] = [step + 1, 0];
    of[e.id] = { step, delay };
  }
  return { last: step, of };
}
export const animated = (s: SlideJson) =>
  s.elements.filter((e) => e.anim).sort((a, b) => (a.animAt ?? 0) - (b.animAt ?? 0) || a.z - b.z);

const plain = (t: string) => t.normalize("NFD").replace(/\p{M}/gu, "").toLowerCase();
/** Replaces a text inside a document, whatever its accents and capitals; gives the number of changes. */
export function replaced(doc: JSONContent, find: string, by: string): { doc: JSONContent; count: number } {
  const wanted = plain(find);
  let count = 0;
  const walk = (n: JSONContent): JSONContent => {
    if (n.type !== "text") return n.content ? { ...n, content: n.content.map(walk).filter((c) => c.text !== "") } : n;
    const chars = [...(n.text ?? "")];
    const folded = chars.map(plain);
    let out = "";
    for (let i = 0; i < chars.length;) {
      let [k, seen] = [i, ""];
      while (k < chars.length && seen.length < wanted.length) seen += folded[k++];
      if (seen === wanted) {
        out += by;
        count++;
        i = k;
      } else out += chars[i++];
    }
    return { ...n, text: out };
  };
  return wanted ? { doc: walk(doc), count } : { doc, count: 0 };
}
export const found = (s: SlideJson, find: string) =>
  s.elements.reduce((n, e) => n + (e.doc ? replaced(e.doc, find, "").count : 0), 0);
