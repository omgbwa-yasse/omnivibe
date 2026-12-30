/** Run: npm run test:office */
import assert from "node:assert/strict";
import { test } from "node:test";

import { a1, colIndex, colName, moveFormula, renameInFormula, shiftFormula } from "./address";
import { formatValue, readTyped, toSerial } from "./format";
import { compute, FormulaError, toCanonical, toLocal, type Value } from "./formula";

const DATA: Value[][] = [
  ["Ville", "Ventes", "Mois"],
  ["Douala", 100, 1],
  ["Yaoundé", 50, 1],
  ["Douala", 30, 2],
  [null, "texte", 3],
];
const book = {
  size: (s: string) => (s === "F" ? { rows: 5, cols: 3 } : null),
  value: (_: string, r: number, c: number) => DATA[r]?.[c] ?? null,
};
const run = (f: string) => {
  const v = compute(f, { book, sheet: "F", r: 0, c: 5 });
  return v instanceof FormulaError ? v.code : v;
};

test("operators, priorities, errors", () => {
  assert.equal(run("=1+2*3^2"), 19);
  assert.equal(run("=-2^2"), 4); // as Excel does
  assert.equal(run("=10%*50"), 5);
  assert.equal(run('="a"&1+1'), "a2");
  assert.equal(run("=1/0"), "#DIV/0!");
  assert.equal(run("=B2>=100"), true);
  assert.equal(run("=INCONNU(1)"), "#NAME?");
  assert.equal(run("=Autre!A1"), "#REF!");
  assert.equal(run('="a"*2'), "#VALUE!");
  assert.equal(run("=constructor(1)"), "#NAME?");
});

test("ranges and conditions", () => {
  assert.equal(run("=SUM(B2:B5)"), 180);
  assert.equal(run("=SUM(B:B)"), 180);
  assert.equal(run("=AVERAGE(B2:B4)"), 60);
  assert.equal(run("=COUNTA(A1:A5)"), 4);
  assert.equal(run('=SUMIF(A2:A4,"douala",B2:B4)'), 130);
  assert.equal(run('=SUMIFS(B2:B4,A2:A4,"Dou*",C2:C4,">1")'), 30);
  assert.equal(run('=COUNTIF(B2:B4,">=50")'), 2);
  assert.equal(run('=IF(B2>1000,"oui",IFERROR(1/0,"non"))'), "non");
  assert.equal(run("=IFS(FALSE,1,TRUE,2)"), 2);
  assert.equal(run("=SUMPRODUCT(B2:B4,C2:C4)"), 210);
});

test("lookups", () => {
  assert.equal(run('=VLOOKUP("Yaoundé",A2:C4,2,FALSE)'), 50);
  assert.equal(run('=VLOOKUP("Kribi",A2:C4,2,FALSE)'), "#N/A");
  assert.equal(run('=INDEX(B2:B4,MATCH("Yaoundé",A2:A4,0))'), 50);
  assert.equal(run('=XLOOKUP("Kribi",A2:A4,B2:B4,"rien")'), "rien");
  assert.equal(run("=LARGE(B2:B4,2)"), 50);
});

test("texts, dates, finance", () => {
  assert.equal(run('=PROPER("jean paul")&LEN("abc")'), "Jean Paul3");
  assert.equal(run('=SUBSTITUTE("a-b-c","-","+",2)'), "a-b+c");
  assert.equal(run("=YEAR(DATE(2026,14,1))"), 2027);
  assert.equal(run("=EOMONTH(DATE(2026,1,31),1)"), toSerial(2026, 2, 28));
  assert.equal(run('=DATEDIF(DATE(2024,2,29),DATE(2026,2,28),"Y")'), 1);
  assert.equal(run("=NETWORKDAYS(DATE(2026,12,28),DATE(2027,1,3))"), 5);
  assert.equal(Math.round(run("=PMT(1%,12,-1000000)") as number), 88849);
  assert.equal(Math.round((run("=ROUND(2.345,2)") as number) * 1000), 2350);
});

