"use client";

import "./office.css";

import type { ChainedCommands } from "@tiptap/core";
import Collaboration from "@tiptap/extension-collaboration";
import { TextSelection } from "@tiptap/pm/state";
import { EditorContent, useEditor, useEditorState, type Editor } from "@tiptap/react";
import {
  AlignCenter,
  AlignJustify,
  AlignLeft,
  AlignRight,
  Baseline,
  Bold,
  ChevronDown,
  ChevronUp,
  Eraser,
  FileCog,
  Highlighter,
  ImagePlus,
  Italic,
  Link2,
  List,
  ListChecks,
  ListOrdered,
  Minus,
  Plus,
  Quote,
  Redo2,
  Search,
  SeparatorHorizontal,
  Strikethrough,
  Table2,
  Trash2,
  Underline as UnderlineIcon,
  Undo2,
  X,
} from "lucide-react";
import { useEffect, useMemo, useRef, useState, useSyncExternalStore } from "react";

import { useT } from "@/i18n/client";

import { call } from "./api";
import type { Live } from "./live";
import { blocksOf } from "./markdown";
import { printHtml } from "./print";
import { anchorOf, CommentBoard, FIELD, PAGE, placeOf, presenceExtension, SCHEMA, type Page } from "./rich-schema";
import { Colors, Menu, MenuItem, Sep, Tool, Toolbar } from "./toolbar";
import type { Comment, EditorHandle } from "./types";

const W = {
  fr: {
    tools: "Mise en forme",
    undo: "Annuler",
    redo: "Rétablir",
    style: "Style du paragraphe",
    p: "Texte",
    h: "Titre",
    code: "Texte à chasse fixe",
    font: "Police",
    fontDefault: "Police par défaut",
    fontSize: "Taille du texte",
    normal: "Taille normale",
    spacing: "Interligne",
    bold: "Gras",
    italic: "Italique",
    underline: "Souligné",
    strike: "Barré",
    color: "Couleur du texte",
    highlight: "Surlignage",
    none: "Aucune couleur",
    left: "Aligner à gauche",
    center: "Centrer",
    right: "Aligner à droite",
    justify: "Justifier",
    align: "Alignement",
    bullet: "Liste à puces",
    ordered: "Liste numérotée",
    tasks: "Liste à cocher",
    quote: "Citation",
    link: "Lien",
    linkAsk: "Adresse du lien (vide pour le retirer)",
    image: "Insérer une image",
    table: "Tableau",
    insertTable: "Insérer un tableau 3 × 3",
    rowBefore: "Ligne au-dessus",
    rowAfter: "Ligne au-dessous",
    colBefore: "Colonne à gauche",
    colAfter: "Colonne à droite",
    delRow: "Supprimer la ligne",
    delCol: "Supprimer la colonne",
    merge: "Fusionner ou séparer les cellules",
    header: "Ligne d'en-tête",
    delTable: "Supprimer le tableau",
    rule: "Trait horizontal",
    pageBreak: "Saut de page",
    clear: "Effacer la mise en forme",
    find: "Rechercher et remplacer",
    findText: "Rechercher",
    replaceText: "Remplacer par",
    replace: "Remplacer",
    replaceAll: "Tout remplacer",
    page: "Mise en page",
    format: "Format",
    portrait: "Portrait",
    landscape: "Paysage",
    margin: "Marges (mm)",
    head: "En-tête",
    foot: "Pied de page",
    words: "{n} mots",
    outline: "Plan",
    noOutline: "Les titres du document s'afficheront ici.",
    placeholder: "Écrivez ici…",
    more: "Insérer",
  },
  en: {
    tools: "Formatting",
    undo: "Undo",
    redo: "Redo",
    style: "Paragraph style",
    p: "Text",
    h: "Heading",
    code: "Monospaced text",
    font: "Font",
    fontDefault: "Default font",
    fontSize: "Text size",
    normal: "Normal size",
    spacing: "Line spacing",
    bold: "Bold",
    italic: "Italic",
    underline: "Underline",
    strike: "Strikethrough",
    color: "Text colour",
    highlight: "Highlight",
    none: "No colour",
    left: "Align left",
    center: "Centre",
    right: "Align right",
    justify: "Justify",
    align: "Alignment",
    bullet: "Bulleted list",
    ordered: "Numbered list",
    tasks: "Checklist",
    quote: "Quote",
    link: "Link",
    linkAsk: "Link address (empty to remove it)",
    image: "Insert a picture",
    table: "Table",
    insertTable: "Insert a 3 × 3 table",
    rowBefore: "Row above",
    rowAfter: "Row below",
    colBefore: "Column to the left",
    colAfter: "Column to the right",
    delRow: "Delete the row",
    delCol: "Delete the column",
    merge: "Merge or split cells",
    header: "Header row",
    delTable: "Delete the table",
    rule: "Horizontal rule",
    pageBreak: "Page break",
    clear: "Clear formatting",
    find: "Find and replace",
    findText: "Find",
    replaceText: "Replace with",
    replace: "Replace",
    replaceAll: "Replace all",
    page: "Page setup",
    format: "Size",
    portrait: "Portrait",
    landscape: "Landscape",
    margin: "Margins (mm)",
    head: "Header",
    foot: "Footer",
    words: "{n} words",
    outline: "Outline",
    noOutline: "The headings of the document will show here.",
    placeholder: "Write here…",
    more: "Insert",
  },
};

