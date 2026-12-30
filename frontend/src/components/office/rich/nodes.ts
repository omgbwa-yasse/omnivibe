import { Extension, Mark, Node, mergeAttributes } from "@tiptap/core";

import { mathElement } from "./tex";

/** Marks and blocks added to the text editors. Python knows the same names (modules/office/richtext.py, office_word). */
const script = (name: "subscript" | "superscript", tag: "sub" | "sup", key: string) =>
  Mark.create({
    name,
    excludes: "subscript superscript",
    parseHTML: () => [{ tag }],
    renderHTML: ({ HTMLAttributes }) => [tag, HTMLAttributes, 0],
    addKeyboardShortcuts() {
      return { [key]: () => this.editor.commands.toggleMark(name) };
    },
  });
export const Subscript = script("subscript", "sub", "Mod-,");
export const Superscript = script("superscript", "sup", "Mod-.");

const attr = (name: string, css: (v: string | number) => string, data = `data-${name}`) => ({
  default: null as string | number | null,
  parseHTML: (el: HTMLElement) => {
    const v = el.getAttribute(data);
    return v === null ? null : /^\d+$/.test(v) ? Number(v) : v;
  },
  renderHTML: (a: Record<string, unknown>) =>
    a[name] === null || a[name] === undefined || a[name] === ""
      ? {}
      : { [data]: String(a[name]), style: css(a[name] as string | number) },
});
const HEX = /^#[0-9a-f]{6}$/i;
export const safeColor = (v: unknown) => (HEX.test(String(v ?? "")) ? String(v) : "");
const BULLETS: Record<string, string> = {
  disc: "disc",
  circle: "circle",
  square: "square",
  dash: "'–  '",
  check: "'✓  '",
};

export const signOf = (v: unknown) => BULLETS[String(v)] ?? "disc";

/** Indent, spaces, title look, cell colours, picture place, list signs. */
export const Layout = Extension.create({
  name: "officeLayout",
  addGlobalAttributes() {
    return [
      {
        types: ["paragraph", "heading"],
        attributes: {
          indent: attr("indent", (v) => `margin-inline-start:${Math.min(12, Number(v) || 0) * 2.5}em`),
          before: attr("before", (v) => `padding-top:${Math.min(72, Number(v) || 0)}pt`),
          after: attr("after", (v) => `padding-bottom:${Math.min(72, Number(v) || 0)}pt`),
        },
      },
      { types: ["paragraph"], attributes: { look: attr("look", () => "") } },
      {
        types: ["tableCell", "tableHeader"],
        attributes: { bg: attr("bg", (v) => (safeColor(v) ? `background:${safeColor(v)}` : "")) },
      },
      {
        types: ["bulletList"],
        attributes: { sign: attr("sign", (v) => `list-style-type:${signOf(v)}`) },
      },
    ];
  },
  addKeyboardShortcuts() {
    return { "Mod-]": () => shiftIndent(this.editor, 1), "Mod-[": () => shiftIndent(this.editor, -1) };
  },
});

type Ed = import("@tiptap/core").Editor;
/** Moves a list item one level, or the paragraphs of the selection. */
export function shiftIndent(editor: Ed, by: 1 | -1): boolean {
  const item = editor.isActive("taskItem") ? "taskItem" : editor.isActive("listItem") ? "listItem" : null;
  if (item)
    return by > 0 ? editor.chain().focus().sinkListItem(item).run() : editor.chain().focus().liftListItem(item).run();
  return patchBlocks(editor, (a) => ({ indent: Math.max(0, Math.min(12, (Number(a.indent) || 0) + by)) || null }));
}
/** Changes attributes of every paragraph and heading of the selection. */
export function patchBlocks(editor: Ed, patch: (attrs: Record<string, unknown>) => Record<string, unknown>): boolean {
  const { from, to } = editor.state.selection;
  const tr = editor.state.tr;
  editor.state.doc.nodesBetween(from, to, (n, pos) => {
    if (n.type.name === "paragraph" || n.type.name === "heading")
      tr.setNodeMarkup(pos, undefined, { ...n.attrs, ...patch(n.attrs) }, n.marks);
  });
  if (!tr.docChanged) return false;
  editor.view.dispatch(tr);
  editor.view.focus();
  return true;
}