test("French formulas in, French formulas out", () => {
  const f = toCanonical('=SI(SOMME(b2:b4)>1,5;"a;b";ARRONDI(B2;2))');
  assert.equal(f, '=IF(SUM(B2:B4)>1.5,"a;b",ROUND(B2,2))');
  assert.equal(toLocal(f, "fr"), '=SI(SOMME(B2:B4)>1,5;"a;b";ARRONDI(B2;2))');
  assert.equal(toCanonical("=SUM(A1,B2)"), "=SUM(A1,B2)");
  assert.equal(toCanonical("=équiv(1;A1:A2;0)"), "=MATCH(1,A1:A2,0)");
  assert.equal(toLocal("=TODAY()", "en"), "=TODAY()");
  assert.equal(toCanonical("=AUJOURD'HUI()"), "=TODAY()");
});

test("references follow copies, insertions, deletions, new names", () => {
  assert.equal([a1(0, 0), colName(27), colIndex("AB")].join(), "A1,AB,27");
  assert.equal(shiftFormula("=A1+$A1+A$1+LOG10(B2)", 1, 1), "=B2+$A2+B$1+LOG10(C3)");
  assert.equal(shiftFormula('=A1&"A1"', -1, 0), '=#REF!&"A1"');
  assert.equal(moveFormula("=SUM(A1:A3)+A5", "F", "F", "r", 2, 1), "=SUM(A1:A4)+A6");
  assert.equal(moveFormula("=SUM(A1:A3)+A2", "F", "F", "r", 1, -1), "=SUM(A1:A2)+#REF!");
  assert.equal(moveFormula("=A5+F!A5", "G", "F", "r", 0, 1), "=A5+F!A6");
  assert.equal(
    renameInFormula("=Feuil1!A1+'Feuil1'!B1", "Feuil1", "Ventes 2026"),
    "='Ventes 2026'!A1+'Ventes 2026'!B1",
  );
});

test("typed values and formats", () => {
  assert.deepEqual(readTyped("12,5", "fr"), { v: 12.5 });
  assert.deepEqual(readTyped("1 250 000", "fr"), { v: 1250000 });
  assert.deepEqual(readTyped("0612", "fr"), { v: "0612" });
  assert.deepEqual(readTyped("15 %", "fr"), { v: 0.15, fmt: "0%" });
  assert.deepEqual(readTyped("25/12/2026", "fr"), { v: toSerial(2026, 12, 25), fmt: "dd/mm/yyyy" });
  assert.deepEqual(readTyped("31/02/2026", "fr"), { v: "31/02/2026" });
  const clean = (s: string) => s.replace(/[\u202f\u00a0]/g, " ");
  assert.equal(clean(formatValue(1234567.891, "#,##0.00", "fr")), "1 234 567,89");
  assert.equal(clean(formatValue(1500, '#,##0 "FCFA"', "fr")), "1 500 FCFA");
  assert.equal(formatValue(-0.256, "0.0%", "fr"), "-25,6%");
  assert.equal(formatValue(toSerial(2026, 12, 5), "dd/mm/yyyy", "fr"), "05/12/2026");
  assert.equal(formatValue(toSerial(2026, 12, 5) + 0.5, "d mmmm yyyy hh:mm", "fr"), "5 décembre 2026 12:00");
  assert.equal(formatValue(0.1 + 0.2, undefined, "fr"), "0,3");
});

test("functions added for the everyday spreadsheets", () => {
  const book = { size: () => ({ rows: 3, cols: 1 }), value: (_s: string, r: number) => [1, 2, 4][r] ?? null };
  const run = (f: string) => compute(f, { book, sheet: "S", r: 9, c: 0 });
  assert.equal(run("=SUBTOTAL(9,A1:A3)"), 7);
  assert.equal(run('=MAXIFS(A1:A3,A1:A3,"<4")'), 2);
  assert.equal(run('=IFNA(MATCH(9,A1:A3,0),"rien")'), "rien");
  assert.equal(run("=ROWS(A1:A3)"), 3);
  assert.equal(run('=SWITCH(2,1,"a",2,"b","c")'), "b");
  assert.equal(run("=GCD(12,18)"), 6);
  assert.equal(run("=ISOWEEKNUM(DATE(2027,1,1))"), 53);
  assert.equal(run('=HYPERLINK("https://omni.test","Omni")'), "Omni");
  assert.equal(run("=PERCENTILE(A1:A3,0.5)"), 2);
  assert.equal(String(run("=INCONNU")), "#NAME?");
});