const FONTS = ["Arial", "Calibri", "Cambria", "Courier New", "Georgia", "Times New Roman", "Verdana"];
const SIZES = ["9pt", "10pt", "11pt", "12pt", "14pt", "16pt", "18pt", "24pt", "32pt", "48pt"];
const MM: Record<Page["size"], [number, number]> = { A4: [210, 297], A5: [148, 210], Letter: [216, 279] };

/** Editor of the notes (`paged` false) and of the Word documents (`paged` true: sheet, page setup, outline). */
export function RichEditor({
  docId,
  live,
  canEdit,
  paged,
  comments,
  onHandle,
  onOpenComment,
  onError,
}: {
  docId: number;
  live: Live;
  canEdit: boolean;
  paged: boolean;
  comments: Comment[];
  onHandle: (h: EditorHandle & { print(): void }) => void;
  onOpenComment: (id: number) => void;
  onError: (e: unknown) => void;
}) {
  const { locale } = useT();
  const w = W[locale === "en" ? "en" : "fr"];
  const [board] = useState(() => new CommentBoard());
  const [finding, setFinding] = useState(false);
  useEffect(() => {
    board.onOpen(onOpenComment);
  }, [board, onOpenComment]);

  const extensions = useMemo(
    () => [
      ...SCHEMA,
      Collaboration.configure({ document: live.doc, field: FIELD }),
      presenceExtension(live.awareness, board),
    ],
    [live, board],
  );
  const editor = useEditor(
    {
      extensions,
      editable: canEdit,
      immediatelyRender: false,
      editorProps: {
        attributes: { "aria-label": w.placeholder, role: "textbox", "aria-multiline": "true", spellcheck: "true" },
        handlePaste: (_v, e) => takeFiles(e.clipboardData?.files),
        handleDrop: (_v, e) => takeFiles((e as DragEvent).dataTransfer?.files),
      },
    },
    [extensions, canEdit],
  );
  const editorRef = useRef<Editor | null>(null);
  useEffect(() => {
    editorRef.current = editor;
  }, [editor]);

  async function addImage(file: File) {
    const form = new FormData();
    form.append("file", file);
    try {
      const { src } = await call<{ src: string }>("POST", `doc/${docId}/assets`, form);
      editorRef.current
        ?.chain()
        .focus()
        .setImage({ src, alt: file.name.replace(/\.\w+$/, "") })
        .run();
    } catch (e) {
      onError(e);
    }
  }
  function takeFiles(files?: FileList | null): boolean {
    const pictures = [...(files ?? [])].filter((f) => f.type.startsWith("image/"));
    if (!pictures.length || !canEdit) return false;
    void (async () => {
      for (const f of pictures) await addImage(f);
    })();
    return true;
  }

  // The passages with a comment are redrawn when the comments change.
  useEffect(() => {
    board.show(comments);
    if (editor && !editor.isDestroyed) editor.view.dispatch(editor.state.tr.setMeta("officeComments", true));
  }, [board, comments, editor]);

  const page = usePage(live);

  useEffect(() => {
    if (!editor) return;
    const place = (c: Comment) => placeOf(editor.state, c.anchor, c.quote);
    onHandle({
      selection() {
        const { from, to, empty } = editor.state.selection;
        if (empty) return null;
        return { text: editor.state.doc.textBetween(from, to, "\n", " "), anchor: anchorOf(editor.state, from, to) };
      },
      text: () => editor.getText({ blockSeparator: "\n" }),
      goTo(c) {
        const at = place(c);
        if (!at) return false;
        const tr = editor.state.tr.setSelection(TextSelection.create(editor.state.doc, at.from, at.to));
        editor.view.dispatch(tr.scrollIntoView());
        const el = editor.view.domAtPos(at.from).node;
        (el instanceof HTMLElement ? el : el.parentElement)?.scrollIntoView({ block: "center" });
        return true;
      },
      apply(c) {
        const at = place(c);
        if (!at) return false;
        // The passage may have been edited since the suggestion: never overwrite something else.
        if (c.quote && editor.state.doc.textBetween(at.from, at.to, "\n", " ").slice(0, 500) !== c.quote) return false;
        const chain = editor.chain();
        return c.replacement
          ? chain.insertContentAt(at, { type: "text", text: c.replacement }).run()
          : chain.deleteRange(at).run();
      },
      insert(text, mode, sel) {
        const at = sel ? placeOf(editor.state, sel.anchor, sel.text) : null;
        const blocks = blocksOf(text);
        const one = blocks.length === 1 && blocks[0].type === "paragraph" ? (blocks[0].content ?? []) : null;
        if (mode === "replace") {
          if (!at) return false;
          return editor
            .chain()
            .focus()
            .insertContentAt(at, one ?? blocks)
            .run();
        }
        const end = editor.state.doc.content.size;
        const pos = mode === "after" && at ? editor.state.doc.resolve(at.to).after(1) : end;
        return editor.chain().focus().insertContentAt(pos, blocks).run();
      },
      print() {
        const clone = editor.view.dom.cloneNode(true) as HTMLElement;
        const box = document.createElement("div");
        const { size, orientation, margin, header, footer } = page;
        for (const [text, where] of [
          [header, "prepend"],
          [footer, "append"],
        ] as const) {
          if (!paged || !text) continue;
          const el = document.createElement("p");
          el.textContent = text;
          el.style.cssText = "text-align:center;font-size:9pt;color:#5b6678;margin-block:0 4mm";
          clone[where](el);
        }
        box.append(clone);
        printHtml(
          box,
          paged ? { size: `${size} ${orientation}`, margin: `${margin}mm` } : { size: "A4", margin: "20mm" },
        );
      },
    });
  }, [editor, onHandle, page, paged]);

  if (!editor) return null;
  const [pw] = page.orientation === "landscape" ? [...MM[page.size]].reverse() : MM[page.size];
  return (
    <div className="flex min-h-0 min-w-0 flex-1 flex-col">
      {canEdit && (
        <RichToolbar
          editor={editor}
          w={w}
          paged={paged}
          page={page}
          setPage={(p) =>
            live.doc.transact(() => Object.entries(p).forEach(([k, v]) => live.doc.getMap("page").set(k, v)))
          }
          onImage={(f) => void addImage(f)}
          onFind={() => setFinding((v) => !v)}
          finding={finding}
        />
      )}
      {finding && <FindBar editor={editor} w={w} canEdit={canEdit} onClose={() => setFinding(false)} />}
      <div
        className="flex min-h-0 flex-1"
        onKeyDown={(e) => {
          if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "f") {
            e.preventDefault();
            setFinding(true);
          }
        }}
      >
        {paged && <Outline editor={editor} w={w} />}
        <div className={`min-w-0 flex-1 overflow-auto ${paged ? "bg-gray-100 dark:bg-gray-950 md:p-6" : "bg-surface"}`}>
          {paged ? (
            <div
              className="office-page mx-auto min-h-full md:min-h-0"
              style={{ width: `min(100%, ${pw}mm)`, padding: `min(${page.margin}mm, 7vw)` }}
            >
              {page.header && <p className="mb-4 text-center text-xs text-[#5b6678]">{page.header}</p>}
              <EditorContent editor={editor} className="office-text text-[11pt]" />
              {page.footer && <p className="mt-6 text-center text-xs text-[#5b6678]">{page.footer}</p>}
            </div>
          ) : (
            <EditorContent editor={editor} className="office-text mx-auto max-w-3xl px-4 py-6 text-base md:px-8" />
          )}
        </div>
      </div>
    </div>
  );
}

