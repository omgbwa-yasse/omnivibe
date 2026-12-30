/** Shapes of the presentations. Python knows the same names (addons/office_slides/deck.py), checked by a test. */
export const SHAPES = {
  rect: ["Rectangle", "Rectangle"],
  round: ["Rectangle arrondi", "Rounded rectangle"],
  ellipse: ["Ellipse", "Ellipse"],
  triangle: ["Triangle", "Triangle"],
  rtriangle: ["Triangle rectangle", "Right triangle"],
  diamond: ["Losange", "Diamond"],
  parallelogram: ["Parallélogramme", "Parallelogram"],
  trapezoid: ["Trapèze", "Trapezoid"],
  pentagon: ["Pentagone", "Pentagon"],
  hexagon: ["Hexagone", "Hexagon"],
  octagon: ["Octogone", "Octagon"],
  ring: ["Anneau", "Ring"],
  can: ["Cylindre", "Cylinder"],
  star: ["Étoile", "Star"],
  heart: ["Cœur", "Heart"],
  cross: ["Croix", "Cross"],
  bolt: ["Éclair", "Lightning"],
  arrow: ["Flèche à droite", "Right arrow"],
  arrowleft: ["Flèche à gauche", "Left arrow"],
  arrowup: ["Flèche en haut", "Up arrow"],
  arrowdown: ["Flèche en bas", "Down arrow"],
  arrowboth: ["Double flèche", "Double arrow"],
  chevron: ["Chevron", "Chevron"],
  tag: ["Étape", "Step"],
  bubble: ["Bulle", "Speech bubble"],
  line: ["Trait", "Line"],
} as const;
export type ShapeKind = keyof typeof SHAPES;

type P = [number, number];
const poly = (points: P[], w: number, h: number) =>
  `M${points.map(([x, y]) => `${+(x * w).toFixed(2)},${+(y * h).toFixed(2)}`).join("L")}Z`;
const regular = (n: number, turn = -90): P[] =>
  Array.from({ length: n }, (_, i) => {
    const a = ((turn + (i * 360) / n) * Math.PI) / 180;
    return [Math.cos(a), Math.sin(a)];
  });
/** Points stretched to fill the whole box, as PowerPoint does. */
function filled(points: P[]): P[] {
  const xs = points.map((p) => p[0]);
  const ys = points.map((p) => p[1]);
  const [x1, x2, y1, y2] = [Math.min(...xs), Math.max(...xs), Math.min(...ys), Math.max(...ys)];
  return points.map(([x, y]) => [(x - x1) / (x2 - x1), (y - y1) / (y2 - y1)]);
}
const flip = (d: P[]): P[] => d.map(([x, y]) => [1 - x, y]);
const turned = (d: P[]): P[] => d.map(([x, y]) => [y, x]);

