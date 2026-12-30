import assert from "node:assert/strict";
import test from "node:test";
import * as Y from "yjs";

import { Workbook, sheetCodec, type BookJson, type SheetJson } from "./model";
import { look, valid } from "./rules";
import { columnStats, pivotTable, removeDuplicates, splitColumn, trimSpaces } from "./tools";
import { visibleRows } from "./view";

function open(sheet: Partial<SheetJson>, names?: Record<string, string>) {
  const doc = new Y.Doc();
  const json = { name: "Ventes", rows: 20, cols: 8, cells: {}, ...sheet };
  sheetCodec.build(doc, { sheets: [json], ...(names ? { names } : {}) });
  const book = new Workbook(doc);
  book.attach();
  return { book, s: book.all()[0], read: () => sheetCodec.read(doc) as BookJson };
}
const SALES = {
  A1: { v: "Ville" }, B1: { v: "Mois" }, C1: { v: "Total" },
  A2: { v: "Douala" }, B2: { v: "Mai" }, C2: { v: 10 },
  A3: { v: "Yaoundé" }, B3: { v: "Mai" }, C3: { v: 5 },
  A4: { v: "Douala" }, B4: { v: "Juin" }, C4: { v: 20 },
  A5: { v: "Douala" }, B5: { v: "Mai" }, C5: { v: 10 },
}; // prettier-ignore

test("conditional formats, scales, stripes and validation", () => {
  const { book, s } = open({
    cells: SALES,
    cf: [
      { id: "a", range: "C2:C5", kind: "gt", a: "15", bg: "#ff0000" },
      { id: "b", range: "A2:A5", kind: "formula", a: "=$C2=5", bold: true },
      { id: "c", range: "B2:B5", kind: "unique", color: "#00ff00" },
    ],
    bands: [{ id: "d", range: "A1:C5", color: "#1d4ed8" }],
    dv: [{ id: "e", range: "B2:B9", kind: "list", list: ["Mai", "Juin"], strict: true }],
  });
  assert.equal(look(book, s, 3, 2)?.bg, "#ff0000");
  assert.notEqual(look(book, s, 1, 2)?.bg, "#ff0000");
  assert.equal(look(book, s, 2, 0)?.b, true);
  assert.equal(look(book, s, 1, 0)?.b, undefined);
  assert.equal(look(book, s, 3, 1)?.color, "#00ff00");
  assert.equal(look(book, s, 0, 0)?.bg, "#1d4ed8");
  assert.equal(valid(book, s, s.rules.dv[0], "Juin"), true);
  assert.equal(valid(book, s, s.rules.dv[0], "Juillet"), false);
});

test("rules, groups and hidden rows follow the rows and are saved", () => {
  const { book, s, read } = open({
    cells: SALES,
    cf: [{ id: "a", range: "C2:C5", kind: "gt", a: "15", bg: "#ff0000" }],
    groups: [{ id: "g", axis: "r", range: "A3:A4", closed: true }],
    hide: { rows: [5], cols: ["D"] },
    color: "#1d4ed8",
  });
  assert.deepEqual(visibleRows(book, s, "fr").slice(0, 3), [0, 1, 5]);
  assert.equal(s.width(3), 0);
  book.move(s, "r", 1, 2);
  let json = read().sheets[0];
  assert.equal(json.cf![0].range, "C4:C7");
  assert.equal(json.groups![0].range, "A5:A6");
  assert.deepEqual(json.hide, { rows: [7], cols: ["D"] });
  book.undo!.undo();
  json = read().sheets[0];
  assert.equal(json.cf![0].range, "C2:C5");
  book.setHidden(s, "r", 3, 5, false);
  assert.deepEqual(read().sheets[0].hide, { rows: [], cols: ["D"] });
});

test("named ranges follow the cells", () => {
  const { book, s, read } = open(
    { cells: { ...SALES, E1: { f: "=SUM(Ventes_mai)" } } },
    { Ventes_mai: "Ventes!C2:C3" },
  );
  assert.equal(book.value(s, 0, 4), 15);
  book.move(s, "r", 0, 1);
  assert.equal(read().names!.Ventes_mai, "Ventes!C3:C4");
  assert.equal(book.value(s, 1, 4), 15);
});

test("protected cells only change for their author", () => {
  const { book, s } = open({ cells: SALES, protect: [{ id: "p", range: "C1:C9", by: "Awa" }] });
  let refused = 0;
  book.onRefused = () => refused++;
  book.type(s, 1, 2, "99", "fr");
  assert.equal(book.value(s, 1, 2), 10);
  assert.equal(refused, 1);
  book.me = "Awa";
  book.type(s, 1, 2, "99", "fr");
  assert.equal(book.value(s, 1, 2), 99);
});

test("notes stay with the cell and move with a sort", () => {
  const { book, s, read } = open({ cells: { A1: { v: 3, n: "trois" }, A2: { v: 1 } } });
  book.type(s, 0, 0, "4", "fr");
  assert.equal(read().sheets[0].cells.A1.n, "trois");
  book.sort(s, { r1: 0, c1: 0, r2: 1, c2: 0 }, [{ c: 0, down: false }]);
  const { cells } = read().sheets[0];
  assert.equal(cells.A2.n, "trois");
  assert.equal(cells.A1.n, undefined);
});

test("duplicates, spaces, split, statistics, borders", () => {
  const { book, s, read } = open({ cells: { ...SALES, E1: { v: "  a   b " }, F1: { v: "x;y;z" } } });
  assert.equal(removeDuplicates(book, s, { r1: 0, c1: 0, r2: 4, c2: 2 }, [0, 1, 2], true), 1);
  assert.equal(book.value(s, 4, 0), null);
  assert.equal(trimSpaces(book, s, { r1: 0, c1: 4, r2: 0, c2: 4 }), 1);
  assert.equal(book.value(s, 0, 4), "a b");
  assert.equal(splitColumn(book, s, { r1: 0, c1: 5, r2: 0, c2: 5 }, "", "fr"), 3);
  assert.equal(book.value(s, 0, 7), "z");
  const st = columnStats(book, s, 2, 1, 3, "fr");
  assert.deepEqual([st.sum, st.median, st.unique], [35, 10, 3]);
  book.border(s, { r1: 0, c1: 0, r2: 1, c2: 1 }, "outer", {});
  assert.equal(read().sheets[0].cells.A1.s!.border, "tl");
});

test("pivot table", () => {
  const { book } = open({ cells: SALES });
  const spec = { sheet: "Ventes", range: "A1:C5", rows: [0], cols: 1, value: 2, fn: "sum" as const };
  assert.deepEqual(pivotTable(book, spec, "fr", "Total"), [
    ["Ville", "Juin", "Mai", "Total"],
    ["Douala", 20, 20, 40],
    ["Yaoundé", "", 5, 5],
    ["Total", 20, 25, 45],
  ]);
});

test("a filter of one person does not change the shared one", () => {
  const { book, s, read } = open({ cells: SALES });
  book.setLocal(s, { row: s.rows[0], hidden: { [s.cols[0]]: ["Douala"] } });
  assert.deepEqual(visibleRows(book, s, "fr").slice(0, 3), [0, 2, 5]);
  assert.equal(read().sheets[0].filter, null);
});
