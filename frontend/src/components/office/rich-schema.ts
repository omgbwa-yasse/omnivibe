import { Extension, Node, getSchema, mergeAttributes, type Extensions } from "@tiptap/core";
import { Highlight } from "@tiptap/extension-highlight";
import { Image } from "@tiptap/extension-image";
import { TaskItem, TaskList } from "@tiptap/extension-list";
import { TableKit } from "@tiptap/extension-table";
import { TextAlign } from "@tiptap/extension-text-align";
import { TextStyleKit } from "@tiptap/extension-text-style";
import { Plugin, PluginKey } from "@tiptap/pm/state";
import { Decoration, DecorationSet } from "@tiptap/pm/view";
import StarterKit from "@tiptap/starter-kit";
import {
  absolutePositionToRelativePosition,
  prosemirrorJSONToYXmlFragment,
  relativePositionToAbsolutePosition,
  yCursorPlugin,
  ySyncPluginKey,
  yXmlFragmentToProsemirrorJSON,
} from "@tiptap/y-tiptap";
import type { EditorState } from "@tiptap/pm/state";
import type { Awareness } from "y-protocols/awareness";
import * as Y from "yjs";

import type { Codec } from "./live";
import { EXTRA } from "./rich/nodes";
import type { Comment } from "./types";

/** Name of the shared text inside the Yjs document. */
export const FIELD = "content";

const PageBreak = Node.create({
  name: "pageBreak",
  group: "block",
  atom: true,
  parseHTML: () => [{ tag: "div[data-page-break]" }],
  renderHTML: ({ HTMLAttributes }) => ["div", mergeAttributes(HTMLAttributes, { "data-page-break": "" })],
});

/** The marks and blocks a text may hold. Python reads the same names (modules/office/richtext.py, office_word). */
export const SCHEMA: Extensions = [
  StarterKit.configure({
    undoRedo: false,
    heading: { levels: [1, 2, 3, 4] },
    link: { openOnClick: false, autolink: true, protocols: ["http", "https", "mailto"] },
  }),
  TextStyleKit,
  Highlight.configure({ multicolor: true }),
  TextAlign.configure({ types: ["heading", "paragraph"], alignments: ["left", "center", "right", "justify"] }),
  TaskList,
  TaskItem.configure({ nested: true }),
  Image.configure({
    resize: {
      enabled: true,
      directions: ["bottom-right", "bottom-left"],
      minWidth: 40,
      alwaysPreserveAspectRatio: true,
    },
  }),
  TableKit.configure({ table: { resizable: true } }),
  PageBreak,
  ...EXTRA,
];

export type Page = {
  size: "A4" | "A5" | "Letter";
  orientation: "portrait" | "landscape";
  margin: number;
  header: string;
  footer: string;
  numbers: "" | "header" | "footer";
  columns: number;
  watermark: string;
  color: string;
};
export const PAGE: Page = {
  size: "A4",
  orientation: "portrait",
  margin: 25,
  header: "",
  footer: "",
  numbers: "",
  columns: 1,
  watermark: "",
  color: "",
};

export const richCodec: Codec = {
  build(doc, content) {
    const json = (content ?? { type: "doc", content: [{ type: "paragraph" }] }) as { page?: Partial<Page> };
    const { page, ...body } = json;
    prosemirrorJSONToYXmlFragment(getSchema(SCHEMA), body, doc.getXmlFragment(FIELD));
    if (page) for (const [k, v] of Object.entries(page)) doc.getMap("page").set(k, v);
  },
  read(doc) {
    const page = doc.getMap("page").toJSON();
    const json = yXmlFragmentToProsemirrorJSON(doc.getXmlFragment(FIELD));
    return Object.keys(page).length ? { ...json, page } : json;
  },
};

/* ── Places in the text that survive the edits of the others ─────────────────────────────────────── */
export type Anchor = { from: unknown; to: unknown };
type SyncState = { type: Y.XmlFragment; doc: Y.Doc; binding: { mapping: never } | null };

export function anchorOf(state: EditorState, from: number, to: number): Anchor | null {
  const y = ySyncPluginKey.getState(state) as SyncState | undefined;
  if (!y?.binding) return null;
  const rel = (pos: number) =>
    Y.relativePositionToJSON(absolutePositionToRelativePosition(pos, y.type, y.binding!.mapping));
  return { from: rel(from), to: rel(to) };
}

function findText(state: EditorState, quote: string): { from: number; to: number } | null {
  if (!quote) return null;
  let found: { from: number; to: number } | null = null;
  state.doc.descendants((node, pos) => {
    if (found || !node.isTextblock) return !found;
    const at = node.textBetween(0, node.content.size, undefined, "￼").indexOf(quote);
    if (at >= 0) found = { from: pos + 1 + at, to: pos + 1 + at + quote.length };
    return false;
  });
  return found;
}

/** Where a comment is now: its anchor first, else the first identical passage (after a restored version). */
export function placeOf(state: EditorState, anchor: unknown, quote: string): { from: number; to: number } | null {
  const y = ySyncPluginKey.getState(state) as SyncState | undefined;
  const a = anchor as Anchor | null;
  if (a?.from && a.to && y?.binding) {
    try {
      const abs = (rel: unknown) =>
        relativePositionToAbsolutePosition(y.doc, y.type, Y.createRelativePositionFromJSON(rel), y.binding!.mapping) as
          number | null;
      const from = abs(a.from);
      const to = abs(a.to);
      if (from !== null && to !== null && to > from && to <= state.doc.content.size) return { from, to };
    } catch {
      /* the anchor belongs to a previous state of the text: look for the passage */
    }
  }
  return findText(state, quote);
}

const commentsKey = new PluginKey("officeComments");

/** Comments known by the drawing plugin, which lives outside React. */
export class CommentBoard {
  private list: Comment[] = [];
  private open: (id: number) => void = () => undefined;
  show(list: Comment[]) {
    this.list = list;
  }
  onOpen(fn: (id: number) => void) {
    this.open = fn;
  }
  shown = () => this.list.filter((c) => !c.parent_id && c.status === "open");
  pick = (id: number) => this.open(id);
}

export function presenceExtension(awareness: Awareness, board: CommentBoard) {
  return Extension.create({
    name: "officePresence",
    addProseMirrorPlugins() {
      return [
        yCursorPlugin(awareness, {
          cursorBuilder: (user: { name?: string; color?: string }) => {
            const el = document.createElement("span");
            el.className = "office-caret";
            el.style.setProperty("--caret", user.color ?? "#5b6678");
            const label = document.createElement("span");
            label.textContent = user.name ?? "";
            el.append(label);
            return el;
          },
          selectionBuilder: (user: { color?: string }) => ({
            style: `background-color: ${/^#[0-9a-f]{6}$/i.test(user.color ?? "") ? user.color : "#5b6678"}33`,
          }),
        }),
        new Plugin({
          key: commentsKey,
          props: {
            decorations(state) {
              const marks = board.shown().flatMap((c) => {
                const at = placeOf(state, c.anchor, c.quote);
                if (!at) return [];
                return Decoration.inline(at.from, at.to, {
                  class: c.is_suggestion ? "office-suggested" : "office-commented",
                  "data-comment": String(c.id),
                });
              });
              return DecorationSet.create(state.doc, marks);
            },
            handleClick(_view, _pos, event) {
              const el = (event.target as HTMLElement).closest?.("[data-comment]");
              if (el) board.pick(Number(el.getAttribute("data-comment")));
              return false;
            },
          },
        }),
      ];
    },
  });
}