/** Page setup shared by everyone on the document. */
function usePage(live: Live): Page {
  const map = live.doc.getMap("page");
  const raw = useSyncExternalStore(
    (fn) => {
      map.observe(fn);
      return () => map.unobserve(fn);
    },
    () => JSON.stringify(map.toJSON()),
    () => "{}",
  );
  return useMemo(() => {
    const p = { ...PAGE, ...(JSON.parse(raw) as Partial<Page>) };
    return { ...p, size: p.size in MM ? p.size : "A4", margin: Math.min(60, Math.max(5, Number(p.margin) || 25)) };
  }, [raw]);
}

type Dict = (typeof W)["fr"];

function RichToolbar({
  editor,
  w,
  paged,
  page,
  setPage,
  onImage,
  onFind,
  finding,
}: {
  editor: Editor;
  w: Dict;
  paged: boolean;
  page: Page;
  setPage: (p: Partial<Page>) => void;
  onImage: (f: File) => void;
  onFind: () => void;
  finding: boolean;
}) {
  const file = useRef<HTMLInputElement>(null);
  const s = useEditorState({
    editor,
    selector: ({ editor: e }) => ({
      bold: e.isActive("bold"),
      italic: e.isActive("italic"),
      underline: e.isActive("underline"),
      strike: e.isActive("strike"),
      bullet: e.isActive("bulletList"),
      ordered: e.isActive("orderedList"),
      tasks: e.isActive("taskList"),
      quote: e.isActive("blockquote"),
      code: e.isActive("codeBlock"),
      link: e.isActive("link"),
      table: e.isActive("table"),
      level: e.isActive("heading") ? (e.getAttributes("heading").level as number) : 0,
      align: ["center", "right", "justify"].find((a) => e.isActive({ textAlign: a })) ?? "left",
      ...(e.getAttributes("textStyle") as {
        color?: string;
        fontFamily?: string;
        fontSize?: string;
        lineHeight?: string;
      }),
      mark: e.getAttributes("highlight").color as string | undefined,
      undo: e.can().undo(),
      redo: e.can().redo(),
    }),
  });
  const run = (fn: (c: ChainedCommands) => ChainedCommands) => fn(editor.chain().focus()).run();
  const aligns = { left: AlignLeft, center: AlignCenter, right: AlignRight, justify: AlignJustify };
  return (
    <Toolbar label={w.tools}>
      <Tool icon={Undo2} label={w.undo} disabled={!s.undo} onClick={() => run((c) => c.undo())} />
      <Tool icon={Redo2} label={w.redo} disabled={!s.redo} onClick={() => run((c) => c.redo())} />
      <Sep />
      <Menu
        label={w.style}
        text={<span className="w-16 truncate text-start">{s.level ? `${w.h} ${s.level}` : s.code ? "Code" : w.p}</span>}
      >
        {(close) => (
          <>
            <MenuItem active={!s.level && !s.code} onClick={() => (run((c) => c.setParagraph()), close())}>
              {w.p}
            </MenuItem>
            {([1, 2, 3, 4] as const).map((level) => (
              <MenuItem
                key={level}
                active={s.level === level}
                onClick={() => (run((c) => c.setHeading({ level })), close())}
              >
                <span style={{ fontSize: `${1.5 - level * 0.12}em`, fontWeight: 700 }}>
                  {w.h} {level}
                </span>
              </MenuItem>
            ))}
            <MenuItem active={s.code} onClick={() => (run((c) => c.toggleCodeBlock()), close())}>
              <code>{w.code}</code>
            </MenuItem>
          </>
        )}
      </Menu>
      {paged && (
        <>
          <Menu label={w.font} text={<span className="w-20 truncate text-start">{s.fontFamily ?? w.font}</span>}>
            {(close) => (
              <>
                <MenuItem onClick={() => (run((c) => c.unsetFontFamily()), close())}>{w.fontDefault}</MenuItem>
                {FONTS.map((f) => (
                  <MenuItem
                    key={f}
                    active={s.fontFamily === f}
                    onClick={() => (run((c) => c.setFontFamily(f)), close())}
                  >
                    <span style={{ fontFamily: f }}>{f}</span>
                  </MenuItem>
                ))}
              </>
            )}
          </Menu>
          <Menu label={w.fontSize} text={<span className="w-6">{s.fontSize?.replace("pt", "") ?? "11"}</span>}>
            {(close) => (
              <>
                <MenuItem onClick={() => (run((c) => c.unsetFontSize()), close())}>{w.normal}</MenuItem>
                {SIZES.map((v) => (
                  <MenuItem key={v} active={s.fontSize === v} onClick={() => (run((c) => c.setFontSize(v)), close())}>
                    {v.replace("pt", "")}
                  </MenuItem>
                ))}
                <p className="px-2 pt-2 text-xs text-muted">{w.spacing}</p>
                {["1", "1.15", "1.5", "2"].map((v) => (
                  <MenuItem
                    key={v}
                    active={s.lineHeight === v}
                    onClick={() => (run((c) => c.setLineHeight(v)), close())}
                  >
                    {v}
                  </MenuItem>
                ))}
              </>
            )}
          </Menu>
        </>
      )}
      <Sep />
      <Tool icon={Bold} label={w.bold} active={s.bold} onClick={() => run((c) => c.toggleBold())} />
      <Tool icon={Italic} label={w.italic} active={s.italic} onClick={() => run((c) => c.toggleItalic())} />
      <Tool
        icon={UnderlineIcon}
        label={w.underline}
        active={s.underline}
        onClick={() => run((c) => c.toggleUnderline())}
      />
      <Tool icon={Strikethrough} label={w.strike} active={s.strike} onClick={() => run((c) => c.toggleStrike())} />
      <Menu icon={Baseline} label={w.color}>
        {(close) => (
          <Colors
            value={s.color}
            none={w.none}
            onPick={(v) => (run((c) => (v ? c.setColor(v) : c.unsetColor())), close())}
          />
        )}
      </Menu>
      <Menu icon={Highlighter} label={w.highlight}>
        {(close) => (
          <Colors
            value={s.mark}
            none={w.none}
            onPick={(v) => (run((c) => (v ? c.setHighlight({ color: v }) : c.unsetHighlight())), close())}
          />
        )}
      </Menu>
      <Sep />
      {paged && (
        <Menu icon={aligns[s.align as keyof typeof aligns]} label={w.align}>
          {(close) =>
            (["left", "center", "right", "justify"] as const).map((a) => (
              <MenuItem
                key={a}
                icon={aligns[a]}
                active={s.align === a}
                onClick={() => (run((c) => c.setTextAlign(a)), close())}
              >
                {w[a]}
              </MenuItem>
            ))
          }
        </Menu>
      )}
      <Tool icon={List} label={w.bullet} active={s.bullet} onClick={() => run((c) => c.toggleBulletList())} />
      <Tool icon={ListOrdered} label={w.ordered} active={s.ordered} onClick={() => run((c) => c.toggleOrderedList())} />
      <Tool icon={ListChecks} label={w.tasks} active={s.tasks} onClick={() => run((c) => c.toggleTaskList())} />
      <Sep />
      <Tool
        icon={Link2}
        label={w.link}
        active={s.link}
        onClick={() => {
          const old = editor.getAttributes("link").href as string | undefined;
          const url = window.prompt(w.linkAsk, old ?? "https://");
          if (url === null) return;
          const href = url.trim();
          if (!href || href === "https://") return void run((c) => c.extendMarkRange("link").unsetLink());
          const full = /^(https?:|mailto:|\/)/i.test(href) ? href : `https://${href}`;
          if (editor.state.selection.empty && !old)
            run((c) => c.insertContent({ type: "text", text: href, marks: [{ type: "link", attrs: { href: full } }] }));
          else run((c) => c.extendMarkRange("link").setLink({ href: full }));
        }}
      />
      <Tool icon={ImagePlus} label={w.image} onClick={() => file.current?.click()} />
      <input
        ref={file}
        type="file"
        hidden
        accept="image/png,image/jpeg,image/gif,image/webp"
        onChange={(e) => {
          const f = e.target.files?.[0];
          if (f) onImage(f);
          e.target.value = "";
        }}
      />
      <Menu icon={Table2} label={w.table}>
        {(close) =>
          s.table ? (
            <>
              {(
                [
                  [w.rowBefore, (c: ChainedCommands) => c.addRowBefore()],
                  [w.rowAfter, (c: ChainedCommands) => c.addRowAfter()],
                  [w.colBefore, (c: ChainedCommands) => c.addColumnBefore()],
                  [w.colAfter, (c: ChainedCommands) => c.addColumnAfter()],
                  [w.header, (c: ChainedCommands) => c.toggleHeaderRow()],
                  [w.merge, (c: ChainedCommands) => c.mergeOrSplit()],
                  [w.delRow, (c: ChainedCommands) => c.deleteRow()],
                  [w.delCol, (c: ChainedCommands) => c.deleteColumn()],
                ] as const
              ).map(([label, fn]) => (
                <MenuItem key={label} onClick={() => (run(fn), close())}>
                  {label}
                </MenuItem>
              ))}
              <MenuItem icon={Trash2} danger onClick={() => (run((c) => c.deleteTable()), close())}>
                {w.delTable}
              </MenuItem>
            </>
          ) : (
            <MenuItem
              icon={Plus}
              onClick={() => (run((c) => c.insertTable({ rows: 3, cols: 3, withHeaderRow: true })), close())}
            >
              {w.insertTable}
            </MenuItem>
          )
        }
      </Menu>
      <Menu icon={Plus} label={w.more}>
        {(close) => (
          <>
            <MenuItem icon={Quote} active={s.quote} onClick={() => (run((c) => c.toggleBlockquote()), close())}>
              {w.quote}
            </MenuItem>
            <MenuItem icon={Minus} onClick={() => (run((c) => c.setHorizontalRule()), close())}>
              {w.rule}
            </MenuItem>
            {paged && (
              <MenuItem
                icon={SeparatorHorizontal}
                onClick={() => (run((c) => c.insertContent([{ type: "pageBreak" }, { type: "paragraph" }])), close())}
              >
                {w.pageBreak}
              </MenuItem>
            )}
          </>
        )}
      </Menu>
      <Tool icon={Eraser} label={w.clear} onClick={() => run((c) => c.unsetAllMarks().clearNodes())} />
      <Tool icon={Search} label={w.find} active={finding} onClick={onFind} />
      {paged && <PageSetup w={w} page={page} setPage={setPage} />}
    </Toolbar>
  );
}

