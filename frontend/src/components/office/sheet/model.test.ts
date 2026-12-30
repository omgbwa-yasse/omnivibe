/** Run: npm run test:office */
import assert from "node:assert/strict";
import { test } from "node:test";

import * as Y from "yjs";

import { editText } from "./edit-text";
import { sheetCodec, Workbook, type BookJson } from "./model";
import { decimals, hasHeader, parseTable, parseTsv, tableAround, visibleRows } from "./view";

function open(cells: Record<string, { v?: string | number; f?: string }>) {
  const doc = new Y.Doc();
  sheetCodec.build(doc, {
    sheets: [
      { name: "F", rows: 10, cols: 5, cells },
      { name: "G", rows: 5, cols: 3, cells: { A1: { f: "=F!A3" } } },
    ],
  });
  const book = new Workbook(doc);
  book.attach();
  return { doc, book, s: book.all()[0], json: () => (sheetCodec.read(doc) as BookJson).sheets };
}

test("typing, computing, reading back", () => {
  const { book, s, json } = open({ A1: { v: 2 }, A2: { v: 3 } });
  book.type(s, 2, 0, "=somme(A1:A2)*1,5", "fr"); // no « ; »: 1,5 cannot be told from two arguments
  book.type(s, 2, 1, "=SI(A1>1;A2*1,5;0)", "fr");
  assert.equal(json()[0].cells.B3.v, 4.5);
  book.type(s, 2, 0, "=SOMME(A1:A2)", "fr");
  assert.deepEqual(json()[0].cells.A3, { f: "=SUM(A1:A2)", v: 5 });
  assert.equal(json()[1].cells.A1.v, 5);
  book.type(s, 0, 0, "=A3", "fr");
  assert.equal(json()[0].cells.A1.v, "#CIRC!");
});

test("rows inserted and deleted move values, formulas and merges", () => {
  const { book, s, json } = open({ A1: { v: 1 }, A2: { v: 2 }, A3: { f: "=SUM(A1:A2)" } });
  book.toggleMerge(s, { r1: 4, c1: 0, r2: 6, c2: 1 });
  book.move(s, "r", 1, 2);
  let [f] = json();
  const g = json()[1];
  assert.equal(f.cells.A5.f, "=SUM(A1:A4)");
  assert.equal(g.cells.A1.f, "=F!A5");
  assert.deepEqual(f.merges, ["A7:B9"]);
  book.move(s, "r", 6, -1);
  [f] = json();
  assert.deepEqual(f.merges, ["A7:B8"]);
  book.undo!.undo();
  assert.ok(json()[0]);
});

test("two people at once: a row inserted above does not move what the other types", () => {
  const a = open({ A5: { v: "x" } });
  const b = new Y.Doc();
  Y.applyUpdate(b, Y.encodeStateAsUpdate(a.doc));
  const other = new Workbook(b);
  other.attach();
  a.book.move(a.s, "r", 0, 1);
  other.type(other.all()[0], 4, 1, "écrit", "fr");
  Y.applyUpdate(b, Y.encodeStateAsUpdate(a.doc));
  Y.applyUpdate(a.doc, Y.encodeStateAsUpdate(b));
  assert.equal(a.json()[0].cells.B6.v, "écrit");
  assert.deepEqual(a.json(), (sheetCodec.read(b) as BookJson).sheets);
});

test("sort, fill, paste, rename, duplicate", () => {
  const { book, s, json } = open({
    A1: { v: 3 },
    A2: { v: 1 },
    A3: { v: 2 },
    B1: { f: "=A1*2" },
    B2: { f: "=A2*2" },
    B3: { f: "=A3*2" },
  });
  book.sort(s, { r1: 0, c1: 0, r2: 3, c2: 1 }, [{ c: 0, down: false }]);
  let f = json()[0];
  assert.deepEqual([f.cells.A1.v, f.cells.A2.v, f.cells.A3.v, f.cells.B3.v], [1, 2, 3, 6]);
  book.fill(s, { r1: 0, c1: 0, r2: 1, c2: 0 }, { r1: 0, c1: 0, r2: 5, c2: 0 });
  book.fill(s, { r1: 0, c1: 1, r2: 0, c2: 1 }, { r1: 0, c1: 1, r2: 5, c2: 1 });
  f = json()[0];
  assert.deepEqual([f.cells.A6.v, f.cells.B6.f, f.cells.B6.v], [6, "=A6*2", 12]);
  book.pasteCells(s, 0, 2, { r: 0, c: 1, cells: book.copyCells(s, { r1: 0, c1: 1, r2: 0, c2: 1 }) });
  assert.equal(json()[0].cells.C1.f, "=B1*2");
  book.rename(s, "Mes ventes");
  assert.equal(json()[1].cells.A1.f, "='Mes ventes'!A3");
  book.duplicate(s);
  assert.equal(json()[2].name, "Mes ventes 2");
});

test("a chain of 5000 formulas is computed, a function unknown here keeps its saved value", () => {
  const doc = new Y.Doc();
  const cells: Record<string, { v?: number; f?: string }> = { A1: { v: 1 }, C1: { f: "=ZZZ(1)", v: 42 } };
  for (let i = 2; i <= 5000; i++) cells[`A${i}`] = { f: `=A${i - 1}+1` };
  sheetCodec.build(doc, { sheets: [{ name: "F", rows: 5000, cols: 3, cells }] });
  const out = (sheetCodec.read(doc) as BookJson).sheets[0].cells;
  assert.equal(out.A5000.v, 5000);
  assert.equal(out.C1.v, 42);
});

test("texts pasted, tables read, cells reopened as they were typed", () => {
  assert.deepEqual(parseTsv('a\t"b\n""c"""\t\nd\t\n'), [
    ["a", 'b\n"c"', ""],
    ["d", ""],
  ]);
  assert.deepEqual(parseTable("Voici\n| A | **B** |\n|---|:-:|\n| 1 | =A2*2 |"), [
    ["A", "B"],
    ["1", "=A2*2"],
  ]);
  assert.deepEqual(parseTable("`=SOMME(A1:A2)`"), [["=SOMME(A1:A2)"]]);
  for (const typed of ["12,5", "15%", "25/12/2026", "25/12/2026 14:30", "08:15", "'0012", "'=non", "VRAI", "texte"]) {
    const { book, s } = open({});
    book.type(s, 0, 0, typed, "fr");
    assert.equal(editText(s.cell(0, 0), "fr").replace("'0012", "0012"), typed.replace("'0012", "0012"));
  }
  assert.equal(decimals("#,##0", 1), "#,##0.0");
  assert.equal(decimals('#,##0.00 "FCFA"', -1), '#,##0.0 "FCFA"');
  assert.equal(decimals(undefined, 1), "0.0");
});

test("table around a cell, header, filter", () => {
  const { book, s } = open({
    B2: { v: "Ville" },
    C2: { v: "Ventes" },
    B3: { v: "Douala" },
    C3: { v: 5 },
    B4: { v: "Kribi" },
    C4: { v: 9 },
    E9: { v: 1 },
  });
  const t = tableAround(book, s, 2, 1);
  assert.deepEqual(t, { r1: 1, r2: 3, c1: 1, c2: 2 });
  assert.equal(hasHeader(book, s, t), true);
  book.set(s, "filter", { row: s.rows[1], hidden: { [s.cols[1]]: ["Douala"] } });
  assert.equal(visibleRows(book, s, "fr").includes(2), false);
  assert.equal(visibleRows(book, s, "fr").length, 9);
});
