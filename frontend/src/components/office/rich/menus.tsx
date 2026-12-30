"use client";

import type { ChainedCommands, Editor } from "@tiptap/core";
import { useEditorState } from "@tiptap/react";
import {
  AppWindow,
  Bookmark,
  Calendar,
  CaseSensitive,
  CheckCheck,
  ChevronDownSquare,
  Columns3,
  Eraser,
  FileDigit,
  Footprints,
  Hash,
  ImagePlus,
  IndentDecrease,
  IndentIncrease,
  Keyboard,
  LayoutTemplate,
  Link2,
  ListTree,
  Maximize,
  Mic,
  PenLine,
  Sigma,
  Smile,
  SpellCheck,
  Stamp,
  Subscript as SubIcon,
  Superscript as SupIcon,
  Table2,
  TableOfContents,
  TextSelect,
  ZoomIn,
} from "lucide-react";
import { useState } from "react";

import { Dialog } from "../dialog";
import type { Page } from "../rich-schema";
import { Colors, Menu, MenuItem } from "../toolbar";
import { building, changeCase, choiceChip, dateChip, isoDay, setChecks, stats, type BlockName } from "./actions";
import { patchBlocks, shiftIndent } from "./nodes";
import type { RichWords } from "./words";

export type RichView = { zoom: number; outline: boolean; pageless: boolean; spell: boolean };
export type RichAsk =
  | { do: "link" }
  | { do: "symbols" }
  | { do: "draw" }
  | { do: "count" }
  | { do: "keys" }
  | { do: "text"; title: string; help?: string; value: string; onOk: (v: string) => void };

export const line = <span className="my-1 border-t border-line" aria-hidden />;

export function TableGrid({ onPick }: { onPick: (rows: number, cols: number) => void }) {
  const [over, setOver] = useState([0, 0]);
  return (
    <div className="p-1">
      <div className="grid w-fit grid-cols-8 gap-0.5" onMouseLeave={() => setOver([0, 0])}>
        {Array.from({ length: 64 }, (_, i) => {
          const [r, c] = [Math.floor(i / 8) + 1, (i % 8) + 1];
          return (
            <button
              key={i}
              type="button"
              aria-label={`${r} × ${c}`}
              onMouseEnter={() => setOver([r, c])}
              onFocus={() => setOver([r, c])}
              onMouseDown={(e) => e.preventDefault()}
              onClick={() => onPick(r, c)}
              className={`size-6 rounded-sm border ${r <= over[0] && c <= over[1] ? "border-brand bg-brand-subtle" : "border-line"}`}
            />
          );
        })}
      </div>
      <p className="pt-1 text-center text-xs text-muted">{over[0] ? `${over[0]} × ${over[1]}` : "\u00a0"}</p>
    </div>
  );
}

