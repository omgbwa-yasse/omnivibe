"use client";

import "../office.css";

import type { JSONContent } from "@tiptap/core";
import { useEditorState, type Editor } from "@tiptap/react";
import {
  AlignCenter,
  Baseline,
  Bold,
  BringToFront,
  ChartColumn,
  Copy,
  Ellipsis,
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
  Palette,
  Play,
  Plus,
  Redo2,
  SendToBack,
  Shapes,
  SquareDashed,
  Table2,
  Trash2,
  Type,
  Underline,
  Undo2,
} from "lucide-react";
import { useCallback, useEffect, useRef, useState, useSyncExternalStore } from "react";
import { flushSync } from "react-dom";
import { createRoot } from "react-dom/client";

import { useT } from "@/i18n/client";

import { call } from "../api";
import { Dialog } from "../dialog";
import type { Live } from "../live";
import { blocksOf } from "../markdown";
import { printHtml } from "../print";
import { Colors, Menu, MenuItem, Sep, Tool, Toolbar } from "../toolbar";
import { parseTsv } from "../sheet/view";
import type { Comment, EditorHandle } from "../types";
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
  type ChartSpec,
  type ElData,
  type ElJson,
  type Ink,
  type ShapeKind,
} from "./model";
import { Present } from "./present";
import { Stage } from "./stage";
import { ScaledSlide, SlideView } from "./view";
import { slideWords, type SlideWords } from "./words";