/** Outline of a shape in a box of w × h. */
export function shapePath(kind: ShapeKind, w: number, h: number): string {
  const s = Math.min(w, h);
  const head = (long: number): P[] => {
    const k = 1 - Math.min(0.5, s / 2 / long);
    return [
      [0, 0.25],
      [k, 0.25],
      [k, 0],
      [1, 0.5],
      [k, 1],
      [k, 0.75],
      [0, 0.75],
    ];
  };
  const oval = (x: number, y: number, a: number, b: number) =>
    `M${x},${y + b}a${a},${b} 0 1,0 ${2 * a},0a${a},${b} 0 1,0 ${-2 * a},0Z`;
  const rounded = (hh: number, r: number) => `M${r},0H${w - r}Q${w},0 ${w},${r}V${hh - r}Q${w},${hh} ${w - r},${hh}`;
  switch (kind) {
    case "round": {
      const r = s * 0.16;
      return `${rounded(h, r)}H${r}Q0,${h} 0,${h - r}V${r}Q0,0 ${r},0Z`;
    }
    case "ellipse":
      return oval(0, 0, w / 2, h / 2);
    case "ring":
      return oval(0, 0, w / 2, h / 2) + oval(s / 4, s / 4, w / 2 - s / 4, h / 2 - s / 4);
    case "triangle":
      return poly(
        [
          [0.5, 0],
          [1, 1],
          [0, 1],
        ],
        w,
        h,
      );
    case "rtriangle":
      return poly(
        [
          [0, 0],
          [1, 1],
          [0, 1],
        ],
        w,
        h,
      );
    case "diamond":
      return poly(filled(regular(4)), w, h);
    case "pentagon":
      return poly(filled(regular(5)), w, h);
    case "octagon":
      return poly(filled(regular(8, 22.5)), w, h);
    case "hexagon": {
      const k = Math.min(0.5, (s / w) * 0.25);
      return poly(
        [
          [k, 0],
          [1 - k, 0],
          [1, 0.5],
          [1 - k, 1],
          [k, 1],
          [0, 0.5],
        ],
        w,
        h,
      );
    }
    case "parallelogram": {
      const k = (s / w) * 0.25;
      return poly(
        [
          [k, 0],
          [1, 0],
          [1 - k, 1],
          [0, 1],
        ],
        w,
        h,
      );
    }
    case "trapezoid": {
      const k = (s / w) * 0.25;
      return poly(
        [
          [k, 0],
          [1 - k, 0],
          [1, 1],
          [0, 1],
        ],
        w,
        h,
      );
    }
    case "star": {
      const out = regular(5);
      const inn = regular(5, -54);
      return poly(filled(out.flatMap((p, i) => [p, [inn[i][0] * 0.382, inn[i][1] * 0.382] as P])), w, h);
    }
    case "heart":
      return (
        `M${w / 2},${h}C${w * 0.2},${h * 0.72} 0,${h * 0.52} 0,${h * 0.28}C0,${h * 0.08} ${w * 0.14},0 ${w * 0.26},0` +
        `C${w * 0.38},0 ${w * 0.47},${h * 0.09} ${w / 2},${h * 0.2}C${w * 0.53},${h * 0.09} ${w * 0.62},0 ${w * 0.74},0` +
        `C${w * 0.86},0 ${w},${h * 0.08} ${w},${h * 0.28}C${w},${h * 0.52} ${w * 0.8},${h * 0.72} ${w / 2},${h}Z`
      );
    case "cross": {
      const [a, b] = [(s / w) * 0.25, (s / h) * 0.25];
      return poly(
        [
          [a, 0],
          [1 - a, 0],
          [1 - a, b],
          [1, b],
          [1, 1 - b],
          [1 - a, 1 - b],
          [1 - a, 1],
          [a, 1],
          [a, 1 - b],
          [0, 1 - b],
          [0, b],
          [a, b],
        ],
        w,
        h,
      );
    }
    case "bolt":
      return poly(
        [
          [0.39, 0],
          [0.6, 0.28],
          [0.51, 0.32],
          [0.77, 0.56],
          [0.68, 0.6],
          [1, 1],
          [0.46, 0.69],
          [0.56, 0.64],
          [0.23, 0.45],
          [0.35, 0.39],
          [0, 0.18],
        ],
        w,
        h,
      );
    case "can": {
      const r = Math.min(h / 4, s / 8);
      return (
        `M0,${r}A${w / 2},${r} 0 0,1 ${w},${r}V${h - r}A${w / 2},${r} 0 0,1 0,${h - r}Z` +
        `M0,${r}A${w / 2},${r} 0 0,0 ${w},${r}`
      );
    }
    case "arrow":
      return poly(head(w), w, h);
    case "arrowleft":
      return poly(flip(head(w)), w, h);
    case "arrowdown":
      return poly(turned(head(h)), w, h);
    case "arrowup":
      return poly(turned(flip(head(h))), w, h);
    case "arrowboth": {
      const right = head(w).slice(2, 5);
      const k = head(w)[1][0];
      return poly(
        [[1 - k, 0.25], [k, 0.25], ...right, [k, 0.75], [1 - k, 0.75], [1 - k, 1], [0, 0.5], [1 - k, 0]] as P[],
        w,
        h,
      );
    }
    case "chevron":
    case "tag": {
      const k = Math.min(1, (s / w) * 0.5);
      return poly(
        [[0, 0], [1 - k, 0], [1, 0.5], [1 - k, 1], [0, 1], ...(kind === "chevron" ? [[k, 0.5]] : [])] as P[],
        w,
        h,
      );
    }
    case "bubble": {
      const hh = h * 0.82;
      const r = Math.min(w, hh) * 0.16;
      return `${rounded(hh, r)}H${w * 0.42}L${w * 0.24},${h}L${w * 0.2},${hh}H${r}Q0,${hh} 0,${hh - r}V${r}Q0,0 ${r},0Z`;
    }
    default:
      return `M0,0H${w}V${h}H0Z`;
  }
}