function PageSetup({ w, page, setPage }: { w: Dict; page: Page; setPage: (p: Partial<Page>) => void }) {
  return (
    <Menu icon={FileCog} label={w.page}>
      {() => (
        <div className="grid gap-2 p-2 text-sm">
          <label className="grid gap-1">
            {w.format}
            <select
              className="input"
              value={page.size}
              onChange={(e) => setPage({ size: e.target.value as Page["size"] })}
            >
              {Object.keys(MM).map((v) => (
                <option key={v}>{v}</option>
              ))}
            </select>
          </label>
          <select
            className="input"
            aria-label={w.page}
            value={page.orientation}
            onChange={(e) => setPage({ orientation: e.target.value as Page["orientation"] })}
          >
            <option value="portrait">{w.portrait}</option>
            <option value="landscape">{w.landscape}</option>
          </select>
          <label className="grid gap-1">
            {w.margin}
            <input
              className="input"
              type="number"
              min={5}
              max={60}
              defaultValue={page.margin}
              onBlur={(e) => setPage({ margin: Number(e.target.value) || 25 })}
            />
          </label>
          <label className="grid gap-1">
            {w.head}
            <input
              className="input"
              defaultValue={page.header}
              maxLength={200}
              onBlur={(e) => e.target.value !== page.header && setPage({ header: e.target.value })}
            />
          </label>
          <label className="grid gap-1">
            {w.foot}
            <input
              className="input"
              defaultValue={page.footer}
              maxLength={200}
              onBlur={(e) => e.target.value !== page.footer && setPage({ footer: e.target.value })}
            />
          </label>
        </div>
      )}
    </Menu>
  );
}