/** Row of menus above the buttons: everything that has no button of its own. */
export function RichMenus({
  editor,
  w,
  locale,
  paged,
  page,
  setPage,
  view,
  setView,
  onImage,
  onAsk,
  voice,
}: {
  editor: Editor;
  w: RichWords;
  locale: string;
  paged: boolean;
  page: Page;
  setPage: (p: Partial<Page>) => void;
  view: RichView;
  setView: (v: Partial<RichView>) => void;
  onImage: () => void;
  onAsk: (a: RichAsk) => void;
  voice: { on: boolean; toggle: () => void };
}) {
  const s = useEditorState({
    editor,
    selector: ({ editor: e }) => ({
      sub: e.isActive("subscript"),
      sup: e.isActive("superscript"),
      bullet: e.isActive("bulletList"),
      ordered: e.isActive("orderedList"),
      sign: e.getAttributes("bulletList").sign as string | null,
      type: e.getAttributes("orderedList").type as string | null,
      start: e.getAttributes("orderedList").start as number | null,
      empty: e.state.selection.empty,
      height: e.getAttributes("textStyle").lineHeight as string | undefined,
      para: { ...e.getAttributes("paragraph"), ...e.getAttributes("heading") } as { before?: number; after?: number },
      image: e.isActive("image") ? (e.getAttributes("image") as { alt?: string }) : null,
    }),
  });
  const run = (fn: (c: ChainedCommands) => ChainedCommands) => fn(editor.chain().focus()).run();
  const put = (content: unknown) => run((c) => c.insertContent(content as never));
  return (
    <div className="flex shrink-0 items-center gap-0.5 overflow-x-auto bg-surface px-2 pt-1" role="menubar">
      <Menu label={w.insert} text={w.insert}>
        {(close) => {
          const then = (fn: () => void) => () => (close(), fn());
          return (
            <>
              <MenuItem icon={ImagePlus} onClick={then(onImage)}>
                {w.picture}
              </MenuItem>
              <MenuItem icon={PenLine} onClick={then(() => onAsk({ do: "draw" }))}>
                {w.drawing}
              </MenuItem>
              <details>
                <summary className="flex cursor-pointer items-center gap-2 rounded-md px-2 py-1.5 text-sm hover:bg-gray-100 dark:hover:bg-gray-800">
                  <Table2 className="size-4" aria-hidden /> {w.table}
                </summary>
                <TableGrid
                  onPick={(rows, cols) => (close(), run((c) => c.insertTable({ rows, cols, withHeaderRow: rows > 1 })))}
                />
              </details>
              <MenuItem icon={Link2} onClick={then(() => onAsk({ do: "link" }))}>
                {w.linkText}
              </MenuItem>
              <MenuItem
                icon={Bookmark}
                onClick={then(() =>
                  onAsk({
                    do: "text",
                    title: w.bookmark,
                    help: w.bookmarkAsk,
                    value: "",
                    onOk: (name) =>
                      put({ type: "bookmark", attrs: { key: Math.random().toString(36).slice(2, 9), name } }),
                  }),
                )}
              >
                {w.bookmark}
              </MenuItem>
              {line}
              <details>
                <summary className="flex cursor-pointer items-center gap-2 rounded-md px-2 py-1.5 text-sm hover:bg-gray-100 dark:hover:bg-gray-800">
                  <LayoutTemplate className="size-4" aria-hidden /> {w.blocks}
                </summary>
                {(["meeting", "email", "tracker", "decisions"] as BlockName[]).map((b) => (
                  <MenuItem key={b} onClick={then(() => put(building(b, locale)))}>
                    <span className="ps-6">{w[b]}</span>
                  </MenuItem>
                ))}
              </details>
              <MenuItem icon={Calendar} onClick={then(() => put(dateChip(isoDay(), locale)))}>
                {w.date}
              </MenuItem>
              <MenuItem
                icon={ChevronDownSquare}
                onClick={then(() =>
                  onAsk({
                    do: "text",
                    title: w.dropdown,
                    help: w.dropdownAsk,
                    value: w.dropdownDefault,
                    onOk: (v) => put(choiceChip(v)),
                  }),
                )}
              >
                {w.dropdown}
              </MenuItem>
              {line}
              <MenuItem
                icon={Sigma}
                onClick={then(() =>
                  onAsk({
                    do: "text",
                    title: w.equation,
                    help: w.equationHelp,
                    value: "",
                    onOk: (tex) => put({ type: "equation", attrs: { tex } }),
                  }),
                )}
              >
                {w.equation}
              </MenuItem>
              <MenuItem icon={Smile} onClick={then(() => onAsk({ do: "symbols" }))}>
                {w.symbols}
              </MenuItem>
              <MenuItem
                icon={Footprints}
                onClick={then(() =>
                  onAsk({
                    do: "text",
                    title: w.footnote,
                    help: w.footnoteAsk,
                    value: "",
                    onOk: (note) => put({ type: "footnote", attrs: { note } }),
                  }),
                )}
              >
                {w.footnote}
              </MenuItem>
              <MenuItem
                icon={TableOfContents}
                onClick={then(() => put([{ type: "toc", attrs: { empty: w.tocEmpty } }, { type: "paragraph" }]))}
              >
                {w.toc}
              </MenuItem>
            </>
          );
        }}
      </Menu>
      <Menu label={w.format} text={w.format}>
        {(close) => {
          const then = (fn: () => void) => () => (close(), fn());
          return (
            <>
              <MenuItem icon={SupIcon} active={s.sup} onClick={then(() => run((c) => c.toggleMark("superscript")))}>
                {w.sup}
              </MenuItem>
              <MenuItem icon={SubIcon} active={s.sub} onClick={then(() => run((c) => c.toggleMark("subscript")))}>
                {w.sub}
              </MenuItem>
              {(["upper", "lower", "capital"] as const).map((k) => (
                <MenuItem key={k} icon={CaseSensitive} disabled={s.empty} onClick={then(() => changeCase(editor, k))}>
                  {w[k]}
                </MenuItem>
              ))}
              {line}
              <MenuItem icon={IndentIncrease} onClick={() => shiftIndent(editor, 1)}>
                {w.indent}
              </MenuItem>
              <MenuItem icon={IndentDecrease} onClick={() => shiftIndent(editor, -1)}>
                {w.outdent}
              </MenuItem>
              <p className="px-2 pt-2 text-xs text-muted">{w.spacing}</p>
              <div className="flex gap-1 px-1">
                {["1", "1.15", "1.5", "2"].map((v) => (
                  <button
                    key={v}
                    type="button"
                    aria-pressed={s.height === v}
                    onMouseDown={(e) => e.preventDefault()}
                    onClick={() => run((c) => c.setLineHeight(v))}
                    className={`flex-1 rounded-md border py-1 text-sm ${s.height === v ? "border-brand text-brand" : "border-line"}`}
                  >
                    {locale === "en" ? v : v.replace(".", ",")}
                  </button>
                ))}
              </div>
              {(["before", "after"] as const).map((k) => (
                <MenuItem
                  key={k}
                  active={!!s.para[k]}
                  onClick={then(() => patchBlocks(editor, (a) => ({ [k]: a[k] ? null : 10 })))}
                >
                  {w[k]}
                </MenuItem>
              ))}
              {s.bullet && (
                <>
                  <p className="px-2 pt-2 text-xs text-muted">{w.bullets}</p>
                  <div className="flex gap-1 px-1">
                    {(
                      [
                        ["disc", "●"],
                        ["circle", "○"],
                        ["square", "■"],
                        ["dash", "–"],
                        ["check", "✓"],
                      ] as const
                    ).map(([k, sign]) => (
                      <button
                        key={k}
                        type="button"
                        aria-pressed={(s.sign ?? "disc") === k}
                        className="flex-1 rounded-md border border-line py-1 aria-pressed:border-brand aria-pressed:text-brand"
                        onMouseDown={(e) => e.preventDefault()}
                        onClick={() => run((c) => c.updateAttributes("bulletList", { sign: k === "disc" ? null : k }))}
                      >
                        {sign}
                      </button>
                    ))}
                  </div>
                </>
              )}
              {s.ordered && (
                <>
                  <p className="px-2 pt-2 text-xs text-muted">{w.numbers}</p>
                  <div className="flex gap-1 px-1">
                    {["1", "a", "A", "i", "I"].map((k) => (
                      <button
                        key={k}
                        type="button"
                        aria-pressed={(s.type ?? "1") === k}
                        className="flex-1 rounded-md border border-line py-1 aria-pressed:border-brand aria-pressed:text-brand"
                        onMouseDown={(e) => e.preventDefault()}
                        onClick={() => run((c) => c.updateAttributes("orderedList", { type: k === "1" ? null : k }))}
                      >
                        {k}.
                      </button>
                    ))}
                  </div>
                  <label className="flex items-center gap-2 px-2 py-1 text-sm">
                    {w.restart}
                    <input
                      type="number"
                      min={0}
                      className="input h-8 w-20"
                      defaultValue={s.start ?? 1}
                      onChange={(e) =>
                        editor.commands.updateAttributes("orderedList", {
                          start: Math.max(0, Number(e.target.value) || 1),
                        })
                      }
                    />
                  </label>
                </>
              )}
              {s.image && (
                <>
                  <p className="px-2 pt-2 text-xs text-muted">{w.picture}</p>
                  {(
                    [
                      [w.full100, 640],
                      [w.half, 320],
                      [w.original, null],
                    ] as const
                  ).map(([label, width]) => (
                    <MenuItem
                      key={label}
                      onClick={then(() => run((c) => c.updateAttributes("image", { width, height: null })))}
                    >
                      {label}
                    </MenuItem>
                  ))}
                  <label className="grid gap-1 px-2 py-1 text-xs">
                    {w.alt}
                    <input
                      className="input h-8"
                      maxLength={200}
                      defaultValue={s.image.alt ?? ""}
                      onBlur={(e) => editor.commands.updateAttributes("image", { alt: e.target.value })}
                    />
                  </label>
                </>
              )}
              {paged && (
                <>
                  {line}
                  <p className="flex items-center gap-2 px-2 pt-1 text-xs text-muted">
                    <Columns3 className="size-4" aria-hidden /> {w.columns}
                  </p>
                  <div className="flex gap-1 px-1">
                    {[1, 2, 3].map((n) => (
                      <button
                        key={n}
                        type="button"
                        aria-pressed={page.columns === n}
                        className="flex-1 rounded-md border border-line py-1 aria-pressed:border-brand aria-pressed:text-brand"
                        onClick={() => setPage({ columns: n })}
                      >
                        {n}
                      </button>
                    ))}
                  </div>
                  <p className="flex items-center gap-2 px-2 pt-2 text-xs text-muted">
                    <FileDigit className="size-4" aria-hidden /> {w.pageNumbers}
                  </p>
                  <div className="flex gap-1 px-1">
                    {(
                      [
                        ["", w.noNumbers],
                        ["header", w.inHeader],
                        ["footer", w.inFooter],
                      ] as const
                    ).map(([v, label]) => (
                      <button
                        key={v}
                        type="button"
                        aria-pressed={page.numbers === v}
                        className="flex-1 rounded-md border border-line py-1 text-sm aria-pressed:border-brand aria-pressed:text-brand"
                        onClick={() => setPage({ numbers: v })}
                      >
                        {label}
                      </button>
                    ))}
                  </div>
                  <label className="grid gap-1 px-2 py-2 text-xs">
                    <span className="flex items-center gap-2">
                      <Stamp className="size-4" aria-hidden /> {w.watermark}
                    </span>
                    <input
                      className="input h-8"
                      maxLength={40}
                      defaultValue={page.watermark}
                      onBlur={(e) => e.target.value !== page.watermark && setPage({ watermark: e.target.value.trim() })}
                    />
                  </label>
                  <p className="px-2 text-xs text-muted">{w.pageColor}</p>
                  <Colors value={page.color} none={w.none} onPick={(v) => setPage({ color: v ?? "" })} />
                </>
              )}
              {line}
              <MenuItem icon={Eraser} onClick={then(() => run((c) => c.unsetAllMarks().clearNodes()))}>
                {w.unformat}
              </MenuItem>
            </>
          );
        }}
      </Menu>
      <Menu label={w.view} text={w.view}>
        {(close) => (
          <>
            <p className="flex items-center gap-2 px-2 pt-1 text-xs text-muted">
              <ZoomIn className="size-4" aria-hidden /> {w.zoom}
            </p>
            <div className="grid grid-cols-4 gap-1 p-1">
              {[50, 75, 90, 100, 125, 150, 175, 200].map((z) => (
                <button
                  key={z}
                  type="button"
                  aria-pressed={view.zoom === z}
                  className="rounded-md border border-line py-1 text-sm aria-pressed:border-brand aria-pressed:text-brand"
                  onClick={() => setView({ zoom: z })}
                >
                  {z} %
                </button>
              ))}
            </div>
            {paged && (
              <>
                <MenuItem icon={ListTree} active={view.outline} onClick={() => setView({ outline: !view.outline })}>
                  {w.outline}
                </MenuItem>
                <MenuItem icon={AppWindow} active={view.pageless} onClick={() => setView({ pageless: !view.pageless })}>
                  {w.pageless}
                </MenuItem>
              </>
            )}
            <MenuItem
              icon={Maximize}
              onClick={() => {
                close();
                if (document.fullscreenElement) void document.exitFullscreen();
                else void document.documentElement.requestFullscreen?.().catch(() => undefined);
              }}
            >
              {w.full}
            </MenuItem>
          </>
        )}
      </Menu>
      <Menu label={w.toolsMenu} text={w.toolsMenu}>
        {(close) => {
          const then = (fn: () => void) => () => (close(), fn());
          return (
            <>
              <MenuItem icon={Hash} onClick={then(() => onAsk({ do: "count" }))}>
                {w.count}
              </MenuItem>
              <MenuItem icon={Mic} active={voice.on} onClick={then(voice.toggle)}>
                {voice.on ? w.voiceStop : w.voice}
                <span className="block text-xs text-muted">{w.voiceNote}</span>
              </MenuItem>
              <MenuItem icon={SpellCheck} active={view.spell} onClick={() => setView({ spell: !view.spell })}>
                {w.spell}
              </MenuItem>
              {line}
              <MenuItem icon={CheckCheck} onClick={then(() => setChecks(editor, "check"))}>
                {w.checkAll}
              </MenuItem>
              <MenuItem onClick={then(() => setChecks(editor, "uncheck"))}>{w.uncheckAll}</MenuItem>
              <MenuItem onClick={then(() => setChecks(editor, "drop"))}>{w.dropChecked}</MenuItem>
              {line}
              <MenuItem icon={TextSelect} onClick={then(() => run((c) => c.selectAll()))}>
                {w.selectAll}
              </MenuItem>
              <MenuItem icon={Keyboard} onClick={then(() => onAsk({ do: "keys" }))}>
                {w.shortcuts}
              </MenuItem>
            </>
          );
        }}
      </Menu>
    </div>
  );
}

