import type { JSONContent } from "@tiptap/core";

/** Texts of the assistant (Markdown) turned into blocks of the editors. */
type Mark = { type: string; attrs?: Record<string, unknown> };
const INLINE =
  /\*\*(.+?)\*\*|__(.+?)__|(?<![\w*])\*([^*\s][^*]*?)\*(?!\w)|~~(.+?)~~|`([^`]+)`|\[([^\]]+)\]\((https?:\/\/[^)\s]+|mailto:[^)\s]+)\)/g;

function inline(text: string): JSONContent[] {
  const out: JSONContent[] = [];
  const push = (t: string, mark?: Mark) => t && out.push({ type: "text", text: t, ...(mark ? { marks: [mark] } : {}) });
  let last = 0;
  for (const m of text.matchAll(INLINE)) {
    push(text.slice(last, m.index));
    if (m[1] ?? m[2]) push(m[1] ?? m[2], { type: "bold" });
    else if (m[3]) push(m[3], { type: "italic" });
    else if (m[4]) push(m[4], { type: "strike" });
    else if (m[5]) push(m[5], { type: "code" });
    else push(m[6], { type: "link", attrs: { href: m[7] } });
    last = (m.index ?? 0) + m[0].length;
  }
  push(text.slice(last));
  return out;
}

const para = (t: string): JSONContent => (t ? { type: "paragraph", content: inline(t) } : { type: "paragraph" });
const ITEM = /^(\s*)([-*+•]|\d+[.)])\s+(.*)$/;
const TASK = /^\[([ xX])\]\s+(.*)$/;
const SEPARATOR = /^\s*\|?[\s:|-]+\|?\s*$/;

function list(lines: string[], start: number): [JSONContent, number] {
  const width = (s: string) => s.replace(/\t/g, "    ").length;
  const kindOf = (m: RegExpMatchArray) =>
    TASK.test(m[3]) ? "taskList" : /\d/.test(m[2]) ? "orderedList" : "bulletList";
  const first = lines[start].match(ITEM)!;
  const indent = width(first[1]);
  const type = kindOf(first);
  const items: JSONContent[] = [];
  let i = start;
  while (i < lines.length) {
    const m = lines[i].match(ITEM);
    if (!m || width(m[1]) < indent) break;
    if (width(m[1]) > indent && items.length) {
      const [sub, next] = list(lines, i);
      items.at(-1)!.content!.push(sub);
      i = next;
      continue;
    }
    if (kindOf(m) !== type) break;
    const task = m[3].match(TASK);
    items.push(
      task
        ? { type: "taskItem", attrs: { checked: task[1] !== " " }, content: [para(task[2])] }
        : { type: "listItem", content: [para(m[3])] },
    );
    i++;
  }
  return [{ type, content: items }, i];
}

export function blocksOf(markdown: string): JSONContent[] {
  const lines = markdown.replace(/\r\n/g, "\n").split("\n");
  const out: JSONContent[] = [];
  let i = 0;
  while (i < lines.length) {
    const line = lines[i];
    const heading = line.match(/^(#{1,6})\s+(.*)$/);
    if (!line.trim()) i++;
    else if (/^\s*```/.test(line)) {
      let j = i + 1;
      while (j < lines.length && !/^\s*```/.test(lines[j])) j++;
      const code = lines.slice(i + 1, j).join("\n");
      out.push({ type: "codeBlock", ...(code ? { content: [{ type: "text", text: code }] } : {}) });
      i = j + 1;
    } else if (heading) {
      out.push({
        type: "heading",
        attrs: { level: Math.min(heading[1].length, 4) },
        content: inline(heading[2].trim()),
      });
      i++;
    } else if (/^\s*([-*_])(\s*\1){2,}\s*$/.test(line)) {
      out.push({ type: "horizontalRule" });
      i++;
    } else if (line.startsWith(">")) {
      let j = i;
      while (j < lines.length && lines[j].startsWith(">")) j++;
      const inner = blocksOf(
        lines
          .slice(i, j)
          .map((x) => x.replace(/^>\s?/, ""))
          .join("\n"),
      );
      out.push({ type: "blockquote", content: inner.length ? inner : [para("")] });
      i = j;
    } else if (ITEM.test(line)) {
      const [l, next] = list(lines, i);
      out.push(l);
      i = next;
    } else if (line.trim().startsWith("|") && SEPARATOR.test(lines[i + 1] ?? "")) {
      const rows: string[][] = [];
      let j = i;
      while (j < lines.length && lines[j].trim().startsWith("|")) {
        if (j !== i + 1)
          rows.push(
            lines[j]
              .trim()
              .replace(/^\||\|$/g, "")
              .split("|")
              .map((c) => c.trim()),
          );
        j++;
      }
      const cols = Math.max(...rows.map((r) => r.length));
      out.push({
        type: "table",
        content: rows.map((r, k) => ({
          type: "tableRow",
          content: Array.from({ length: cols }, (_, c) => ({
            type: k ? "tableCell" : "tableHeader",
            content: [para(r[c] ?? "")],
          })),
        })),
      });
      i = j;
    } else {
      let j = i + 1;
      while (j < lines.length && lines[j].trim() && !/^(#{1,6}\s|>|```|\s*([-*+]|\d+[.)])\s|\s*\|)/.test(lines[j])) j++;
      out.push(
        para(
          lines
            .slice(i, j)
            .map((x) => x.trim())
            .join(" "),
        ),
      );
      i = j;
    }
  }
  return out;
}

/** One line of text without Markdown signs (cells, titles). */
export const plain = (s: string) =>
  s
    .replace(/^#{1,6}\s+/, "")
    .replace(/\*\*|__|~~|`/g, "")
    .trim();