type Anchor = { s: string; e?: string };
/** Elements copied here, to paste on any slide. */
let clip: ElJson[] = [];
const MARK = "omni-slide-elements";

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
  const [showing, setShowing] = useState<number | null>(null);
  const [chart, setChart] = useState<string | null>(null);
  const [scale, setScale] = useState(0.6);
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
    const el = area.current!;
    const fit = () => setScale(Math.max(0.2, Math.min((el.clientWidth - 24) / W, (el.clientHeight - 24) / H)));
    const watch = new ResizeObserver(fit);
    watch.observe(el);
    return () => watch.disconnect();
  }, []);
  useEffect(() => {
    if (live.awareness.getLocalState()?.user)
      live.awareness.setLocalStateField("slide", { s: slide.id, e: editing ?? picked[0] });
  }, [live, slide.id, editing, picked]);

  /* ── Adding ── */
  const put = useCallback(
    (list: Omit<ElJson, "id" | "z">[]) => {
      setEditing(null);
      setPicked(deck.put(slide.id, list));
    },
    [deck, slide.id],
  );
  const addText = () => put([{ type: "text", x: 390, y: 300, w: 500, h: 90, size: 22, doc: emptyDoc() }]);
  const addShape = (shape: ShapeKind) =>
    put([
      shape === "line"
        ? { type: "shape", shape, x: 390, y: 356, w: 500, h: 4, stroke: "accent", doc: emptyDoc() }
        : {
            type: "shape",
            shape,
            x: 490,
            y: 260,
            w: 300,
            h: 200,
            fill: "accent",
            color: "back",
            size: 20,
            valign: "middle",
            doc: emptyDoc(),
          },
    ]);
  const addTable = () => {
    const cell = (type: string) => ({ type, content: [{ type: "paragraph" }] });
    const row = (type: string) => ({ type: "tableRow", content: [cell(type), cell(type), cell(type)] });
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
          content: [{ type: "table", content: [row("tableHeader"), row("tableCell"), row("tableCell")] }],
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
  const mark = (type: "bold" | "italic" | "underline") =>
    onText(
      (e) => e.chain().focus().toggleMark(type).run(),
      (n, on) =>
        n.type !== "text"
          ? n
          : { ...n, marks: [...(n.marks ?? []).filter((m) => m.type !== type), ...(on ? [{ type }] : [])] },
      (n) => !!n.marks?.some((m) => m.type === type),
    );
  const align = (textAlign: "left" | "center" | "right") =>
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
  const move = (dx: number, dy: number) => deck.set(slide.id, picked, (e) => ({ x: e.x + dx, y: e.y + dy }));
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
            now.current.state.slides.map((s) => (
              <SlideView key={s.id} slide={s} theme={now.current.state.theme} locale={locale} />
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
  const target = one ?? slide.elements.find((e) => e.id === editing);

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
          <Sep />
          <Tool icon={Type} label={w.text} onClick={addText} />
          <Menu icon={Shapes} label={w.shape}>
            {(close) =>
              (["rect", "round", "ellipse", "triangle", "arrow", "line"] as const).map((s) => (
                <MenuItem key={s} onClick={() => (addShape(s), close())}>
                  {w[s]}
                </MenuItem>
              ))
            }
          </Menu>
          <Tool icon={ImagePlus} label={w.image} onClick={() => file.current?.click()} />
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
          <Tool icon={Table2} label={w.table} onClick={addTable} />
          <Tool icon={ChartColumn} label={w.chart} onClick={addChart} />
          <Sep />
          <TextMarks editor={editor} w={w} disabled={!textOk} onMark={mark} />
          <Menu label={w.size} text={target?.size ?? 18} disabled={!textOk}>
            {(close) =>
              [12, 14, 16, 18, 20, 24, 28, 32, 36, 44, 54, 72].map((v) => (
                <MenuItem key={v} active={target?.size === v} onClick={() => (size(v), close())}>
                  {v}
                </MenuItem>
              ))
            }
          </Menu>
          <Menu icon={Baseline} label={w.color} disabled={!textOk}>
            {colors(target?.color, w.none, color)}
          </Menu>
          <Menu icon={AlignCenter} label={w.align} disabled={!textOk}>
            {(close) => (
              <>
                {(["left", "center", "right"] as const).map((a) => (
                  <MenuItem key={a} onClick={() => (align(a), close())}>
                    {w[a]}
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
                <MenuItem icon={SendToBack} onClick={() => (deck.order(slide.id, picked, -1), close())}>
                  {w.back}
                </MenuItem>
                <MenuItem
                  onClick={() => (deck.set(slide.id, picked, (e) => ({ x: Math.round((W - e.w) / 2) })), close())}
                >
                  {w.centerH}
                </MenuItem>
                <MenuItem
                  onClick={() => (deck.set(slide.id, picked, (e) => ({ y: Math.round((H - e.h) / 2) })), close())}
                >
                  {w.centerV}
                </MenuItem>
                <span className="my-1 border-t border-line" />
                <MenuItem icon={Copy} onClick={() => (duplicate(), close())}>
                  {w.duplicate}
                </MenuItem>
                <MenuItem icon={Trash2} danger onClick={() => (drop(), close())}>
                  {w.remove}
                </MenuItem>
                {one?.type === "image" && (
                  <label className="grid gap-1 p-2 text-xs">
                    {w.alt}
                    <input
                      className="input h-8"
                      defaultValue={one.alt}
                      maxLength={200}
                      onBlur={(e) => style({ alt: e.target.value })}
                    />
                  </label>
                )}
              </>
            )}
          </Menu>
          {one?.type === "chart" && <Tool icon={Ellipsis} label={w.editChart} onClick={() => setChart(one.id)} />}
          <Sep />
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
      <div className="flex min-h-0 flex-1 max-md:flex-col-reverse">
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
                className={`overflow-hidden rounded border ${s === slide ? "border-brand ring-2 ring-brand" : "border-line"}`}
              >
                <ScaledSlide width={150} slide={s} theme={state.theme} locale={locale} />
              </button>
              <span className="absolute end-1 bottom-1 flex gap-1">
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
            className="relative flex min-h-0 flex-1 items-center justify-center overflow-hidden bg-gray-100 dark:bg-gray-950"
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
            />
          </div>
          <div className="flex shrink-0 items-start gap-3 border-t border-line bg-surface px-3 py-2">
            {(canEdit || slide.notes) && (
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
            <button
              type="button"
              className="btn-primary ms-auto shrink-0"
              title={w.presentHint}
              onClick={() => setShowing(index)}
            >
              <Play className="size-4" aria-hidden />
              {w.present}
            </button>
          </div>
        </div>
      </div>
      {showing !== null && (
        <Present
          deck={state}
          start={showing}
          locale={locale}
          w={w}
          onClose={(at) => {
            setShowing(null);
            open(state.slides[at].id);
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

const leaves = (n: JSONContent): JSONContent[] => (n.type === "text" ? [n] : (n.content ?? []).flatMap(leaves));
const mapDoc = (n: JSONContent, fn: (n: JSONContent) => JSONContent): JSONContent =>
  fn(n.content ? { ...n, content: n.content.map((c) => mapDoc(c, fn)) } : n);

function TextMarks({
  editor,
  w,
  disabled,
  onMark,
}: {
  editor: Editor | null;
  w: SlideWords;
  disabled: boolean;
  onMark: (m: "bold" | "italic" | "underline") => void;
}) {
  const on = useEditorState({
    editor,
    selector: ({ editor: e }) =>
      e ? { bold: e.isActive("bold"), italic: e.isActive("italic"), underline: e.isActive("underline") } : null,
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
          <option value="bar">{w.bars}</option>
          <option value="line">{w.lines}</option>
          <option value="area">{w.areas}</option>
          <option value="pie">{w.pie}</option>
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