const KEYS: [string, string, string][] = [
  ["Ctrl + B / I / U", "Gras, italique, souligné", "Bold, italic, underline"],
  ["Ctrl + Maj + S", "Barré", "Strikethrough"],
  ["Ctrl + . / Ctrl + ,", "Exposant, indice", "Superscript, subscript"],
  ["Ctrl + Alt + 1…4", "Titres 1 à 4", "Headings 1 to 4"],
  ["Ctrl + Maj + 7 / 8 / 9", "Liste numérotée, à puces, de tâches", "Numbered, bulleted, task list"],
  ["Ctrl + ] / Ctrl + [", "Retrait", "Indent"],
  ["Ctrl + Maj + L / E / R / J", "Alignement", "Alignment"],
  ["Ctrl + F", "Rechercher et remplacer", "Find and replace"],
  ["Ctrl + Maj + V", "Coller sans la mise en forme", "Paste without formatting"],
  ["Ctrl + Z / Ctrl + Maj + Z", "Annuler, rétablir", "Undo, redo"],
  ["@", "Personne, date, document ou bloc", "Person, date, document or block"],
  [
    "# , - , 1. , [ ]",
    "Titre, puce, numéro, case à cocher en début de ligne",
    "Heading, bullet, number, checkbox at line start",
  ],
];

