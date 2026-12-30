import { getSchema, type JSONContent } from "@tiptap/core";
import { prosemirrorJSONToYXmlFragment, ySyncPluginKey, yXmlFragmentToProsemirrorJSON } from "@tiptap/y-tiptap";
import * as Y from "yjs";

import type { Codec } from "../live";
import { SCHEMA } from "../rich-schema";
import type { Chart } from "../sheet/model";
import type { ShapeKind } from "./shapes";

/** A slide measures 1280 × 720 pixels on every screen; it is only drawn larger or smaller. */
export const W = 1280;
export const H = 720;

/** Colours are either `#rrggbb` or a name of the theme, which follows a change of theme. */
export type Ink = "text" | "soft" | "accent" | "accent2" | "back" | string;
export type Theme = {
  code: string;
  name: string;
  name_en: string;
  back: string;
  text: string;
  soft: string;
  accent: string;
  accent2: string;
  title: string;
  body: string;
};
export const THEMES: Theme[] = [
  {
    code: "clear",
    name: "Clair",
    name_en: "Light",
    back: "#ffffff",
    text: "#17202e",
    soft: "#5b6678",
    accent: "#1d4ed8",
    accent2: "#c2410c",
    title: "Calibri",
    body: "Calibri",
  },
  {
    code: "night",
    name: "Nuit",
    name_en: "Night",
    back: "#111f52",
    text: "#ffffff",
    soft: "#b9ccfb",
    accent: "#f2a600",
    accent2: "#5c85f0",
    title: "Calibri",
    body: "Calibri",
  },
  {
    code: "forest",
    name: "Forêt",
    name_en: "Forest",
    back: "#f6f8f3",
    text: "#1c2b21",
    soft: "#55655a",
    accent: "#15803d",
    accent2: "#a16207",
    title: "Georgia",
    body: "Calibri",
  },
  {
    code: "earth",
    name: "Terre",
    name_en: "Earth",
    back: "#fdf8f1",
    text: "#33241a",
    soft: "#7a6656",
    accent: "#c2410c",
    accent2: "#0f766e",
    title: "Georgia",
    body: "Verdana",
  },
  {
    code: "ink",
    name: "Encre",
    name_en: "Ink",
    back: "#17202e",
    text: "#f6f8fb",
    soft: "#b4bdcb",
    accent: "#00b894",
    accent2: "#ee7fac",
    title: "Arial",
    body: "Arial",
  },
];
export const themeOf = (code: string) => THEMES.find((t) => t.code === code) ?? THEMES[0];
export function ink(color: Ink | undefined, theme: Theme): string | undefined {
  if (!color) return undefined;
  if (/^#[0-9a-f]{6}$/i.test(color)) return color;
  const named = { text: theme.text, soft: theme.soft, accent: theme.accent, accent2: theme.accent2, back: theme.back };
  return named[color as keyof typeof named];
}

export type Box = { x: number; y: number; w: number; h: number };
export type ElType = "text" | "shape" | "image" | "chart";
export type { ShapeKind };
export type ChartSpec = { type: Chart["type"]; rows: string[][] };
export const TRANSITIONS = ["fade", "push", "wipe", "zoom"] as const;
export type Transition = (typeof TRANSITIONS)[number];
export const EFFECTS = ["appear", "fade", "fly", "rise", "zoom", "spin"] as const;
export type Effect = (typeof EFFECTS)[number];
export type ElData = Box & {
  id: string;
  type: ElType;
  z: number;
  rot?: number;
  /** « title » or « body »: the place kept by the layout, used for the outline and the invitation to write. */
  role?: "title" | "body";
  shape?: ShapeKind;
  fill?: Ink;
  stroke?: Ink;
  color?: Ink;
  size?: number; // points
  valign?: "top" | "middle" | "bottom";
  /** Opacity of the drawing or of the picture, 5 to 100 (%). */
  alpha?: number;
  shadow?: boolean;
  /** Outline: thickness in pixels and line style. */
  sw?: number;
  dash?: "dash" | "dot";
  /** Arrow at the end (1) or at both ends (2) of a line. */
  heads?: 1 | 2;
  flipX?: boolean;
  flipY?: boolean;
  /** Elements sharing this key are selected and moved together. */
  grp?: string;
  /** Pictures: part cut on the left, top, right and bottom (0 to 1), way to fill the box, shape and corrections. */
  crop?: number[];
  fit?: "cover";
  mask?: "round" | "ellipse";
  bright?: number;
  contrast?: number;
  gray?: boolean;
  /** Animation of the show: effect, start and order. */
  anim?: Effect;
  animOn?: "with" | "after";
  animAt?: number;
  src?: string;
  alt?: string;
  chart?: ChartSpec;
};
export type ElJson = ElData & { doc?: JSONContent };
export type SlideJson = {
  id: string;
  bg?: Ink;
  notes?: string;
  trans?: Transition;
  /** Left out of the show. */
  skip?: boolean;
  elements: ElJson[];
};
export type DeckJson = { theme: string; numbers?: boolean; slides: SlideJson[] };
const SLIDE_KEYS = ["bg", "trans", "skip"] as const;

const newId = () => Math.random().toString(36).slice(2, 9);
const schema = () => (cached ??= getSchema(SCHEMA));
let cached: ReturnType<typeof getSchema> | null = null;
export const emptyDoc = (): JSONContent => ({ type: "doc", content: [{ type: "paragraph" }] });
export const hasText = (type: ElType) => type === "text" || type === "shape";

/* ── Layouts ─────────────────────────────────────────────────────────────────────────────────────── */
export const LAYOUTS = ["title", "content", "two", "section", "picture", "blank"] as const;
export type Layout = (typeof LAYOUTS)[number];
const text = (role: "title" | "body", box: Box, more: Partial<ElJson> = {}): Omit<ElJson, "id" | "z"> => ({
  type: "text",
  role,
  ...box,
  size: role === "title" ? 36 : 22,
  valign: role === "title" ? "middle" : "top",
  ...more,
});
export function layoutElements(layout: Layout): Omit<ElJson, "id" | "z">[] {
  const title = text("title", { x: 80, y: 44, w: 1120, h: 96 });
  const bar: Omit<ElJson, "id" | "z"> = { type: "shape", shape: "rect", x: 80, y: 146, w: 96, h: 6, fill: "accent" };
  switch (layout) {
    case "title":
      return [
        { type: "shape", shape: "rect", x: 0, y: 0, w: 28, h: 720, fill: "accent" },
        text("title", { x: 120, y: 210, w: 1040, h: 170 }, { size: 54, valign: "bottom" }),
        text("body", { x: 120, y: 400, w: 1040, h: 110 }, { size: 24, color: "soft" }),
      ];
    case "content":
      return [title, bar, text("body", { x: 80, y: 180, w: 1120, h: 480 })];
    case "two":
      return [
        title,
        bar,
        text("body", { x: 80, y: 180, w: 540, h: 480 }),
        text("body", { x: 660, y: 180, w: 540, h: 480 }),
      ];
    case "section":
      return [
        { type: "shape", shape: "rect", x: 0, y: 0, w: W, h: H, fill: "accent" },
        text("title", { x: 120, y: 260, w: 1040, h: 200 }, { size: 48, color: "back" }),
      ];
    case "picture":
      return [
        { ...title, w: 600 },
        { ...bar },
        text("body", { x: 80, y: 180, w: 600, h: 480 }),
        { type: "shape", shape: "rect", x: 760, y: 0, w: 520, h: 720, fill: "accent2" },
      ];
    case "blank":
      return [];
  }
}
export const newSlide = (layout: Layout): SlideJson => ({
  id: newId(),
  elements: layoutElements(layout).map((e, z) => ({
    ...e,
    id: newId(),
    z,
    ...(hasText(e.type) ? { doc: emptyDoc() } : {}),
  })),
});

/* ── Shared form ─────────────────────────────────────────────────────────────────────────────────── */
function buildElement({ doc, ...data }: ElJson): Y.Map<unknown> {
  const map = new Y.Map<unknown>();
  for (const [k, v] of Object.entries(data)) if (v !== undefined && v !== null) map.set(k, v);
  if (hasText(data.type)) {
    const body = new Y.XmlFragment();
    prosemirrorJSONToYXmlFragment(schema(), doc ?? emptyDoc(), body);
    map.set("body", body);
  }
  return map;
}
/** `rank` gives the order: moving a slide never touches its content, which someone else may be writing. */
function buildSlide(s: SlideJson, rank: number): Y.Map<unknown> {
  const map = new Y.Map<unknown>();
  map.set("rank", rank);
  map.set("id", s.id || newId());
  for (const k of SLIDE_KEYS) if (s[k]) map.set(k, s[k]);
  map.set("notes", s.notes ?? "");
  const els = new Y.Map<unknown>();
  s.elements.forEach((e, i) => {
    const id = e.id || newId();
    els.set(id, buildElement({ ...e, id, z: e.z ?? i }));
  });
  map.set("elements", els);
  return map;
}
export type YEl = Y.Map<unknown>;
export const bodyOf = (el: YEl) => el.get("body") as Y.XmlFragment | undefined;
function elementJson(el: YEl): ElJson {
  const out: Record<string, unknown> = {};
  el.forEach((v, k) => {
    if (k !== "body") out[k] = v;
  });
  const body = bodyOf(el);
  if (body) out.doc = yXmlFragmentToProsemirrorJSON(body);
  return out as ElJson;
}
const elements = (s: Y.Map<unknown>) => s.get("elements") as Y.Map<YEl>;
function slideJson(s: Y.Map<unknown>): SlideJson {
  const list = [...elements(s).values()].map(elementJson).sort((a, b) => a.z - b.z || (a.id < b.id ? -1 : 1));
  const more = Object.fromEntries(SLIDE_KEYS.filter((k) => s.get(k)).map((k) => [k, s.get(k)]));
  return { id: s.get("id") as string, ...more, notes: s.get("notes") as string, elements: list };
}

const ranked = (list: Y.Array<Y.Map<unknown>>) =>
  list.toArray().sort((a, b) => rankOf(a) - rankOf(b) || ((a.get("id") as string) < (b.get("id") as string) ? -1 : 1));
const rankOf = (s: Y.Map<unknown>) => s.get("rank") as number;

const deckKeys = (doc: Y.Doc) => ({
  theme: (doc.getMap("deck").get("theme") as string) ?? "clear",
  ...(doc.getMap("deck").get("numbers") ? { numbers: true } : {}),
});

export const slidesCodec: Codec = {
  build(doc, content) {
    const deck = content as DeckJson | null;
    doc.getMap("deck").set("theme", deck?.theme ?? "clear");
    if (deck?.numbers) doc.getMap("deck").set("numbers", true);
    doc
      .getArray("slides")
      .push((deck?.slides?.length ? deck.slides : [newSlide("title")]).map((s, i) => buildSlide(s, i)));
  },
  read: (doc) => ({
    ...deckKeys(doc),
    slides: ranked(doc.getArray<Y.Map<unknown>>("slides")).map(slideJson),
  }),
};

/** The shared presentation: a snapshot for drawing, and every change a person can make. */
export class Deck {
  undo: Y.UndoManager | null = null;
  state: DeckJson;
  private readonly doc: Y.Doc;
  private readonly list: Y.Array<Y.Map<unknown>>;
  private listeners = new Set<() => void>();
  private kept = new Map<Y.Map<unknown>, SlideJson>();

  constructor(doc: Y.Doc) {
    this.doc = doc;
    this.list = doc.getArray<Y.Map<unknown>>("slides");
    this.state = this.snapshot();
  }
  private snapshot(): DeckJson {
    // Slides that did not change keep the same object: their thumbnails are not drawn again.
    const old = this.kept;
    this.kept = new Map(ranked(this.list).map((s) => [s, old.get(s) ?? slideJson(s)]));
    return { ...deckKeys(this.doc), slides: [...this.kept.values()] };
  }
  private changed = (events?: Y.YEvent<Y.AbstractType<unknown>>[]) => {
    if (Array.isArray(events)) {
      const all = this.list.toArray();
      for (const e of events) {
        const i = e.path[0];
        if (typeof i === "number" && all[i]) this.kept.delete(all[i]);
      }
    }
    this.state = this.snapshot();
    this.listeners.forEach((fn) => fn());
  };
  private themed = () => this.changed();
  attach(): () => void {
    const deck = this.doc.getMap("deck");
    this.kept.clear();
    this.state = this.snapshot();
    this.list.observeDeep(this.changed as never);
    deck.observe(this.themed);
    const undo = new Y.UndoManager([this.list, deck] as never, {
      trackedOrigins: new Set(["user", ySyncPluginKey]),
      captureTimeout: 400,
    });
    this.undo = undo;
    return () => {
      this.list.unobserveDeep(this.changed as never);
      deck.unobserve(this.themed);
      undo.destroy();
      this.undo = null;
    };
  }
  subscribe = (fn: () => void) => {
    this.listeners.add(fn);
    return () => void this.listeners.delete(fn);
  };

  change(fn: () => void) {
    this.doc.transact(fn, "user");
  }
  private at = (id: string) => this.list.toArray().findIndex((s) => s.get("id") === id);
  element = (slide: string, id: string): YEl | undefined => {
    const i = this.at(slide);
    return i < 0 ? undefined : elements(this.list.get(i)).get(id);
  };
  setTheme = (code: string) => this.change(() => this.doc.getMap("deck").set("theme", code));
  setNumbers = (on: boolean) => this.change(() => this.doc.getMap("deck").set("numbers", on));
  setSlide(id: string, patch: { bg?: Ink | null; notes?: string; trans?: Transition | null; skip?: boolean | null }) {
    const i = this.at(id);
    if (i < 0) return;
    this.change(() => {
      for (const [k, v] of Object.entries(patch))
        if (v === null) this.list.get(i).delete(k);
        else this.list.get(i).set(k, v);
    });
  }
  /** Adds slides after another one (at the end without it); returns the first one's id. */
  add(slides: SlideJson[], after?: string): string {
    const order = ranked(this.list);
    const i = after ? order.findIndex((s) => s.get("id") === after) : -1;
    const at = i < 0 ? order.length - 1 : i;
    const fresh = slides.map(renew);
    this.change(() =>
      this.list.push(fresh.map((s, k) => buildSlide(s, this.between(order, at, k + 1, fresh.length + 1)))),
    );
    return fresh[0].id;
  }
  remove(ids: string[]) {
    this.change(() => {
      for (const id of ids) {
        const i = this.at(id);
        if (i >= 0) this.list.delete(i);
      }
      if (!this.list.length) this.list.push([buildSlide(newSlide("title"), 0)]);
    });
  }
  /** A rank between the slide at `i` and the next one. */
  private between(order: Y.Map<unknown>[], i: number, part = 1, parts = 2): number {
    const low = i < 0 ? rankOf(order[0] ?? this.list.get(0)) - 1 : rankOf(order[i]);
    const high = order[i + 1] ? rankOf(order[i + 1]) : low + 1;
    return low + ((high - low) * part) / parts;
  }
  move(id: string, to: number) {
    const order = ranked(this.list);
    const from = order.findIndex((s) => s.get("id") === id);
    if (from < 0 || to === from || to < 0 || to >= order.length) return;
    const [slide] = order.splice(from, 1);
    this.change(() => slide.set("rank", this.between(order, to - 1)));
  }
  put(slide: string, list: Omit<ElJson, "id" | "z">[]): string[] {
    const i = this.at(slide);
    if (i < 0) return [];
    const els = elements(this.list.get(i));
    let z = Math.max(-1, ...[...els.values()].map((e) => e.get("z") as number));
    const ids: string[] = [];
    // Copies of a group make a group of their own.
    const groups = new Map<string, string>();
    this.change(() => {
      for (const one of list) {
        if (one.grp && !groups.has(one.grp)) groups.set(one.grp, newId());
        const e = one.grp ? { ...one, grp: groups.get(one.grp) } : one;
        const id = newId();
        ids.push(id);
        els.set(id, buildElement({ ...e, id, z: ++z }));
      }
    });
    return ids;
  }
  set(slide: string, ids: string[], patch: Partial<ElData> | ((e: ElData) => Partial<ElData>)) {
    this.change(() => {
      for (const id of ids) {
        const el = this.element(slide, id);
        if (!el) continue;
        const p = typeof patch === "function" ? patch(elementJson(el)) : patch;
        for (const [k, v] of Object.entries(p))
          if (v === undefined || v === null) el.delete(k);
          else if (el.get(k) !== v) el.set(k, v);
      }
    });
  }
  setText(slide: string, id: string, doc: JSONContent) {
    const body = this.element(slide, id) && bodyOf(this.element(slide, id)!);
    if (!body) return;
    this.change(() => {
      body.delete(0, body.length);
      prosemirrorJSONToYXmlFragment(schema(), doc, body);
    });
  }
  drop(slide: string, ids: string[]) {
    const i = this.at(slide);
    if (i >= 0) this.change(() => ids.forEach((id) => elements(this.list.get(i)).delete(id)));
  }
  /** Replaces what a slide holds: elements that stay keep their text as it is, someone may be writing it. */
  relay(slide: string, list: ElJson[]) {
    const i = this.at(slide);
    if (i < 0) return;
    const els = elements(this.list.get(i));
    const keep = new Set(list.map((e) => e.id));
    this.change(() => {
      for (const id of [...els.keys()]) if (!keep.has(id)) els.delete(id);
      for (const e of list) {
        const el = els.get(e.id);
        if (!el) {
          const id = newId();
          els.set(id, buildElement({ ...e, id }));
          continue;
        }
        const data: Record<string, unknown> = { ...e };
        delete data.doc;
        for (const [k, v] of Object.entries(data))
          if (v === undefined || v === null) el.delete(k);
          else if (el.get(k) !== v) el.set(k, v);
      }
    });
  }
  group = (slide: string, ids: string[]) => this.set(slide, ids, { grp: newId() });
  /** One step in front of (1) or behind (-1) the nearest element. */
  nudge(slide: string, ids: string[], to: 1 | -1) {
    const s = this.state.slides.find((x) => x.id === slide);
    if (!s) return;
    const list = to > 0 ? [...s.elements].reverse() : [...s.elements];
    for (let k = 1; k < list.length; k++)
      if (ids.includes(list[k].id) && !ids.includes(list[k - 1].id)) [list[k - 1], list[k]] = [list[k], list[k - 1]];
    if (to > 0) list.reverse();
    this.change(() => list.forEach((e, z) => this.set(slide, [e.id], { z })));
  }
  /** To the front (1) or to the back (-1) of the slide. */
  order(slide: string, ids: string[], to: 1 | -1) {
    const s = this.state.slides.find((x) => x.id === slide);
    if (!s) return;
    const zs = s.elements.map((e) => e.z);
    const moved = s.elements.filter((e) => ids.includes(e.id));
    const from = to > 0 ? Math.max(...zs) + 1 : Math.min(...zs) - moved.length;
    this.change(() => moved.forEach((e, k) => this.set(slide, [e.id], { z: from + k })));
  }
}

const renew = (s: SlideJson): SlideJson => ({
  ...s,
  id: newId(),
  elements: s.elements.map((e) => ({ ...e, id: newId() })),
});

/* ── Text ────────────────────────────────────────────────────────────────────────────────────────── */
export function docText(n: JSONContent | undefined): string {
  if (!n) return "";
  if (n.type === "text") return n.text ?? "";
  if (n.type === "hardBreak") return "\n";
  const inner = (n.content ?? []).map(docText);
  if (n.type === "tableRow") return `${inner.map((x) => x.trim()).join("\t")}\n`;
  if (n.type === "paragraph" || n.type === "heading") return `${inner.join("")}\n`;
  return inner.join("");
}
export const titleOf = (s: SlideJson) =>
  docText(s.elements.find((e) => e.role === "title")?.doc)
    .trim()
    .replace(/\n+/g, " ");
export function slideText(s: SlideJson): string {
  const parts = s.elements.map((e) =>
    e.chart ? e.chart.rows.map((r) => r.join("\t")).join("\n") : docText(e.doc).trim(),
  );
  return parts.filter(Boolean).join("\n");
}

/** Outline written by the assistant (« ## Title » then a list) → slides. */
export function slidesOf(blocks: JSONContent[]): SlideJson[] {
  const out: { title?: JSONContent; body: JSONContent[]; big: boolean }[] = [];
  for (const b of blocks) {
    if (b.type === "horizontalRule") continue;
    if (b.type === "heading") out.push({ title: b, body: [], big: b.attrs?.level === 1 });
    else {
      if (!out.length) out.push({ body: [], big: false });
      out[out.length - 1].body.push(b);
    }
  }
  return out.map((s) => {
    const table = s.body.some((b) => b.type === "table");
    const slide = newSlide(s.big && s.body.every((b) => b.type === "paragraph") ? "title" : "content");
    for (const e of slide.elements) {
      if (e.role === "title" && s.title)
        e.doc = { type: "doc", content: [{ type: "paragraph", content: s.title.content }] };
      if (e.role === "body" && s.body.length) e.doc = { type: "doc", content: s.body };
      if (e.role === "body" && (table || docText(e.doc).length > 500)) e.size = 16;
    }
    return slide;
  });
}
