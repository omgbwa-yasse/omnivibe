/** Run: npm run test:office */
import assert from "node:assert/strict";
import { test } from "node:test";

import * as Y from "yjs";

import { bodyOf, Deck, newSlide, slidesCodec, slidesOf, slideText, titleOf, type DeckJson } from "./model";

const para = (text: string) => ({ type: "paragraph", content: [{ type: "text", text }] });
function open() {
  const doc = new Y.Doc();
  const slides = [newSlide("title"), newSlide("content"), newSlide("blank")];
  slidesCodec.build(doc, { theme: "night", slides });
  const deck = new Deck(doc);
  deck.attach();
  return { doc, deck, json: () => slidesCodec.read(doc) as DeckJson, ids: slides.map((s) => s.id) };
}

test("a saved presentation is read back identical", () => {
  const { json } = open();
  const a = json();
  const doc = new Y.Doc();
  slidesCodec.build(doc, a);
  assert.deepEqual(slidesCodec.read(doc), a);
});

test("order, copies, deletion, theme, undo", () => {
  const { deck, json, ids } = open();
  deck.move(ids[2], 0);
  assert.deepEqual(
    json().slides.map((s) => s.id),
    [ids[2], ids[0], ids[1]],
  );
  deck.move(ids[2], 2);
  assert.deepEqual(
    json().slides.map((s) => s.id),
    ids,
  );
  const copy = deck.add([json().slides[0]], ids[0]);
  assert.equal(json().slides[1].id, copy);
  assert.notEqual(json().slides[1].elements[0].id, json().slides[0].elements[0].id);
  deck.add([newSlide("blank"), newSlide("blank")]);
  assert.equal(json().slides.length, 6);
  deck.remove(json().slides.map((s) => s.id));
  assert.equal(json().slides.length, 1); // never empty
  deck.setTheme("earth");
  deck.undo!.undo();
  assert.equal(json().slides.length >= 1, true);
});

test("a slide moved by one person keeps what another one writes in it", () => {
  const a = open();
  const b = new Y.Doc();
  Y.applyUpdate(b, Y.encodeStateAsUpdate(a.doc));
  const other = new Deck(b);
  other.attach();
  a.deck.move(a.ids[1], 0);
  const el = other.state.slides[1].elements.find((e) => e.role === "title")!;
  other.setText(a.ids[1], el.id, { type: "doc", content: [para("Écrit par l'autre")] });
  Y.applyUpdate(a.doc, Y.encodeStateAsUpdate(b));
  assert.equal(titleOf(a.json().slides[0]), "Écrit par l'autre");
  assert.ok(bodyOf(a.deck.element(a.ids[1], el.id)!));
});

test("elements: add, change, order", () => {
  const { deck, json, ids } = open();
  const [x, y] = deck.put(ids[2], [
    { type: "shape", shape: "rect", x: 0, y: 0, w: 10, h: 10, fill: "accent" },
    { type: "text", x: 5, y: 5, w: 10, h: 10 },
  ]);
  deck.set(ids[2], [x], (e) => ({ x: e.x + 8, fill: undefined }));
  deck.order(ids[2], [x], 1);
  const els = json().slides[2].elements;
  assert.deepEqual(
    els.map((e) => e.id),
    [y, x],
  );
  assert.equal(els[1].x, 8);
  assert.equal("fill" in els[1], false);
  deck.drop(ids[2], [x, y]);
  assert.equal(json().slides[2].elements.length, 0);
});

test("outline of the assistant", () => {
  const slides = slidesOf([
    { type: "heading", attrs: { level: 1 }, content: [{ type: "text", text: "Projet" }] },
    { type: "heading", attrs: { level: 2 }, content: [{ type: "text", text: "Plan" }] },
    { type: "bulletList", content: [{ type: "listItem", content: [para("Un")] }] },
  ]);
  assert.deepEqual(slides.map(titleOf), ["Projet", "Plan"]);
  assert.match(slideText(slides[1]), /Plan\nUn/);
});