function Outline({ editor, w }: { editor: Editor; w: Dict }) {
  const { heads, words } = useEditorState({
    editor,
    selector: ({ editor: e }) => {
      const list: { pos: number; level: number; text: string }[] = [];
      e.state.doc.descendants((n, pos) => {
        if (n.type.name === "heading" && n.textContent) list.push({ pos, level: n.attrs.level, text: n.textContent });
        return !n.isTextblock;
      });
      return { heads: list, words: e.getText({ blockSeparator: " " }).split(/\s+/).filter(Boolean).length };
    },
  });
  return (
    <nav
      aria-label={w.outline}
      className="hidden w-56 shrink-0 flex-col overflow-y-auto border-e border-line p-3 xl:flex"
    >
      <h2 className="mb-2 text-sm font-semibold">{w.outline}</h2>
      {heads.length === 0 && <p className="text-sm text-muted">{w.noOutline}</p>}
      {heads.map((h) => (
        <button
          key={h.pos}
          type="button"
          className="truncate rounded px-2 py-1 text-start text-sm hover:bg-gray-100 dark:hover:bg-gray-800"
          style={{ paddingInlineStart: `${h.level * 0.6}rem` }}
          onClick={() => {
            editor.commands.setTextSelection(h.pos + 1);
            (editor.view.nodeDOM(h.pos) as HTMLElement | null)?.scrollIntoView({ block: "start" });
          }}
        >
          {h.text}
        </button>
      ))}
      <p className="mt-auto pt-4 text-xs text-muted">{w.words.replace("{n}", String(words))}</p>
    </nav>
  );
}

