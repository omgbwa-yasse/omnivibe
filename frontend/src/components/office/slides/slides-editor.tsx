"use client";

import "../office.css";

import type { JSONContent } from "@tiptap/core";
import { useEditorState, type Editor } from "@tiptap/react";
import {
  AArrowDown,
  AArrowUp,
  AlignCenter,
  Baseline,
  Bold,
  BringToFront,
  ChartColumn,
  Copy,
  Eraser,
  Ellipsis,
  Highlighter,
  ImagePlus,
  Italic,
  Link2,
  List,
  ListOrdered,
  MessageSquare,
  Minus,
  MoveDown,
  MoveUp,
  PaintBucket,
  Paintbrush,
  Palette,
  Play,
  SlidersHorizontal,
  Sparkles,
  Plus,
  Redo2,
  SendToBack,
  Shapes,
  SquareDashed,
  Strikethrough,
  Table2,
  Trash2,
  Type,
  Underline,
  Undo2,
  AlignCenterHorizontal,
  AlignCenterVertical,
  AlignEndHorizontal,
  AlignEndVertical,
  AlignStartHorizontal,
  AlignStartVertical,
  Eye,
  EyeOff,
  FlipHorizontal2,
  FlipVertical2,
  Group,
  Keyboard,
  LayoutGrid,
  LayoutTemplate,
  MoveHorizontal,
  MoveRight,
  Omega,
  PenLine,
  Pilcrow,
  RotateCcw,
  RotateCw,
  Search,
  Ungroup,
  type LucideIcon,
} from "lucide-react";
import { useEffect, useRef, useState, useSyncExternalStore } from "react";
import { flushSync } from "react-dom";
import { createRoot } from "react-dom/client";

import { useT } from "@/i18n/client";

import { call } from "../api";
import { Dialog } from "../dialog";
import { DrawDialog } from "../draw-dialog";
import type { Live } from "../live";
import { blocksOf } from "../markdown";
import { printHtml } from "../print";
import { changeCase } from "../rich/actions";
import { TableGrid } from "../rich/menus";
import { patchBlocks, shiftIndent } from "../rich/nodes";
import { chartTypes } from "../sheet/chart";
import { SymbolsDialog } from "../symbols";
import { Colors, FONTS, Menu, MenuItem, Sep, Tool, Toolbar } from "../toolbar";
import { parseTsv } from "../sheet/view";
import type { Comment, EditorHandle } from "../types";
import { aligned, relaid, spread, type Side } from "./arrange";
import {
  Deck,
  emptyDoc,
  H,
  hasText,
  ink,
  LAYOUTS,
  newSlide,
  slidesOf,
  slideText,
  themeOf,
  THEMES,
  titleOf,
  W,
  type Box,
  type ChartSpec,
  type ElData,
  type ElJson,
  type Ink,
  type ShapeKind,
} from "./model";
import { moreWords } from "./more-words";
import { FindDialog, FormatPanel, MotionPanel, SlideGrid } from "./panels";
import { Present, type Show } from "./present";
import { openPresenter } from "./presenter";
import { SHAPES, shapePath } from "./shapes";
import { Stage } from "./stage";
import { ScaledSlide, SlideView } from "./view";
import { slideWords, type SlideWords } from "./words";

type Anchor = { s: string; e?: string };
/** Elements copied here, to paste on any slide. */
let clip: ElJson[] = [];
const MARK = "omni-slide-elements";
const SLIDE: Box = { x: 0, y: 0, w: W, h: H };
const STYLE_KEYS = ["fill", "stroke", "color", "size", "valign", "alpha", "shadow", "sw", "dash"] as const;
type Painted = { style: Partial<ElData>; marks?: JSONContent["marks"] };

