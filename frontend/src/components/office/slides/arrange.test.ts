/** Run: npm run test:office */
import assert from "node:assert/strict";
import { test } from "node:test";

import * as Y from "yjs";

import { aligned, relaid, replaced, spread, steps } from "./arrange";
import { Deck, docText, newSlide, slidesCodec, type DeckJson, type ElJson } from "./model";
import { SHAPES, shapePath, type ShapeKind } from "./shapes";

const el = (id: string, x: number, w: number, more: Partial<ElJson> = {}): ElJson => ({
  id,
  type: "shape",
  z: 0,
  x,
  y: x,
  w,
  h: w,
  ...more,
});
const doc = (text: string) => ({ type: "doc", content: [{ type: "paragraph", content: [{ type: "text", text }] }] });

test("alignment: one element on the slide, several between them, groups as one block", () => {
  const slide = { x: 0, y: 0, w: 1280, h: 720 };
  assert.deepEqual(aligned([el("a", 10, 100)], "center", slide), { a: { x: 590, y: 10 } });
  const three = [el("a", 0, 100), el("b", 150, 50, { grp: "g" }), el("c", 250, 50, { grp: "g" })];
  const right = aligned(three, "right", slide);
  assert.deepEqual([right.a.x, right.b.x, right.c.x], [200, 150, 250]);
});

test("the same gap between the elements", () => {
  const to = spread([el("a", 0, 100), el("b", 120, 100), el("c", 400, 100)], "x");
  assert.deepEqual([to.a.x, to.b.x, to.c.x], [0, 200, 400]);
  assert.deepEqual(spread([el("a", 0, 10), el("b", 50, 10)], "x"), {});
});

test("a new layout keeps the texts and what was added by hand", () => {
  const s = newSlide("two");
  s.elements.find((e) => e.role === "title")!.doc = doc("Plan");
  const bodies = s.elements.filter((e) => e.role === "body");
  bodies[0].doc = doc("Un");
  bodies[1].doc = doc("Deux");
  s.elements.push(el("mine", 5, 50));
  const to = relaid(s, "content");
  assert.deepEqual(
    to.filter((e) => e.role).map((e) => docText(e.doc).trim()),
    ["Plan", "Un", "Deux"],
  );
  assert.ok(to.some((e) => e.id === "mine"));
  assert.equal(to.find((e) => e.id === bodies[0].id)!.w, 1120);
  bodies[1].doc = doc("");
  const title = relaid({ ...s, elements: s.elements }, "title");
  assert.equal(title.filter((e) => e.role).length, 2);
  assert.equal(title.filter((e) => e.fill === "accent").length, 1);
});

test("order of the animations", () => {
  const s = {
    id: "s",
    elements: [
      el("a", 0, 1, { anim: "fade", animAt: 1 }),
      el("b", 0, 1, { anim: "fly", animAt: 0, animOn: "with" }),
      el("c", 0, 1, { anim: "zoom", animAt: 2, animOn: "after" }),
      el("d", 0, 1),
    ],
  };
  const plan = steps(s);
  assert.equal(plan.last, 1);
  assert.deepEqual(plan.of, { b: { step: 0, delay: 0 }, a: { step: 1, delay: 0 }, c: { step: 1, delay: 0.5 } });
});

test("find and replace ignores accents and capitals", () => {
  const r = replaced(doc("Élève, eleve et Élèves"), "élève", "agent");
  assert.equal(r.count, 3);
  assert.equal(docText(r.doc).trim(), "agent, agent et agents");
  assert.equal(replaced(doc("abc"), "", "x").count, 0);
});

test("groups, order, layout and options in the shared form", () => {
  const y = new Y.Doc();
  slidesCodec.build(y, {
    theme: "clear",
    numbers: true,
    slides: [{ ...newSlide("blank"), trans: "push", skip: true }],
  } satisfies DeckJson);
  const deck = new Deck(y);
  deck.attach();
  const read = () => (slidesCodec.read(y) as DeckJson).slides[0];
  assert.deepEqual([read().trans, read().skip, deck.state.numbers], ["push", true, true]);
  const ids = deck.put(read().id, [el("", 0, 10), el("", 20, 10), el("", 40, 10)]);
  deck.group(read().id, ids.slice(0, 2));
  const [a, b, c] = read().elements;
  assert.ok(a.grp && a.grp === b.grp && !c.grp);
  const copy = deck.put(read().id, [a, b]);
  const copied = read().elements.filter((e) => copy.includes(e.id));
  assert.ok(copied[0].grp === copied[1].grp && copied[0].grp !== a.grp);
  deck.nudge(read().id, [a.id], 1);
  assert.deepEqual(
    read()
      .elements.slice(0, 2)
      .map((e) => e.id),
    [b.id, a.id],
  );
  deck.relay(read().id, relaid(read(), "content"));
  assert.equal(read().elements.filter((e) => e.role).length, 2);
  assert.ok(read().elements.some((e) => e.id === c.id));
});

test("every shape has an outline inside its box", () => {
  for (const kind of Object.keys(SHAPES) as ShapeKind[])
    for (const [w, h] of [
      [300, 200],
      [40, 400],
      [400, 30],
    ]) {
      const d = shapePath(kind, w, h);
      assert.ok(!/NaN|undefined/.test(d), `${kind} ${d}`);
      if (/[aAHVQC]/.test(d)) continue;
      for (const p of d.match(/-?[\d.]+,-?[\d.]+/g)!) {
        const [x, y] = p.split(",").map(Number);
        assert.ok(x >= -0.1 && x <= w + 0.1 && y >= -0.1 && y <= h + 0.1, `${kind} ${p}`);
      }
    }
});