const text = (name: string, value = "") => ({
  default: value,
  parseHTML: (el: HTMLElement) => el.getAttribute(`data-${name}`) ?? value,
  renderHTML: (a: Record<string, unknown>) => ({ [`data-${name}`]: String(a[name] ?? "") }),
});

/** Person, date, document or dropdown inside a sentence. */
export const Chip = Node.create({
  name: "chip",
  group: "inline",
  inline: true,
  atom: true,
  addAttributes: () => ({ kind: text("kind"), label: text("label"), value: text("value"), options: text("options") }),
  parseHTML: () => [{ tag: "span[data-chip]" }],
  renderHTML: ({ node, HTMLAttributes }) => [
    "span",
    mergeAttributes(HTMLAttributes, { "data-chip": "", class: `office-chip office-chip-${node.attrs.kind}` }),
    String(node.attrs.label),
  ],
  renderText: ({ node }) => String(node.attrs.label),
});

export const Footnote = Node.create({
  name: "footnote",
  group: "inline",
  inline: true,
  atom: true,
  addAttributes: () => ({ note: text("note") }),
  parseHTML: () => [{ tag: "sup[data-footnote]" }],
  renderHTML: ({ node, HTMLAttributes }) => [
    "sup",
    mergeAttributes(HTMLAttributes, { "data-footnote": "", title: String(node.attrs.note) }),
  ],
  renderText: ({ node }) => ` (${node.attrs.note})`,
});

export const Bookmark = Node.create({
  name: "bookmark",
  group: "inline",
  inline: true,
  atom: true,
  addAttributes: () => ({ key: text("key"), name: text("name") }),
  parseHTML: () => [{ tag: "span[data-bookmark]" }],
  renderHTML: ({ node, HTMLAttributes }) => [
    "span",
    mergeAttributes(HTMLAttributes, {
      "data-bookmark": "",
      id: `bm-${node.attrs.key}`,
      title: String(node.attrs.name),
    }),
  ],
  renderText: () => "",
});

export const Equation = Node.create({
  name: "equation",
  group: "inline",
  inline: true,
  atom: true,
  addAttributes: () => ({ tex: text("tex") }),
  parseHTML: () => [{ tag: "span[data-equation]" }],
  renderHTML: ({ node, HTMLAttributes }) => [
    "span",
    mergeAttributes(HTMLAttributes, { "data-equation": "" }),
    String(node.attrs.tex),
  ],
  renderText: ({ node }) => String(node.attrs.tex),
  addNodeView() {
    return ({ node }) => {
      const dom = document.createElement("span");
      dom.className = "office-equation";
      dom.append(mathElement(String(node.attrs.tex)));
      return { dom };
    };
  },
});

/** Table of contents: follows the headings of the document. */
export const Toc = Node.create({
  name: "toc",
  group: "block",
  atom: true,
  addAttributes: () => ({ empty: text("empty") }),
  parseHTML: () => [{ tag: "nav[data-toc]" }],
  renderHTML: ({ HTMLAttributes }) => ["nav", mergeAttributes(HTMLAttributes, { "data-toc": "" })],
  addNodeView() {
    return ({ editor, node }) => {
      const dom = document.createElement("nav");
      dom.className = "office-toc";
      let shown = "";
      const draw = () => {
        const heads: { pos: number; level: number; label: string }[] = [];
        editor.state.doc.descendants((n, pos) => {
          if (n.type.name === "heading" && n.textContent)
            heads.push({ pos, level: Number(n.attrs.level), label: n.textContent });
          return !n.isTextblock;
        });
        const key = JSON.stringify(heads);
        if (key === shown) return;
        shown = key;
        dom.replaceChildren(
          ...(heads.length
            ? heads.map((h) => {
                const a = document.createElement("button");
                a.type = "button";
                a.textContent = h.label;
                a.style.paddingInlineStart = `${(h.level - 1) * 1.4}em`;
                a.onclick = () =>
                  (editor.view.nodeDOM(h.pos) as HTMLElement | null)?.scrollIntoView({ block: "start" });
                return a;
              })
            : [String(node.attrs.empty)]),
        );
      };
      queueMicrotask(() => !editor.isDestroyed && draw());
      editor.on("update", draw);
      return { dom, ignoreMutation: () => true, stopEvent: () => true, destroy: () => void editor.off("update", draw) };
    };
  },
});

export const EXTRA = [Subscript, Superscript, Layout, Chip, Footnote, Bookmark, Equation, Toc];
