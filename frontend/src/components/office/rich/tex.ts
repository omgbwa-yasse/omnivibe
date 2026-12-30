/** Small LaTeX reader: enough for fractions, roots, indices, sums and Greek letters. Python reads the same (tex.py). */
export type Tex =
  | { k: "row"; c: Tex[] }
  | { k: "mi" | "mn" | "mo" | "text"; v: string }
  | { k: "frac"; a: Tex; b: Tex }
  | { k: "sqrt"; a: Tex; n?: Tex }
  | { k: "sup"; a: Tex; b: Tex; under?: Tex; big?: boolean };

const GREEK =
  "alpha:α beta:β gamma:γ delta:δ epsilon:ε zeta:ζ eta:η theta:θ iota:ι kappa:κ lambda:λ mu:μ nu:ν xi:ξ pi:π rho:ρ sigma:σ tau:τ phi:φ chi:χ psi:ψ omega:ω Gamma:Γ Delta:Δ Theta:Θ Lambda:Λ Pi:Π Sigma:Σ Phi:Φ Psi:Ψ Omega:Ω infty:∞ partial:∂ nabla:∇ emptyset:∅ ell:ℓ";
const SIGNS =
  "times:× div:÷ pm:± cdot:· le:≤ leq:≤ ge:≥ geq:≥ ne:≠ neq:≠ approx:≈ equiv:≡ to:→ rightarrow:→ leftarrow:← Rightarrow:⇒ in:∈ notin:∉ subset:⊂ cup:∪ cap:∩ forall:∀ exists:∃ sum:∑ prod:∏ int:∫ ldots:… left: right: quad:\u2003";
const table = (s: string) => Object.fromEntries(s.split(" ").map((x) => x.split(":")));
const LETTERS: Record<string, string> = table(GREEK);
const OPS: Record<string, string> = table(SIGNS);
const BIG = "∑∏";

export function parseTex(src: string): Tex {
  const t = src.match(/\\[A-Za-z]+|\\.|\d+(?:[.,]\d+)?|\s+|[^\s]/gu) ?? [];
  let i = 0;
  const blank = () => {
    while (t[i] !== undefined && !t[i].trim()) i++;
  };
  function group(): Tex {
    blank();
    if (t[i] !== "{") return atom();
    i++;
    const r = row("}");
    i++;
    return r;
  }
  function raw(): string {
    blank();
    if (t[i] !== "{") return t[i++] ?? "";
    let out = "";
    for (i++; i < t.length && t[i] !== "}"; i++) out += t[i];
    i++;
    return out;
  }
  function atom(): Tex {
    blank();
    const x = t[i++] ?? "";
    if (x === "{") {
      const r = row("}");
      i++;
      return r;
    }
    if (x === "\\frac") return { k: "frac", a: group(), b: group() };
    if (x === "\\sqrt") {
      blank();
      if (t[i] !== "[") return { k: "sqrt", a: group() };
      i++;
      const n = row("]");
      i++;
      return { k: "sqrt", n, a: group() };
    }
    if (x === "\\text" || x === "\\mathrm") return { k: "text", v: raw() };
    if (x[0] === "\\" && x.length > 1) {
      const name = x.slice(1);
      if (Object.hasOwn(LETTERS, name)) return { k: "mi", v: LETTERS[name] };
      if (Object.hasOwn(OPS, name)) return { k: "mo", v: OPS[name] };
      return { k: /^[A-Za-z]/.test(name) ? "text" : "mo", v: name };
    }
    if (/^\d/.test(x)) return { k: "mn", v: x };
    return { k: /^\p{L}$/u.test(x) ? "mi" : "mo", v: x };
  }
  function row(end: string): Tex {
    const c: Tex[] = [];
    for (blank(); i < t.length && t[i] !== end; blank()) {
      let a = atom();
      let [up, down]: (Tex | undefined)[] = [];
      for (blank(); t[i] === "^" || t[i] === "_"; blank()) {
        if (t[i++] === "^") up = group();
        else down = group();
      }
      if (up || down) {
        const big = a.k === "mo" && BIG.includes(a.v) && a.v !== "";
        a = { k: "sup", a, b: up ?? { k: "row", c: [] }, under: down, big };
      }
      c.push(a);
    }
    return c.length === 1 ? c[0] : { k: "row", c };
  }
  return row("");
}

const NS = "http://www.w3.org/1998/Math/MathML";
function el(name: string, ...children: (Node | string)[]): Element {
  const e = document.createElementNS(NS, name);
  e.append(...children);
  return e;
}
function draw(x: Tex): Element {
  switch (x.k) {
    case "row":
      return el("mrow", ...x.c.map(draw));
    case "frac":
      return el("mfrac", draw(x.a), draw(x.b));
    case "sqrt":
      return x.n ? el("mroot", draw(x.a), draw(x.n)) : el("msqrt", draw(x.a));
    case "sup": {
      const up = x.b.k === "row" && !x.b.c.length ? null : x.b;
      const [s, b, p] = x.big ? ["munder", "munderover", "mover"] : ["msub", "msubsup", "msup"];
      if (x.under && up) return el(b, draw(x.a), draw(x.under), draw(up));
      return x.under ? el(s, draw(x.a), draw(x.under)) : el(p, draw(x.a), draw(x.b));
    }
    case "text":
      return el("mtext", x.v);
    default:
      return el(x.k, x.v);
  }
}
export function mathElement(src: string): Element {
  const root = el("math", draw(parseTex(src)));
  root.setAttribute("aria-label", src);
  return root;
}
