import type { Editor, JSONContent } from "@tiptap/core";
import type { Node as PmNode } from "@tiptap/pm/model";

import { blocksOf } from "../markdown";

/** Same text, other case; the marks stay. */
export function changeCase(editor: Editor, how: "upper" | "lower" | "capital") {
  const { from, to, empty } = editor.state.selection;
  if (empty) return;
  const parts: { from: number; to: number; node: PmNode }[] = [];
  editor.state.doc.nodesBetween(from, to, (n, pos) => {
    if (n.isText) parts.push({ from: Math.max(from, pos), to: Math.min(to, pos + n.nodeSize), node: n });
  });
  const tr = editor.state.tr;
  for (const p of parts.reverse()) {
    const t = editor.state.doc.textBetween(p.from, p.to);
    const next =
      how === "upper"
        ? t.toLocaleUpperCase()
        : how === "lower"
          ? t.toLocaleLowerCase()
          : t
              .toLocaleLowerCase()
              .replace(/(^|[^\p{L}\p{M}'’])(\p{L})/gu, (_, a: string, b: string) => a + b.toLocaleUpperCase());
    if (next !== t) tr.replaceWith(p.from, p.to, editor.schema.text(next, p.node.marks));
  }
  if (tr.docChanged) editor.view.dispatch(tr);
  editor.view.focus();
}

/** Font size of the selection, one step up or down. */
export const STEPS = [8, 9, 10, 11, 12, 14, 16, 18, 20, 24, 28, 32, 36, 48, 72];
export function stepSize(editor: Editor, by: 1 | -1, base: number) {
  const now = parseFloat(String(editor.getAttributes("textStyle").fontSize ?? "")) || base;
  const next = by > 0 ? STEPS.find((s) => s > now) : [...STEPS].reverse().find((s) => s < now);
  if (next) editor.chain().focus().setFontSize(`${next}pt`).run();
}

export function setChecks(editor: Editor, what: "check" | "uncheck" | "drop") {
  const tr = editor.state.tr;
  const gone: [number, number][] = [];
  editor.state.doc.descendants((n, pos) => {
    if (n.type.name === "taskItem" && what !== "drop" && n.attrs.checked !== (what === "check"))
      tr.setNodeMarkup(pos, undefined, { ...n.attrs, checked: what === "check" });
    if (n.type.name === "taskList" && what === "drop") {
      let all = true;
      n.forEach((c) => (all &&= !!c.attrs.checked));
      if (all) {
        gone.push([pos, pos + n.nodeSize]);
        return false;
      }
      n.forEach((c, off) => {
        if (c.attrs.checked) gone.push([pos + 1 + off, pos + 1 + off + c.nodeSize]);
      });
    }
    return true;
  });
  const outer = gone.filter(([a, b]) => !gone.some(([c, d]) => c <= a && d >= b && (c < a || d > b)));
  for (const [a, b] of outer.sort((x, y) => y[0] - x[0])) tr.delete(a, b);
  if (tr.docChanged) editor.view.dispatch(tr);
}

function tableAt(editor: Editor) {
  const { $from } = editor.state.selection;
  for (let d = $from.depth; d > 0; d--)
    if ($from.node(d).type.name === "table")
      return { node: $from.node(d), pos: $from.before(d), row: $from.index(d), col: $from.index(d + 1) };
  return null;
}
/** Rows of a table in the order of the current column; header rows stay first. False with merged cells. */
export function sortTable(editor: Editor, down: boolean): boolean {
  const t = tableAt(editor);
  if (!t) return false;
  const rows: PmNode[] = [];
  let merged = false;
  t.node.forEach((r) => {
    rows.push(r);
    r.forEach((c) => (merged ||= c.attrs.colspan > 1 || c.attrs.rowspan > 1));
  });
  if (merged) return false;
  const head = rows.filter(
    (r) => r.firstChild?.type.name === "tableHeader" && r.lastChild?.type.name === "tableHeader",
  );
  const text = (r: PmNode) => (t.col < r.childCount ? r.child(t.col).textContent.trim() : "");
  const num = (s: string) => {
    const x = s.replace(/[\s\u00a0\u202f]/g, "").replace(",", ".");
    return /^[-+]?\d+(\.\d+)?%?$/.test(x) ? parseFloat(x) : null;
  };
  const body = rows
    .filter((r) => !head.includes(r))
    .sort((a, b) => {
      const [x, y] = [text(a), text(b)];
      if (!x || !y) return Number(!x) - Number(!y);
      const [p, q] = [num(x), num(y)];
      const d =
        p !== null && q !== null ? p - q : x.localeCompare(y, undefined, { sensitivity: "base", numeric: true });
      return down ? -d : d;
    });
  editor.view.dispatch(
    editor.state.tr.replaceWith(t.pos, t.pos + t.node.nodeSize, t.node.type.create(t.node.attrs, [...head, ...body])),
  );
  return true;
}
export function equalColumns(editor: Editor) {
  const t = tableAt(editor);
  if (!t) return;
  const tr = editor.state.tr;
  t.node.descendants((n, pos) => {
    if (n.type.name === "tableCell" || n.type.name === "tableHeader") {
      if (n.attrs.colwidth) tr.setNodeMarkup(t.pos + 1 + pos, undefined, { ...n.attrs, colwidth: null });
      return false;
    }
    return true;
  });
  if (tr.docChanged) editor.view.dispatch(tr);
}

export function longDate(iso: string, locale: string): string {
  const d = new Date(`${iso}T12:00:00`);
  return Number.isNaN(d.getTime())
    ? iso
    : d.toLocaleDateString(locale === "en" ? "en-GB" : "fr-FR", { day: "numeric", month: "long", year: "numeric" });
}
export const isoDay = (plus = 0) => {
  const d = new Date();
  d.setDate(d.getDate() + plus);
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
};
export const dateChip = (iso: string, locale: string): JSONContent => ({
  type: "chip",
  attrs: { kind: "date", label: longDate(iso, locale), value: iso, options: "" },
});
export const choiceChip = (options: string): JSONContent => {
  const list = options
    .split(",")
    .map((x) => x.trim())
    .filter(Boolean);
  return { type: "chip", attrs: { kind: "choice", label: list[0] ?? "…", value: "", options: list.join("|") } };
};

export type BlockName = "meeting" | "email" | "tracker" | "decisions";
/** Ready-made parts of a document, with live dates and dropdowns. */
export function building(name: BlockName, locale: string): JSONContent[] {
  const fr = locale !== "en";
  const day = dateChip(isoDay(), locale);
  const status = choiceChip(fr ? "À faire, En cours, Terminé" : "To do, In progress, Done");
  const p = (...content: JSONContent[]): JSONContent => ({ type: "paragraph", content });
  const t = (text: string, bold = false): JSONContent => ({
    type: "text",
    text,
    ...(bold ? { marks: [{ type: "bold" }] } : {}),
  });
  const grid = (head: string[], row: () => JSONContent[]): JSONContent => ({
    type: "table",
    content: [
      { type: "tableRow", content: head.map((h) => ({ type: "tableHeader", content: [p(t(h))] })) },
      ...[0, 1, 2].map(() => ({
        type: "tableRow",
        content: row().map((c) => ({ type: "tableCell", content: [c] })),
      })),
    ],
  });
  const empty = (): JSONContent => ({ type: "paragraph" });
  switch (name) {
    case "meeting":
      return [
        { type: "heading", attrs: { level: 2 }, content: [t(fr ? "Compte rendu du " : "Minutes of "), day] },
        p(t(fr ? "Présents : " : "Attendees: ", true)),
        p(t(fr ? "Excusés : " : "Apologies: ", true)),
        ...blocksOf(
          fr
            ? "### Ordre du jour\n\n1. Premier point\n\n### Échanges\n\n- \u2026\n\n### Actions\n\n- [ ] Action, responsable, échéance"
            : "### Agenda\n\n1. First item\n\n### Discussion\n\n- \u2026\n\n### Actions\n\n- [ ] Action, owner, due date",
        ),
      ];
    case "email":
      return [
        grid(fr ? ["Champ", "Contenu"] : ["Field", "Content"], () => [empty(), empty()]),
        p(t(fr ? "Bonjour," : "Hello,")),
        empty(),
        p(t(fr ? "Cordialement," : "Kind regards,")),
      ].map((b, i) =>
        i
          ? b
          : {
              ...b,
              content: (fr ? ["À", "Copie", "Objet"] : ["To", "Cc", "Subject"]).map((x) => ({
                type: "tableRow",
                content: [
                  { type: "tableHeader", attrs: { colwidth: [90] }, content: [p(t(x))] },
                  { type: "tableCell", content: [empty()] },
                ],
              })),
            },
      );
    case "tracker":
      return [
        grid(fr ? ["Tâche", "Responsable", "Échéance", "État"] : ["Task", "Owner", "Due date", "Status"], () => [
          empty(),
          empty(),
          p(day),
          p(status),
        ]),
      ];
    case "decisions":
      return [
        grid(fr ? ["Décision", "Prise par", "Date"] : ["Decision", "Taken by", "Date"], () => [
          empty(),
          empty(),
          p(day),
        ]),
      ];
  }
}

export function stats(editor: Editor, selection: boolean) {
  const { from, to } = editor.state.selection;
  const text = selection ? editor.state.doc.textBetween(from, to, "\n", " ") : editor.getText({ blockSeparator: "\n" });
  const words = text.split(/\s+/).filter((x) => /[\p{L}\p{N}]/u.test(x)).length;
  return {
    words,
    chars: [...text.replace(/\n/g, "")].length,
    charsBare: [...text.replace(/\s/g, "")].length,
    paragraphs: text.split(/\n+/).filter((x) => x.trim()).length,
    reading: Math.ceil(words / 220),
  };
}