export function RichDialogs({
  ask,
  editor,
  w,
  locale,
  onClose,
}: {
  ask: Exclude<RichAsk, { do: "draw" } | { do: "symbols" }>;
  editor: Editor;
  w: RichWords;
  locale: string;
  onClose: () => void;
}) {
  if (ask.do === "keys")
    return (
      <Dialog title={w.shortcuts} closeLabel={w.close} onClose={onClose}>
        <dl className="grid grid-cols-[auto_1fr] gap-x-4 gap-y-2 text-sm">
          {KEYS.map(([k, fr, en]) => (
            <div key={k} className="contents">
              <dt>
                <kbd className="rounded border border-line px-1.5 py-0.5">{k}</kbd>
              </dt>
              <dd>{locale === "en" ? en : fr}</dd>
            </div>
          ))}
        </dl>
      </Dialog>
    );
  if (ask.do === "count") {
    const all = stats(editor, false);
    const part = editor.state.selection.empty ? null : stats(editor, true);
    return (
      <Dialog title={w.count} closeLabel={w.close} onClose={onClose}>
        <table className="w-full text-sm">
          <thead>
            <tr className="text-end text-muted">
              <th />
              {part && <th className="p-1 text-end font-medium">{w.selected}</th>}
              <th className="p-1 text-end font-medium">{w.whole}</th>
            </tr>
          </thead>
          <tbody>
            {(["words", "chars", "charsBare", "paragraphs", "reading"] as const).map((k) => (
              <tr key={k} className="border-t border-line tabular-nums">
                <th className="p-1.5 text-start font-normal">{w[k]}</th>
                {part && <td className="p-1.5 text-end">{part[k].toLocaleString(locale)}</td>}
                <td className="p-1.5 text-end">{all[k].toLocaleString(locale)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </Dialog>
    );
  }
  if (ask.do === "link") return <LinkDialog editor={editor} w={w} onClose={onClose} />;
  return (
    <Dialog title={ask.title} closeLabel={w.close} onClose={onClose}>
      <form
        className="grid gap-3"
        onSubmit={(e) => {
          e.preventDefault();
          const v = String(new FormData(e.currentTarget).get("v")).trim();
          onClose();
          if (v) ask.onOk(v);
        }}
      >
        <label className="grid gap-1 text-sm">
          {ask.help ?? ask.title}
          <textarea name="v" className="input" rows={2} autoFocus defaultValue={ask.value} maxLength={2000} />
        </label>
        <button className="btn-primary justify-self-start">{w.ok}</button>
      </form>
    </Dialog>
  );
}

function LinkDialog({ editor, w, onClose }: { editor: Editor; w: RichWords; onClose: () => void }) {
  const old = editor.getAttributes("link").href as string | undefined;
  const marks: { key: string; name: string }[] = [];
  editor.state.doc.descendants((n) => {
    if (n.type.name === "bookmark") marks.push({ key: n.attrs.key, name: n.attrs.name });
  });
  const save = (href: string, label = href) => {
    onClose();
    if (editor.state.selection.empty && !old)
      editor
        .chain()
        .focus()
        .insertContent({ type: "text", text: label, marks: [{ type: "link", attrs: { href } }] })
        .run();
    else editor.chain().focus().extendMarkRange("link").setLink({ href }).run();
  };
  return (
    <Dialog title={w.linkText} closeLabel={w.close} onClose={onClose}>
      <form
        className="grid gap-3"
        onSubmit={(e) => {
          e.preventDefault();
          const url = String(new FormData(e.currentTarget).get("url")).trim();
          if (url)
            save(
              /^(https?:|mailto:|\/|#)/i.test(url) ? url : /^\S+@\S+$/.test(url) ? `mailto:${url}` : `https://${url}`,
              url,
            );
        }}
      >
        <input
          name="url"
          className="input"
          autoFocus
          aria-label={w.linkText}
          placeholder="https://"
          defaultValue={old ?? ""}
        />
        <div className="flex flex-wrap gap-2">
          <button className="btn-primary">{w.ok}</button>
          {old && (
            <>
              <button
                type="button"
                className="btn-secondary"
                onClick={() => (onClose(), editor.chain().focus().extendMarkRange("link").unsetLink().run())}
              >
                {w.removeLink}
              </button>
              <button type="button" className="btn-secondary" onClick={() => (onClose(), openLink(old))}>
                {w.openLink}
              </button>
            </>
          )}
        </div>
        {marks.length > 0 && (
          <div>
            <p className="mb-1 text-sm text-muted">{w.toBookmark}</p>
            {marks.map((m) => (
              <button
                key={m.key}
                type="button"
                className="me-1 mb-1 rounded-md border border-line px-2 py-1 text-sm hover:border-brand"
                onClick={() => save(`#bm-${m.key}`, m.name)}
              >
                {m.name}
              </button>
            ))}
          </div>
        )}
      </form>
    </Dialog>
  );
}

export function openLink(href: string) {
  if (href.startsWith("#")) document.getElementById(href.slice(1))?.scrollIntoView({ block: "center" });
  else if (/^(https?:|mailto:|\/(?!\/))/i.test(href)) window.open(href, "_blank", "noopener,noreferrer");
}