export function SlidesEditor({
  docId,
  live,
  canEdit,
  comments,
  onHandle,
  onOpenComment,
  onError,
}: {
  docId: number;
  live: Live;
  canEdit: boolean;
  comments: Comment[];
  onHandle: (h: EditorHandle & { print(): void }) => void;
  onOpenComment: (id: number) => void;
  onError: (e: unknown) => void;
}) {
  const { locale } = useT();
  const w = slideWords(locale);
  const x = moreWords(locale);
  const lang = locale === "en" ? 1 : 0;
  const [deck] = useState(() => new Deck(live.doc));
  useEffect(() => deck.attach(), [deck]);
  const state = useSyncExternalStore(
    deck.subscribe,
    () => deck.state,
    () => deck.state,
  );
  const [current, setCurrent] = useState("");
  const [picked, setPicked] = useState<string[]>([]);
  const [editing, setEditing] = useState<string | null>(null);
  const [editor, setEditor] = useState<Editor | null>(null);
  const [showing, setShowing] = useState<Show | null>(null);
  const [panel, setPanel] = useState<"format" | "motion" | null>(null);
  const [ask, setAsk] = useState<"symbols" | "draw" | "find" | "keys" | null>(null);
  const [zoom, setZoom] = useState(0); // 0: fitted to the screen
  const [all, setAll] = useState(false);
  const [help, setHelp] = useState({ grid: false, snap: true, gridSnap: false, notes: true });
  const [painted, setPainted] = useState<Painted | null>(null);
  const [look, setLook] = useState<Painted | null>(null);
  const swap = useRef(false);
  const [chart, setChart] = useState<string | null>(null);
  const [fitted, setFitted] = useState(0.6);
  const scale = zoom || fitted;
  const area = useRef<HTMLDivElement>(null);
  const file = useRef<HTMLInputElement>(null);

  const index = Math.max(
    0,
    state.slides.findIndex((s) => s.id === current),
  );
  const slide = state.slides[index];
  const theme = themeOf(state.theme);
  const chosen = slide.elements.filter((e) => picked.includes(e.id));
  const one = chosen.length === 1 ? chosen[0] : undefined;

  function open(id: string) {
    setCurrent(id);
    setPicked([]);
    setEditing(null);
  }
  const step = (by: number) => open(state.slides[Math.max(0, Math.min(state.slides.length - 1, index + by))].id);

  useEffect(() => {
    const el = area.current;
    if (!el) return;
    const fit = () => setFitted(Math.max(0.2, Math.min((el.clientWidth - 24) / W, (el.clientHeight - 24) / H)));
    const watch = new ResizeObserver(fit);
    watch.observe(el);
    return () => watch.disconnect();
  }, [all]);
  useEffect(() => {
    if (live.awareness.getLocalState()?.user)
      live.awareness.setLocalStateField("slide", { s: slide.id, e: editing ?? picked[0] });
  }, [live, slide.id, editing, picked]);

  /* ── Adding ── */
  const put = (list: Omit<ElJson, "id" | "z">[]) => {
    setEditing(null);
    setPicked(deck.put(slide.id, list));
  };
  const addText = () => put([{ type: "text", x: 390, y: 300, w: 500, h: 90, size: 22, doc: emptyDoc() }]);
  const addShape = (shape: ShapeKind, heads?: 1 | 2) =>
    put([
      shape === "line"
        ? { type: "shape", shape, heads, x: 390, y: 356, w: 500, h: 4, stroke: "accent", doc: emptyDoc() }
        : {
            type: "shape",
            shape,
            x: WIDE.includes(shape) ? 490 : 540,
            y: 260,
            w: WIDE.includes(shape) ? 300 : 200,
            h: 200,
            fill: "accent",
            color: "back",
            size: 20,
            valign: "middle",
            doc: emptyDoc(),
          },
    ]);
  const addTable = (rows: number, cols: number) => {
    const cell = (type: string) => ({ type, content: [{ type: "paragraph" }] });
    const row = (type: string) => ({ type: "tableRow", content: Array.from({ length: cols }, () => cell(type)) });
    put([
      {
        type: "text",
        x: 80,
        y: 200,
        w: 1120,
        h: 240,
        size: 18,
        doc: {
          type: "doc",
          content: [
            { type: "table", content: Array.from({ length: rows }, (_, i) => row(i ? "tableCell" : "tableHeader")) },
          ],
        },
      },
    ]);
  };
  const addChart = () =>
    put([{ type: "chart", x: 240, y: 180, w: 800, h: 440, chart: { type: "bar", rows: w.sample } }]);
  async function addImage(f: File) {
    const form = new FormData();
    form.append("file", f);
    try {
      const { src } = await call<{ src: string }>("POST", `doc/${docId}/assets`, form);
      const img = new Image();
      img.src = src;
      await img.decode();
      if (swap.current && one?.type === "image") {
        swap.current = false;
        const h = Math.round((one.w * img.naturalHeight) / img.naturalWidth);
        return deck.set(slide.id, [one.id], { src, h, crop: undefined, fit: undefined });
      }
      const k = Math.min(1, 900 / img.naturalWidth, 520 / img.naturalHeight);
      const [iw, ih] = [Math.round(img.naturalWidth * k), Math.round(img.naturalHeight * k)];
      put([
        {
          type: "image",
          src,
          alt: f.name.replace(/\.\w+$/, ""),
          x: Math.round((W - iw) / 2),
          y: Math.round((H - ih) / 2),
          w: iw,
          h: ih,
        },
      ]);
    } catch (e) {
      onError(e);
    }
  }

  /* ── Changing what is selected ── */
  const targets = editing ? [editing] : picked;
  const style = (patch: Partial<ElData>) => deck.set(slide.id, targets, patch);
  /** On a box that is not being written, a text style applies to its whole text. */
  function onText(
    inEditor: (e: Editor) => void,
    whole: (n: JSONContent, on: boolean) => JSONContent,
    isOn: (n: JSONContent) => boolean,
  ) {
    if (editor) return inEditor(editor);
    const list = chosen.filter((e) => e.doc);
    const on = !list.every((e) => leaves(e.doc!).every(isOn));
    deck.change(() =>
      list.forEach((e) =>
        deck.setText(
          slide.id,
          e.id,
          mapDoc(e.doc!, (n) => whole(n, on)),
        ),
      ),
    );
  }
  const mark = (type: SimpleMark) =>
    onText(
      (e) => e.chain().focus().toggleMark(type).run(),
      (n, on) => {
        if (n.type !== "text") return n;
        const other = type === "subscript" ? "superscript" : type === "superscript" ? "subscript" : type;
        const rest = (n.marks ?? []).filter((m) => m.type !== type && m.type !== other);
        return { ...n, marks: [...rest, ...(on ? [{ type }] : [])] };
      },
      (n) => !!n.marks?.some((m) => m.type === type),
    );
  /** A property carried by the « textStyle » mark, or the highlight. */
  const styled = (type: "textStyle" | "highlight", attrs: Record<string, string | null>) =>
    onText(
      (e) => {
        if (type === "textStyle") e.chain().focus().setMark("textStyle", attrs).removeEmptyTextStyle().run();
        else if (attrs.color) e.chain().focus().setHighlight({ color: attrs.color }).run();
        else e.chain().focus().unsetHighlight().run();
      },
      (n) => {
        if (n.type !== "text") return n;
        const old = n.marks?.find((m) => m.type === type)?.attrs;
        const next = { ...old, ...attrs };
        const rest = (n.marks ?? []).filter((m) => m.type !== type);
        return { ...n, marks: Object.values(next).some(Boolean) ? [...rest, { type, attrs: next }] : rest };
      },
      () => false,
    );
  /** Indent and spaces of the paragraphs. */
  const blocks = (patch: (a: Record<string, unknown>) => Record<string, unknown>) =>
    onText(
      (e) => void patchBlocks(e, patch),
      (n) =>
        n.type === "paragraph" || n.type === "heading" ? { ...n, attrs: { ...n.attrs, ...patch(n.attrs ?? {}) } } : n,
      () => false,
    );
  const indent = (by: 1 | -1) =>
    editor
      ? void shiftIndent(editor, by)
      : blocks((a) => ({ indent: Math.max(0, Math.min(12, (Number(a.indent) || 0) + by)) || null }));
  const clear = () =>
    onText(
      (e) => e.chain().focus().unsetAllMarks().clearNodes().run(),
      (n) => (n.type === "text" ? { type: "text", text: n.text } : n),
      () => false,
    );
  const letters = (how: "upper" | "lower" | "capital") =>
    onText(
      (e) => void changeCase(e, how),
      (n) => (n.type === "text" ? { ...n, text: cased(n.text ?? "", how, locale) } : n),
      () => false,
    );
  const bump = (by: 1 | -1) => {
    const inside = /^([\d.]+)pt/.exec((editor?.getAttributes("textStyle").fontSize as string) ?? "");
    const old = inside ? Number(inside[1]) : (target?.size ?? 18);
    size(SIZES[SIZES.findIndex((v) => v >= old) + by] ?? (by > 0 ? SIZES.find((v) => v > old) : undefined) ?? old);
  };
  const align = (textAlign: "left" | "center" | "right" | "justify") =>
    onText(
      (e) => e.chain().focus().setTextAlign(textAlign).run(),
      (n) => (n.type === "paragraph" || n.type === "heading" ? { ...n, attrs: { ...n.attrs, textAlign } } : n),
      () => false,
    );
  const bullets = (type: "bulletList" | "orderedList") => {
    if (editor) {
      if (type === "bulletList") editor.chain().focus().toggleBulletList().run();
      else editor.chain().focus().toggleOrderedList().run();
      return;
    }
    deck.change(() =>
      chosen.forEach((e) => {
        if (!e.doc) return;
        const blocks = e.doc.content ?? [];
        const is = blocks.length > 0 && blocks.every((b) => b.type === type);
        const lines = blocks.flatMap((b) =>
          /List$/.test(b.type ?? "") ? (b.content ?? []).flatMap((i) => i.content ?? []) : [b],
        );
        const content = is ? lines : [{ type, content: lines.map((l) => ({ type: "listItem", content: [l] })) }];
        deck.setText(slide.id, e.id, { type: "doc", content });
      }),
    );
  };
  function color(v: Ink | null) {
    if (editor && !editor.state.selection.empty) {
      const hex = v ? ink(v, theme) : null;
      if (hex) editor.chain().focus().setColor(hex).run();
      else editor.chain().focus().unsetColor().run();
    } else style({ color: v ?? undefined });
  }
  function size(v: number) {
    if (editor && !editor.state.selection.empty) editor.chain().focus().setFontSize(`${v}pt`).run();
    else style({ size: v });
  }
  const target = one ?? slide.elements.find((e) => e.id === editing);
  const move = (dx: number, dy: number) => deck.set(slide.id, picked, (e) => ({ x: e.x + dx, y: e.y + dy }));
  const place = (to: Record<string, { x: number; y: number }>) => deck.set(slide.id, Object.keys(to), (e) => to[e.id]);
  const line = (side: Side) => place(aligned(chosen, side, SLIDE));
  const grouped = chosen.some((e) => e.grp);
  const ungroup = () => deck.set(slide.id, picked, { grp: undefined });
  const turnBy = (by: number) =>
    deck.set(slide.id, picked, (e) => ({ rot: ((e.rot ?? 0) + by + 360) % 360 || undefined }));
  const relayout = (l: (typeof LAYOUTS)[number]) => {
    setPicked([]);
    setEditing(null);
    deck.relay(slide.id, relaid(slide, l));
  };
  const copyLook = (): Painted | null => {
    const from = target;
    if (!from) return null;
    const style = Object.fromEntries(STYLE_KEYS.map((k) => [k, from[k]])) as Partial<ElData>;
    const first = from.doc && leaves(from.doc)[0];
    return { style, marks: first?.marks?.filter((m) => m.type !== "link") };
  };
  function pasteLook(id: string, look = painted) {
    const to = slide.elements.find((e) => e.id === id);
    if (!to || !look) return;
    deck.change(() => {
      deck.set(slide.id, [id], look.style);
      if (to.doc && look.marks)
        deck.setText(
          slide.id,
          id,
          mapDoc(to.doc, (n) =>
            n.type === "text"
              ? { ...n, marks: [...look.marks!, ...(n.marks ?? []).filter((m) => m.type === "link")] }
              : n,
          ),
        );
    });
    setPicked([id]);
    setPainted(null);
  }
  function present(from: string, more: Partial<Show> & { speaker?: boolean } = {}) {
    let presenter: Window | null = null;
    if (more.speaker) {
      presenter = openPresenter(x.showNotes);
      if (!presenter) return onError(new Error(x.popup));
    }
    setShowing({ from, every: more.every, presenter });
  }
  const firstShown = () => (state.slides.find((s) => !s.skip) ?? state.slides[0]).id;
  const drop = () => {
    deck.drop(slide.id, picked);
    setPicked([]);
  };
  const duplicate = () => put(chosen.map((e) => ({ ...e, x: e.x + 24, y: e.y + 24 })));

  function key(e: React.KeyboardEvent) {
    const ctrl = e.ctrlKey || e.metaKey;
    const low = e.key.toLowerCase();
    if (ctrl && canEdit && (low === "z" || low === "y")) {
      if (low === "y" || e.shiftKey) deck.undo?.redo();
      else deck.undo?.undo();
      e.preventDefault();
      e.stopPropagation();
      return;
    }
    if (editing) {
      if (e.key !== "Escape") return;
      setPicked([editing]);
      setEditing(null);
      e.preventDefault();
      return;
    }
    if (canEdit && ctrl) {
      const done = {
        m: () => open(deck.add([newSlide("content")], slide.id)),
        h: () => setAsk("find"),
        f: () => setAsk("find"),
        ArrowUp: () => picked.length && deck.nudge(slide.id, picked, 1),
        ArrowDown: () => picked.length && deck.nudge(slide.id, picked, -1),
        ">": () => bump(1),
        "<": () => bump(-1),
        F5: () => present(slide.id),
        ...(e.altKey
          ? {
              g: () => (e.shiftKey ? ungroup() : picked.length > 1 && deck.group(slide.id, picked)),
              c: () => setLook(copyLook()),
              v: () => one && look && pasteLook(one.id, look),
            }
          : {}),
      }[e.key.length === 1 ? low : e.key];
      if (done) {
        done();
        e.preventDefault();
        return;
      }
    }
    const by = e.shiftKey ? 1 : 8;
    const arrows: Record<string, [number, number]> = {
      ArrowLeft: [-by, 0],
      ArrowRight: [by, 0],
      ArrowUp: [0, -by],
      ArrowDown: [0, by],
    };
    if (e.key === "PageDown") step(1);
    else if (e.key === "PageUp") step(-1);
    else if (arrows[e.key] && !picked.length) step(arrows[e.key][0] + arrows[e.key][1] > 0 ? 1 : -1);
    else if (!canEdit) return;
    else if (arrows[e.key]) move(...arrows[e.key]);
    else if (e.key === "Tab" && slide.elements.length) {
      const i = slide.elements.findIndex((x) => x.id === picked[0]);
      const next = i + (e.shiftKey ? -1 : 1);
      if (!slide.elements[next]) return setPicked([]);
      setPicked([slide.elements[next].id]);
    } else if ((e.key === "Delete" || e.key === "Backspace") && picked.length) drop();
    else if ((e.key === "Enter" || e.key === "F2") && one) {
      if (hasText(one.type)) setEditing(one.id);
      else if (one.type === "chart") setChart(one.id);
    } else if (ctrl && low === "a") setPicked(slide.elements.map((x) => x.id));
    else if (ctrl && low === "d" && picked.length) duplicate();
    else if (ctrl && low === "b") mark("bold");
    else if (ctrl && low === "i") mark("italic");
    else if (ctrl && low === "u") mark("underline");
    else return;
    e.preventDefault();
  }

  /* ── Panels around ── */
  const now = useRef({ slide, index, state });
  useEffect(() => {
    now.current = { slide, index, state };
  });
  useEffect(() => {
    onHandle({
      selection() {
        const { slide: s, index: i } = now.current;
        return { text: `${w.slide} ${i + 1}\n${slideText(s)}`.trim(), anchor: { s: s.id } satisfies Anchor };
      },
      text: () => now.current.state.slides.map((s, i) => `[${w.slide} ${i + 1}]\n${slideText(s)}`).join("\n\n"),
      goTo(c) {
        const at = c.anchor as Anchor | null;
        const found = now.current.state.slides.find((s) => s.id === at?.s);
        if (found) open(found.id);
        return !!found;
      },
      apply: () => false,
      insert(text, mode, sel) {
        const { slide: here, state: st } = now.current;
        const at = st.slides.find((s) => s.id === (sel?.anchor as Anchor | undefined)?.s) ?? here;
        const notes = /^\**notes?(?: de l'orateur)?\**\s*:\**\s*/i.exec(text);
        if (notes) {
          deck.setSlide(at.id, { notes: text.slice(notes[0].length).replace(/\*\*/g, "") });
          open(at.id);
          return true;
        }
        const fresh = slidesOf(blocksOf(text));
        if (!fresh.length) return false;
        let id = "";
        deck.change(() => {
          id = deck.add(fresh, mode === "end" ? undefined : at.id);
          if (mode === "replace") deck.remove([at.id]);
        });
        open(id);
        return true;
      },
      print() {
        const box = document.createElement("div");
        const root = createRoot(box);
        flushSync(() =>
          root.render(
            now.current.state.slides.map((s, i) => (
              <SlideView
                key={s.id}
                slide={s}
                theme={now.current.state.theme}
                locale={locale}
                number={now.current.state.numbers ? i + 1 : undefined}
              />
            )),
          ),
        );
        printHtml(box, { size: "338.7mm 190.6mm", margin: "0" }, "office-slides-print");
      },
    });
  }, [deck, locale, onHandle, w]);

  const noted = new Map<string, number[]>();
  for (const c of comments) {
    const at = c.anchor as Anchor | null;
    if (!c.parent_id && c.status === "open" && at?.s) noted.set(at.s, [...(noted.get(at.s) ?? []), c.id]);
  }
  const hereToo = usePeers(live);
  function colors(value: Ink | undefined, none: string, pick: (v: Ink | null) => void) {
    return function swatches(close: () => void) {
      return (
        <>
          <p className="px-2 pt-1 text-xs text-muted">{w.themeColor}</p>
          <div className="flex gap-1 p-1">
            {(["text", "soft", "accent", "accent2", "back"] as const).map((c) => (
              <button
                key={c}
                type="button"
                aria-label={`${w.themeColor} ${c}`}
                aria-pressed={value === c}
                onMouseDown={(e) => e.preventDefault()}
                onClick={() => (pick(c), close())}
                style={{ background: ink(c, theme) }}
                className={`size-7 rounded border border-gray-400 ${value === c ? "ring-2 ring-brand" : ""}`}
              />
            ))}
          </div>
          <Colors value={value} none={none} onPick={(v) => (pick(v), close())} />
        </>
      );
    };
  }
  const textOk = !!editor || chosen.some((e) => hasText(e.type));
  const fontNow =
    useEditorState({
      editor,
      selector: ({ editor: e }) => (e?.getAttributes("textStyle").fontFamily as string | undefined) ?? null,
    }) ?? fontOf(target, theme);

  return (
    <div className="flex min-h-0 min-w-0 flex-1 flex-col">
      {canEdit && (
        <Toolbar label={w.tools}>
          <Menu icon={Plus} label={w.add} text={<span className="max-xl:sr-only">{w.slide}</span>}>
            {(close) => (
              <div className="grid grid-cols-2 gap-2 p-1">
                {LAYOUTS.map((l) => (
                  <button
                    key={l}
                    type="button"
                    className="grid gap-1 rounded-md p-1 text-start text-xs hover:bg-gray-100 dark:hover:bg-gray-800"
                    onClick={() => (open(deck.add([newSlide(l)], slide.id)), close())}
                  >
                    <span className="block overflow-hidden rounded border border-line">
                      <ScaledSlide width={106} slide={PREVIEWS[l]} theme={state.theme} locale={locale} />
                    </span>
                    {w[l]}
                  </button>
                ))}
              </div>
            )}
          </Menu>
          <Tool icon={Undo2} label={w.undo} onClick={() => deck.undo?.undo()} />
          <Tool icon={Redo2} label={w.redo} onClick={() => deck.undo?.redo()} />
          <Tool
            icon={Paintbrush}
            label={painted ? x.paintHint : x.paint}
            active={!!painted}
            disabled={!painted && !target}
            onClick={() => setPainted(painted ? null : copyLook())}
          />
          <Menu label={x.view} text={zoom ? `${Math.round(zoom * 100)} %` : x.fitScreen}>
            {(close) =>
              [0, 0.5, 0.75, 1, 1.5, 2].map((z) => (
                <MenuItem key={z} active={zoom === z} onClick={() => (setZoom(z), close())}>
                  {z ? `${z * 100} %` : x.fitScreen}
                </MenuItem>
              ))
            }
          </Menu>
          <Sep />
          <Tool icon={Type} label={w.text} onClick={addText} />
          <Menu icon={Shapes} label={w.shape}>
            {(close) => (
              <>
                <ShapeGrid lang={lang} onPick={(s) => (addShape(s), close())} />
                <MenuItem icon={Minus} onClick={() => (addShape("line"), close())}>
                  {SHAPES.line[lang]}
                </MenuItem>
                <MenuItem icon={MoveRight} onClick={() => (addShape("line", 1), close())}>
                  {x.lineArrow}
                </MenuItem>
                <MenuItem icon={MoveHorizontal} onClick={() => (addShape("line", 2), close())}>
                  {x.lineBoth}
                </MenuItem>
              </>
            )}
          </Menu>
          <Tool
            icon={ImagePlus}
            label={w.image}
            onClick={() => {
              swap.current = false;
              file.current?.click();
            }}
          />
          <input
            ref={file}
            type="file"
            hidden
            accept="image/png,image/jpeg,image/gif,image/webp"
            onChange={(e) => {
              const f = e.target.files?.[0];
              if (f) void addImage(f);
              e.target.value = "";
            }}
          />
          <Menu icon={Table2} label={w.table}>
            {(close) =>
              editor?.isActive("table") ? (
                <>
                  {TABLE.map(([label, run]) => (
                    <MenuItem key={label} onClick={() => (run(editor), close())}>
                      {x[label]}
                    </MenuItem>
                  ))}
                  <p className="border-t border-line px-2 pt-2 text-xs text-muted">{x.tableColor}</p>
                  <Colors
                    none={w.none}
                    onPick={(v) => (editor.chain().focus().setCellAttribute("bg", v).run(), close())}
                  />
                </>
              ) : (
                <TableGrid onPick={(r, c) => (addTable(r, c), close())} />
              )
            }
          </Menu>
          <Tool icon={ChartColumn} label={w.chart} onClick={addChart} />
          <Tool icon={Omega} label={x.symbols} onClick={() => setAsk("symbols")} />
          <Tool icon={PenLine} label={x.drawing} onClick={() => setAsk("draw")} />
          <Sep />
          <Menu
            label={x.font}
            text={<span className="block w-20 truncate text-start">{fontNow}</span>}
            disabled={!textOk}
          >
            {(close) =>
              FONTS.map((f) => (
                <MenuItem
                  key={f}
                  active={fontNow === f}
                  onClick={() => (styled("textStyle", { fontFamily: f }), close())}
                >
                  <span style={{ fontFamily: f }}>{f}</span>
                </MenuItem>
              ))
            }
          </Menu>
          <Tool icon={AArrowDown} label={x.smaller} disabled={!textOk} onClick={() => bump(-1)} />
          <Menu label={w.size} text={target?.size ?? 18} disabled={!textOk}>
            {(close) =>
              SIZES.map((v) => (
                <MenuItem key={v} active={target?.size === v} onClick={() => (size(v), close())}>
                  {v}
                </MenuItem>
              ))
            }
          </Menu>
          <Tool icon={AArrowUp} label={x.bigger} disabled={!textOk} onClick={() => bump(1)} />
          <TextMarks editor={editor} w={w} x={x} disabled={!textOk} onMark={mark} />
          <Menu icon={Baseline} label={w.color} disabled={!textOk}>
            {colors(target?.color, w.none, color)}
          </Menu>
          <Menu icon={Highlighter} label={x.highlight} disabled={!textOk}>
            {(close) => <Colors none={w.none} onPick={(v) => (styled("highlight", { color: v }), close())} />}
          </Menu>
          <Menu icon={AlignCenter} label={w.align} disabled={!textOk}>
            {(close) => (
              <>
                {(["left", "center", "right", "justify"] as const).map((a) => (
                  <MenuItem key={a} onClick={() => (align(a), close())}>
                    {a === "justify" ? x.justify : w[a]}
                  </MenuItem>
                ))}
                <span className="my-1 border-t border-line" />
                {(["top", "middle", "bottom"] as const).map((v) => (
                  <MenuItem
                    key={v}
                    active={(target?.valign ?? "top") === v}
                    onClick={() => (style({ valign: v }), close())}
                  >
                    {w[v]}
                  </MenuItem>
                ))}
              </>
            )}
          </Menu>
          <Menu icon={Pilcrow} label={x.formatMenu} disabled={!textOk}>
            {(close) => {
              const then = (fn: () => void) => () => (fn(), close());
              return (
                <>
                  <p className="px-2 pt-1 text-xs text-muted">{x.spacing}</p>
                  <div className="flex gap-1 p-1">
                    {["1", "1.15", "1.5", "2"].map((v) => (
                      <button
                        key={v}
                        type="button"
                        className="rounded-md border border-line px-2 py-1 text-sm hover:border-brand"
                        onMouseDown={(e) => e.preventDefault()}
                        onClick={then(() => styled("textStyle", { lineHeight: v }))}
                      >
                        {v}
                      </button>
                    ))}
                  </div>
                  <MenuItem onClick={then(() => blocks((a) => ({ before: a.before ? null : 10 })))}>
                    {x.before}
                  </MenuItem>
                  <MenuItem onClick={then(() => blocks((a) => ({ after: a.after ? null : 10 })))}>{x.after}</MenuItem>
                  <MenuItem onClick={then(() => indent(1))}>{x.indent}</MenuItem>
                  <MenuItem onClick={then(() => indent(-1))}>{x.outdent}</MenuItem>
                  <span className="my-1 border-t border-line" />
                  <MenuItem onClick={then(() => mark("subscript"))}>{x.sub}</MenuItem>
                  <MenuItem onClick={then(() => mark("superscript"))}>{x.sup}</MenuItem>
                  {(["upper", "lower", "capital"] as const).map((k) => (
                    <MenuItem key={k} onClick={then(() => letters(k))}>
                      {x[k]}
                    </MenuItem>
                  ))}
                  <MenuItem icon={Eraser} onClick={then(clear)}>
                    {x.clear}
                  </MenuItem>
                </>
              );
            }}
          </Menu>
          <Tool icon={List} label={w.bullets} disabled={!textOk} onClick={() => bullets("bulletList")} />
          <Tool icon={ListOrdered} label={w.numbers} disabled={!textOk} onClick={() => bullets("orderedList")} />
          <Tool
            icon={Link2}
            label={w.link}
            disabled={!editor}
            onClick={() => {
              const url = window.prompt(w.linkAsk, (editor!.getAttributes("link").href as string) ?? "https://");
              if (url === null) return;
              const href = url.trim();
              if (!href || href === "https://") editor!.chain().focus().extendMarkRange("link").unsetLink().run();
              else
                editor!
                  .chain()
                  .focus()
                  .extendMarkRange("link")
                  .setLink({ href: /^(https?:|mailto:)/i.test(href) ? href : `https://${href}` })
                  .run();
            }}
          />
          <Sep />
          <Menu icon={PaintBucket} label={w.fill} disabled={!chosen.length}>
            {colors(one?.fill, w.none, (v) => style({ fill: v ?? undefined }))}
          </Menu>
          <Menu icon={SquareDashed} label={w.stroke} disabled={!chosen.length}>
            {colors(one?.stroke, w.none, (v) => style({ stroke: v ?? undefined }))}
          </Menu>
          <Menu icon={BringToFront} label={w.arrange} disabled={!chosen.length}>
            {(close) => (
              <>
                <MenuItem icon={BringToFront} onClick={() => (deck.order(slide.id, picked, 1), close())}>
                  {w.front}
                </MenuItem>
                <MenuItem onClick={() => (deck.nudge(slide.id, picked, 1), close())}>{x.forward}</MenuItem>
                <MenuItem onClick={() => (deck.nudge(slide.id, picked, -1), close())}>{x.backward}</MenuItem>
                <MenuItem icon={SendToBack} onClick={() => (deck.order(slide.id, picked, -1), close())}>
                  {w.back}
                </MenuItem>
                <p className="border-t border-line px-2 pt-2 text-xs text-muted">{x.alignTo}</p>
                <div className="flex gap-0.5">
                  {SIDES.map(([side, icon]) => (
                    <Tool key={side} icon={icon} label={w[side]} onClick={() => (line(side), close())} />
                  ))}
                </div>
                <MenuItem disabled={chosen.length < 3} onClick={() => (place(spread(chosen, "x")), close())}>
                  {x.spreadH}
                </MenuItem>
                <MenuItem disabled={chosen.length < 3} onClick={() => (place(spread(chosen, "y")), close())}>
                  {x.spreadV}
                </MenuItem>
                <span className="my-1 border-t border-line" />
                <MenuItem icon={RotateCw} onClick={() => (turnBy(90), close())}>
                  {x.rotate}
                </MenuItem>
                <MenuItem icon={RotateCcw} onClick={() => (turnBy(-90), close())}>
                  {x.rotateBack}
                </MenuItem>
                <MenuItem
                  icon={FlipHorizontal2}
                  onClick={() => (deck.set(slide.id, picked, (e) => ({ flipX: !e.flipX || undefined })), close())}
                >
                  {x.flipX}
                </MenuItem>
                <MenuItem
                  icon={FlipVertical2}
                  onClick={() => (deck.set(slide.id, picked, (e) => ({ flipY: !e.flipY || undefined })), close())}
                >
                  {x.flipY}
                </MenuItem>
                <span className="my-1 border-t border-line" />
                <MenuItem
                  icon={Group}
                  disabled={chosen.length < 2}
                  onClick={() => (deck.group(slide.id, picked), close())}
                >
                  {x.group}
                </MenuItem>
                <MenuItem icon={Ungroup} disabled={!grouped} onClick={() => (ungroup(), close())}>
                  {x.ungroup}
                </MenuItem>
                {one?.type === "shape" && one.shape !== "line" && (
                  <>
                    <p className="border-t border-line px-2 pt-2 text-xs text-muted">{x.changeShape}</p>
                    <ShapeGrid lang={lang} value={one.shape} onPick={(s) => (style({ shape: s }), close())} />
                  </>
                )}
                {one?.type === "image" && (
                  <MenuItem
                    icon={ImagePlus}
                    onClick={() => {
                      swap.current = true;
                      file.current?.click();
                      close();
                    }}
                  >
                    {x.replaceImage}
                  </MenuItem>
                )}
                <span className="my-1 border-t border-line" />
                <MenuItem icon={Copy} onClick={() => (duplicate(), close())}>
                  {w.duplicate}
                </MenuItem>
                <MenuItem icon={Trash2} danger onClick={() => (drop(), close())}>
                  {w.remove}
                </MenuItem>
              </>
            )}
          </Menu>
          {one?.type === "chart" && <Tool icon={Ellipsis} label={w.editChart} onClick={() => setChart(one.id)} />}
          <Tool
            icon={SlidersHorizontal}
            label={x.options}
            active={panel === "format"}
            onClick={() => setPanel(panel === "format" ? null : "format")}
          />
          <Sep />
          <Menu icon={LayoutTemplate} label={x.slideTools}>
            {(close) => (
              <>
                <p className="px-2 pt-1 text-xs text-muted">{x.layout}</p>
                <div className="grid grid-cols-2 gap-1">
                  {LAYOUTS.map((l) => (
                    <button
                      key={l}
                      type="button"
                      className="grid gap-1 rounded-md p-1 text-start text-xs hover:bg-gray-100 dark:hover:bg-gray-800"
                      onClick={() => (relayout(l), close())}
                    >
                      <span className="block overflow-hidden rounded border border-line">
                        <ScaledSlide width={106} slide={PREVIEWS[l]} theme={state.theme} locale={locale} />
                      </span>
                      {w[l]}
                    </button>
                  ))}
                </div>
                <span className="my-1 border-t border-line" />
                <MenuItem
                  active={slide.skip}
                  onClick={() => (deck.setSlide(slide.id, { skip: slide.skip ? null : true }), close())}
                >
                  {x.skip}
                </MenuItem>
                <MenuItem active={state.numbers} onClick={() => (deck.setNumbers(!state.numbers), close())}>
                  {x.numbers}
                </MenuItem>
              </>
            )}
          </Menu>
          <Tool
            icon={Sparkles}
            label={x.motion}
            active={panel === "motion"}
            onClick={() => setPanel(panel === "motion" ? null : "motion")}
          />
          <Menu icon={Eye} label={x.view}>
            {(close) => (
              <>
                <MenuItem icon={LayoutGrid} active={all} onClick={() => (setAll(!all), close())}>
                  {x.gridView}
                </MenuItem>
                {(
                  [
                    ["grid", x.guides],
                    ["snap", x.snap],
                    ["gridSnap", x.snapGrid],
                    ["notes", x.showNotes],
                  ] as const
                ).map(([k, label]) => (
                  <MenuItem key={k} active={help[k]} onClick={() => (setHelp({ ...help, [k]: !help[k] }), close())}>
                    {label}
                  </MenuItem>
                ))}
                <MenuItem icon={Search} onClick={() => (setAsk("find"), close())}>
                  {x.find}
                </MenuItem>
                <MenuItem icon={Keyboard} onClick={() => (setAsk("keys"), close())}>
                  {x.keys}
                </MenuItem>
              </>
            )}
          </Menu>
          <Menu icon={Palette} label={w.theme}>
            {(close) => (
              <div className="grid gap-1">
                {THEMES.map((t) => (
                  <button
                    key={t.code}
                    type="button"
                    aria-pressed={t.code === state.theme}
                    onClick={() => (deck.setTheme(t.code), close())}
                    className={`flex items-center gap-2 rounded-md px-2 py-1.5 text-sm hover:bg-gray-100 dark:hover:bg-gray-800 ${t.code === state.theme ? "bg-brand-subtle text-brand" : ""}`}
                  >
                    <span className="flex overflow-hidden rounded border border-gray-400" aria-hidden>
                      {[t.back, t.text, t.accent, t.accent2].map((c) => (
                        <i key={c} className="h-5 w-4" style={{ background: c }} />
                      ))}
                    </span>
                    {locale === "en" ? t.name_en : t.name}
                  </button>
                ))}
              </div>
            )}
          </Menu>
        </Toolbar>
      )}
      {all && (
        <SlideGrid
          deck={deck}
          state={state}
          current={slide.id}
          canEdit={canEdit}
          locale={locale}
          w={w}
          x={x}
          onOpen={(id) => (open(id), setAll(false))}
        />
      )}
      <div className={`relative min-h-0 flex-1 max-md:flex-col-reverse ${all ? "hidden" : "flex"}`}>
        <nav
          aria-label={w.slides}
          className="flex shrink-0 gap-2 border-line bg-surface p-2 max-md:h-28 max-md:overflow-x-auto max-md:border-t md:w-52 md:flex-col md:overflow-y-auto md:border-e"
        >
          {state.slides.map((s, i) => (
            <div
              key={s.id}
              className="group relative flex shrink-0 items-start gap-1.5"
              draggable={canEdit}
              onDragStart={(e) => e.dataTransfer.setData("text/omni-slide", s.id)}
              onDragOver={(e) => e.dataTransfer.types.includes("text/omni-slide") && e.preventDefault()}
              onDrop={(e) => {
                const id = e.dataTransfer.getData("text/omni-slide");
                if (id) deck.move(id, i);
              }}
            >
              <span className="w-5 shrink-0 pt-1 text-end text-xs text-muted tabular-nums">{i + 1}</span>
              <button
                type="button"
                aria-label={`${w.slide} ${i + 1}${titleOf(s) ? ` : ${titleOf(s)}` : ""}`}
                aria-current={s === slide}
                ref={(el) => {
                  if (el && s === slide) el.scrollIntoView({ block: "nearest", inline: "nearest" });
                }}
                onClick={() => open(s.id)}
                onKeyDown={(e) => {
                  if (e.key === "ArrowDown" || e.key === "ArrowRight") step(1);
                  else if (e.key === "ArrowUp" || e.key === "ArrowLeft") step(-1);
                  else if (canEdit && e.key === "Delete") {
                    deck.remove([s.id]);
                  } else return;
                  e.preventDefault();
                }}
                className={`overflow-hidden rounded border ${s === slide ? "border-brand ring-2 ring-brand" : "border-line"} ${s.skip ? "opacity-50" : ""}`}
              >
                <ScaledSlide
                  width={150}
                  slide={s}
                  theme={state.theme}
                  locale={locale}
                  number={state.numbers ? i + 1 : undefined}
                />
              </button>
              <span className="absolute end-1 bottom-1 flex gap-1">
                {s.skip && <EyeOff className="size-4 rounded bg-surface p-0.5" aria-label={x.skipped} />}
                {hereToo
                  .filter((p) => p.s === s.id)
                  .map((p) => (
                    <i
                      key={p.client}
                      title={p.name}
                      className="size-3 rounded-full border border-white"
                      style={{ background: p.color }}
                    />
                  ))}
                {noted.has(s.id) && (
                  <button
                    type="button"
                    title={w.comments}
                    aria-label={w.comments}
                    onClick={() => onOpenComment(noted.get(s.id)![0])}
                    className="flex items-center gap-0.5 rounded bg-accent px-1 text-[10px] text-white"
                  >
                    <MessageSquare className="size-2.5" aria-hidden />
                    {noted.get(s.id)!.length}
                  </button>
                )}
              </span>
              {canEdit && (
                <span className="absolute end-0.5 top-0.5 rounded-md bg-surface opacity-0 shadow group-focus-within:opacity-100 group-hover:opacity-100 pointer-coarse:opacity-100">
                  <Menu icon={Ellipsis} label={`${w.slideMenu} ${i + 1}`}>
                    {(close) => (
                      <>
                        <MenuItem icon={Copy} onClick={() => (open(deck.add([s], s.id)), close())}>
                          {w.duplicate}
                        </MenuItem>
                        <MenuItem icon={MoveUp} disabled={!i} onClick={() => (deck.move(s.id, i - 1), close())}>
                          {w.up}
                        </MenuItem>
                        <MenuItem
                          icon={MoveDown}
                          disabled={i === state.slides.length - 1}
                          onClick={() => (deck.move(s.id, i + 1), close())}
                        >
                          {w.down}
                        </MenuItem>
                        <MenuItem
                          icon={EyeOff}
                          active={s.skip}
                          onClick={() => (deck.setSlide(s.id, { skip: s.skip ? null : true }), close())}
                        >
                          {x.skip}
                        </MenuItem>
                        <MenuItem icon={Trash2} danger onClick={() => (deck.remove([s.id]), close())}>
                          {w.remove}
                        </MenuItem>
                        <p className="border-t border-line px-2 pt-2 text-xs text-muted">{w.background}</p>
                        <Colors
                          value={s.bg}
                          none={w.themeBack}
                          onPick={(v) => (deck.setSlide(s.id, { bg: v }), close())}
                        />
                      </>
                    )}
                  </Menu>
                </span>
              )}
            </div>
          ))}
        </nav>
        <div className="flex min-h-0 min-w-0 flex-1 flex-col">
          <div
            ref={area}
            className={`relative flex min-h-0 flex-1 bg-gray-100 dark:bg-gray-950 ${zoom ? "overflow-auto p-3" : "overflow-hidden"}`}
            onKeyDownCapture={(e) => {
              // Undo goes through the presentation, also while a text is written.
              if (editing && (e.ctrlKey || e.metaKey) && ["z", "y"].includes(e.key.toLowerCase())) key(e);
            }}
            onCopy={(e) => {
              if (editing || !chosen.length) return;
              e.preventDefault();
              clip = chosen;
              e.clipboardData.setData(
                "text/plain",
                chosen.map((c) => slideText({ id: "", elements: [c] })).join("\n") || MARK,
              );
              e.clipboardData.setData(`text/${MARK}`, "1");
            }}
            onCut={(e) => {
              if (editing || !chosen.length || !canEdit) return;
              e.preventDefault();
              clip = chosen;
              e.clipboardData.setData(`text/${MARK}`, "1");
              e.clipboardData.setData("text/plain", MARK);
              drop();
            }}
            onPaste={(e) => {
              if (editing || !canEdit) return;
              e.preventDefault();
              const pictures = [...e.clipboardData.files].filter((f) => f.type.startsWith("image/"));
              const text = e.clipboardData.getData("text/plain");
              if (e.clipboardData.getData(`text/${MARK}`) && clip.length)
                put(clip.map((c) => ({ ...c, x: c.x + 24, y: c.y + 24 })));
              else if (pictures.length) pictures.forEach((f) => void addImage(f));
              else if (text)
                put([
                  {
                    type: "text",
                    x: 240,
                    y: 200,
                    w: 800,
                    h: 300,
                    size: 20,
                    doc: { type: "doc", content: blocksOf(text) },
                  },
                ]);
            }}
            onDragOver={(e) => e.dataTransfer.types.includes("Files") && e.preventDefault()}
            onDrop={(e) => {
              if (!canEdit || !e.dataTransfer.files.length) return;
              e.preventDefault();
              [...e.dataTransfer.files].filter((f) => f.type.startsWith("image/")).forEach((f) => void addImage(f));
            }}
          >
            <div className="m-auto shrink-0">
              <Stage
                key={slide.id}
                deck={deck}
                slide={slide}
                theme={state.theme}
                scale={scale}
                canEdit={canEdit}
                picked={picked}
                editing={editing}
                locale={locale}
                w={w}
                awareness={live.awareness}
                onPick={setPicked}
                onEdit={(id) => {
                  setEditing(id);
                  if (id) setPicked([]);
                }}
                onEditor={setEditor}
                onKey={key}
                onOpenChart={setChart}
                onPaint={pasteLook}
                painting={!!painted}
                snapping={help.snap}
                grid={help.grid}
                gridSnap={help.gridSnap}
                number={state.numbers ? index + 1 : undefined}
              />
            </div>
          </div>
          <div className="flex shrink-0 items-start gap-3 border-t border-line bg-surface px-3 py-2">
            {help.notes && (canEdit || slide.notes) && (
              <label className="block min-w-0 flex-1 text-xs text-muted max-md:hidden">
                {w.notes}
                <textarea
                  key={slide.id}
                  rows={2}
                  readOnly={!canEdit}
                  value={slide.notes ?? ""}
                  placeholder={w.notesHint}
                  maxLength={5000}
                  onChange={(e) => deck.setSlide(slide.id, { notes: e.target.value })}
                  className="mt-1 block w-full resize-y bg-transparent text-sm text-fg outline-none"
                />
              </label>
            )}
            <span className="ms-auto flex shrink-0 items-center gap-1">
              <button type="button" className="btn-primary" title={w.presentHint} onClick={() => present(slide.id)}>
                <Play className="size-4" aria-hidden />
                {w.present}
              </button>
              <Menu label={x.presentMenu} text="">
                {(close) => (
                  <>
                    <MenuItem icon={Play} onClick={() => (present(firstShown()), close())}>
                      {x.presentFrom}
                    </MenuItem>
                    <MenuItem onClick={() => (present(slide.id), close())}>{x.presentHere}</MenuItem>
                    <MenuItem icon={PenLine} onClick={() => (present(slide.id, { speaker: true }), close())}>
                      {x.presenterView}
                    </MenuItem>
                    <p className="border-t border-line px-2 pt-2 text-xs text-muted">{x.loop}</p>
                    {[5, 10, 20, 60].map((n) => (
                      <MenuItem key={n} onClick={() => (present(firstShown(), { every: n }), close())}>
                        {x.seconds.replace("{n}", String(n))}
                      </MenuItem>
                    ))}
                  </>
                )}
              </Menu>
            </span>
          </div>
        </div>
        {canEdit && panel === "format" && (
          <FormatPanel
            list={chosen}
            x={x}
            onSet={(p) => deck.set(slide.id, picked, p)}
            onClose={() => setPanel(null)}
          />
        )}
        {canEdit && panel === "motion" && (
          <MotionPanel
            deck={deck}
            slide={slide}
            state={state}
            picked={picked}
            locale={locale}
            x={x}
            onPick={(ids) => (setEditing(null), setPicked(ids))}
            onPreview={() => present(slide.id)}
            onClose={() => setPanel(null)}
          />
        )}
      </div>
      {ask === "find" && (
        <FindDialog
          deck={deck}
          state={state}
          canEdit={canEdit}
          w={w}
          x={x}
          onOpen={open}
          onClose={() => setAsk(null)}
        />
      )}
      {ask === "symbols" && (
        <SymbolsDialog
          onPick={(s) => {
            if (editor) editor.chain().insertContent(s).run();
            else
              put([
                {
                  type: "text",
                  x: 580,
                  y: 290,
                  w: 120,
                  h: 120,
                  size: 54,
                  valign: "middle",
                  doc: {
                    type: "doc",
                    content: [
                      { type: "paragraph", attrs: { textAlign: "center" }, content: [{ type: "text", text: s }] },
                    ],
                  },
                },
              ]);
            setAsk(null);
          }}
          onClose={() => setAsk(null)}
        />
      )}
      {ask === "draw" && (
        <DrawDialog
          onDone={(f) => {
            swap.current = false;
            void addImage(f);
          }}
          onClose={() => setAsk(null)}
        />
      )}
      {ask === "keys" && (
        <Dialog title={x.keys} closeLabel={x.close} onClose={() => setAsk(null)}>
          <p className="text-sm leading-7 whitespace-pre-line">{x.keysText}</p>
        </Dialog>
      )}
      {showing !== null && (
        <Present
          deck={state}
          show={showing}
          locale={locale}
          w={w}
          onClose={(at) => {
            showing.presenter?.close();
            setShowing(null);
            open(at);
          }}
        />
      )}
      {chart && slide.elements.find((e) => e.id === chart)?.chart && (
        <Dialog title={w.editChart} closeLabel={w.done} onClose={() => setChart(null)}>
          <ChartForm
            w={w}
            value={slide.elements.find((e) => e.id === chart)!.chart!}
            onChange={(v) => deck.set(slide.id, [chart], { chart: v })}
          />
        </Dialog>
      )}
    </div>
  );
}

const PREVIEWS = Object.fromEntries(LAYOUTS.map((l) => [l, previewOf(l)])) as Record<
  (typeof LAYOUTS)[number],
  ReturnType<typeof newSlide>
>;
/** Layouts drawn small: grey blocks stand for the texts. */
function previewOf(layout: (typeof LAYOUTS)[number]) {
  const s = newSlide(layout);
  return {
    ...s,
    elements: s.elements.map((e) =>
      e.role
        ? {
            ...e,
            type: "shape" as const,
            shape: "round" as const,
            fill: e.role === "title" ? "soft" : "#b4bdcb",
            doc: undefined,
          }
        : e,
    ),
  };
}

const WIDE: ShapeKind[] = ["rect", "round", "ellipse", "arrow", "arrowleft", "arrowboth", "chevron", "tag", "bubble"];
const SIZES = [8, 10, 12, 14, 16, 18, 20, 24, 28, 32, 36, 40, 44, 48, 54, 60, 72, 96, 120];
const SIDES: [Side, LucideIcon][] = [
  ["left", AlignStartVertical],
  ["center", AlignCenterVertical],
  ["right", AlignEndVertical],
  ["top", AlignStartHorizontal],
  ["middle", AlignCenterHorizontal],
  ["bottom", AlignEndHorizontal],
];
const TABLE = [
  ["tableRowBefore", (e: Editor) => e.chain().focus().addRowBefore().run()],
  ["tableRowAfter", (e: Editor) => e.chain().focus().addRowAfter().run()],
  ["tableColBefore", (e: Editor) => e.chain().focus().addColumnBefore().run()],
  ["tableColAfter", (e: Editor) => e.chain().focus().addColumnAfter().run()],
  ["tableRowDrop", (e: Editor) => e.chain().focus().deleteRow().run()],
  ["tableColDrop", (e: Editor) => e.chain().focus().deleteColumn().run()],
  ["tableMerge", (e: Editor) => e.chain().focus().mergeOrSplit().run()],
  ["tableHead", (e: Editor) => e.chain().focus().toggleHeaderRow().run()],
] as const;
type SimpleMark = "bold" | "italic" | "underline" | "strike" | "subscript" | "superscript";

const cased = (t: string, how: "upper" | "lower" | "capital", locale: string) =>
  how === "upper"
    ? t.toLocaleUpperCase(locale)
    : t
        .toLocaleLowerCase(locale)
        .replace(how === "capital" ? /(^|[\s'’-])\p{L}/gu : /$^/, (m) => m.toLocaleUpperCase(locale));
function fontOf(e: ElJson | undefined, theme: ReturnType<typeof themeOf>): string {
  const own = e?.doc && leaves(e.doc)[0]?.marks?.find((m) => m.type === "textStyle")?.attrs?.fontFamily;
  return (own as string | undefined) ?? (e?.role === "title" ? theme.title : theme.body);
}

function ShapeGrid({ lang, value, onPick }: { lang: 0 | 1; value?: ShapeKind; onPick: (s: ShapeKind) => void }) {
  return (
    <div className="grid grid-cols-6 gap-1 p-1">
      {(Object.keys(SHAPES) as ShapeKind[])
        .filter((s) => s !== "line")
        .map((s) => (
          <button
            key={s}
            type="button"
            title={SHAPES[s][lang]}
            aria-label={SHAPES[s][lang]}
            aria-pressed={value === s}
            onMouseDown={(e) => e.preventDefault()}
            onClick={() => onPick(s)}
            className={`flex aspect-square items-center justify-center rounded-md hover:bg-gray-100 dark:hover:bg-gray-800 ${value === s ? "bg-brand-subtle" : ""}`}
          >
            <svg viewBox="-2 -2 28 24" className="h-6 w-7" aria-hidden>
              <path
                d={shapePath(s, 24, 20)}
                fill="currentColor"
                fillOpacity={0.15}
                fillRule="evenodd"
                stroke="currentColor"
                strokeWidth={1.5}
              />
            </svg>
          </button>
        ))}
    </div>
  );
}

const leaves = (n: JSONContent): JSONContent[] => (n.type === "text" ? [n] : (n.content ?? []).flatMap(leaves));
const mapDoc = (n: JSONContent, fn: (n: JSONContent) => JSONContent): JSONContent =>
  fn(n.content ? { ...n, content: n.content.map((c) => mapDoc(c, fn)) } : n);

function TextMarks({
  editor,
  w,
  x,
  disabled,
  onMark,
}: {
  editor: Editor | null;
  w: SlideWords;
  x: ReturnType<typeof moreWords>;
  disabled: boolean;
  onMark: (m: SimpleMark) => void;
}) {
  const on = useEditorState({
    editor,
    selector: ({ editor: e }) =>
      e
        ? {
            bold: e.isActive("bold"),
            italic: e.isActive("italic"),
            underline: e.isActive("underline"),
            strike: e.isActive("strike"),
          }
        : null,
  });
  return (
    <>
      <Tool icon={Bold} label={w.bold} active={on?.bold} disabled={disabled} onClick={() => onMark("bold")} />
      <Tool icon={Italic} label={w.italic} active={on?.italic} disabled={disabled} onClick={() => onMark("italic")} />
      <Tool
        icon={Underline}
        label={w.underline}
        active={on?.underline}
        disabled={disabled}
        onClick={() => onMark("underline")}
      />
      <Tool
        icon={Strikethrough}
        label={x.strike}
        active={on?.strike}
        disabled={disabled}
        onClick={() => onMark("strike")}
      />
    </>
  );
}

function usePeers(live: Live) {
  const [peers, setPeers] = useState<{ client: number; name: string; color: string; s: string }[]>([]);
  useEffect(() => {
    const read = () =>
      setPeers(
        [...live.awareness.getStates()].flatMap(([client, s]) => {
          const at = s.slide as Anchor | undefined;
          const user = s.user as { name?: string; color?: string } | undefined;
          return client === live.doc.clientID || !at
            ? []
            : [
                {
                  client,
                  s: at.s,
                  name: user?.name ?? "",
                  color: /^#[0-9a-f]{6}$/i.test(user?.color ?? "") ? user!.color! : "#5b6678",
                },
              ];
        }),
      );
    live.awareness.on("change", read);
    read();
    return () => live.awareness.off("change", read);
  }, [live]);
  return peers;
}

function ChartForm({ w, value, onChange }: { w: SlideWords; value: ChartSpec; onChange: (v: ChartSpec) => void }) {
  const { locale } = useT();
  const cols = Math.max(2, ...value.rows.map((r) => r.length));
  const rows = value.rows.map((r) => Array.from({ length: cols }, (_, i) => r[i] ?? ""));
  const set = (r: number, c: number, block: string[][]) => {
    const next = rows.map((x) => [...x]);
    block.forEach((line, i) =>
      line.forEach((t, j) => {
        if (r + i > 60 || c + j > 8) return;
        while (next.length <= r + i) next.push([]);
        next[r + i][c + j] = t;
      }),
    );
    const width = Math.max(...next.map((x) => x.length));
    onChange({ ...value, rows: next.map((x) => Array.from({ length: width }, (_, i) => x[i] ?? "")) });
  };
  return (
    <div className="grid gap-3">
      <label className="grid gap-1 text-sm">
        {w.chartType}
        <select
          className="input"
          value={value.type}
          onChange={(e) => onChange({ ...value, type: e.target.value as ChartSpec["type"] })}
        >
          {chartTypes(locale).map(([v, t]) => (
            <option key={v} value={v}>
              {t}
            </option>
          ))}
        </select>
      </label>
      <p className="text-sm text-muted">{w.chartHint}</p>
      <div className="overflow-x-auto">
        <table>
          <tbody>
            {rows.map((r, i) => (
              <tr key={i}>
                {r.map((c, j) => (
                  <td key={j} className="p-0.5">
                    <input
                      className={`input h-8 w-28 ${i && j ? "text-end tabular-nums" : "font-medium"}`}
                      aria-label={`${i + 1}, ${j + 1}`}
                      value={c}
                      onChange={(e) => set(i, j, [[e.target.value]])}
                      onPaste={(e) => {
                        const block = parseTsv(e.clipboardData.getData("text/plain"));
                        if (block.length < 2 && block[0].length < 2) return;
                        e.preventDefault();
                        set(i, j, block);
                      }}
                    />
                  </td>
                ))}
                <td>
                  <Tool
                    icon={Minus}
                    label={w.remove}
                    disabled={rows.length < 3 || !i}
                    onClick={() => onChange({ ...value, rows: rows.filter((_, k) => k !== i) })}
                  />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div className="flex gap-2">
        <button type="button" className="btn-secondary" onClick={() => set(rows.length, 0, [[""]])}>
          {w.addRow}
        </button>
        <button type="button" className="btn-secondary" disabled={cols > 8} onClick={() => set(0, cols, [[""]])}>
          {w.addCol}
        </button>
      </div>
    </div>
  );
}