function matches(editor: Editor, text: string): { from: number; to: number }[] {
  const needle = text.toLocaleLowerCase();
  const out: { from: number; to: number }[] = [];
  if (!needle) return out;
  editor.state.doc.descendants((n, pos) => {
    if (!n.isTextblock) return true;
    const hay = n.textBetween(0, n.content.size, undefined, "￼").toLocaleLowerCase();
    for (let i = hay.indexOf(needle); i >= 0; i = hay.indexOf(needle, i + needle.length))
      out.push({ from: pos + 1 + i, to: pos + 1 + i + needle.length });
    return false;
  });
  return out;
}

function FindBar({ editor, w, canEdit, onClose }: { editor: Editor; w: Dict; canEdit: boolean; onClose: () => void }) {
  const [text, setText] = useState("");
  const [by, setBy] = useState("");
  const [at, setAt] = useState(0);
  const found = useEditorState({ editor, selector: ({ editor: e }) => matches(e, text) });
  const select = (i: number) => {
    const list = matches(editor, text);
    if (!list.length) return;
    const k = (i + list.length) % list.length;
    setAt(k);
    editor.view.dispatch(
      editor.state.tr.setSelection(TextSelection.create(editor.state.doc, list[k].from, list[k].to)).scrollIntoView(),
    );
    const el = editor.view.domAtPos(list[k].from).node.parentElement;
    el?.scrollIntoView({ block: "center" });
  };
  const put = (list: { from: number; to: number }[]) => {
    const tr = editor.state.tr;
    for (const m of [...list].reverse()) {
      if (by) tr.insertText(by, m.from, m.to);
      else tr.delete(m.from, m.to);
    }
    editor.view.dispatch(tr);
  };
  return (
    <form
      role="search"
      className="flex flex-wrap items-center gap-2 border-b border-line bg-surface px-3 py-2"
      onSubmit={(e) => {
        e.preventDefault();
        select(at + 1);
      }}
      onKeyDown={(e) => e.key === "Escape" && onClose()}
    >
      <input
        className="input w-44"
        autoFocus
        aria-label={w.findText}
        placeholder={w.findText}
        value={text}
        onChange={(e) => {
          setText(e.target.value);
          setAt(-1);
        }}
      />
      <span className="min-w-12 text-sm tabular-nums text-muted" aria-live="polite">
        {found.length ? Math.max(0, at) + 1 : 0} / {found.length}
      </span>
      <Tool icon={ChevronUp} label="↑" onClick={() => select(at - 1)} />
      <Tool icon={ChevronDown} label="↓" onClick={() => select(at + 1)} />
      {canEdit && (
        <>
          <input
            className="input w-44"
            aria-label={w.replaceText}
            placeholder={w.replaceText}
            value={by}
            onChange={(e) => setBy(e.target.value)}
          />
          <button
            type="button"
            className="btn-secondary"
            disabled={!found.length}
            onClick={() => {
              const m = matches(editor, text)[Math.max(0, at)];
              if (m) put([m]);
            }}
          >
            {w.replace}
          </button>
          <button
            type="button"
            className="btn-secondary"
            disabled={!found.length}
            onClick={() => put(matches(editor, text))}
          >
            {w.replaceAll}
          </button>
        </>
      )}
      <Tool icon={X} label="Esc" onClick={onClose} />
    </form>
  );
}
