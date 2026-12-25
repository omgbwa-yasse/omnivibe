/** EAN-13 barcode drawn in SVG (GS1 L, G and R patterns); any other code is shown as text only. */
const L = [
  "0001101",
  "0011001",
  "0010011",
  "0111101",
  "0100011",
  "0110001",
  "0101111",
  "0111011",
  "0110111",
  "0001011",
];
const G = [
  "0100111",
  "0110011",
  "0011011",
  "0100001",
  "0011101",
  "0111001",
  "0000101",
  "0010001",
  "0001001",
  "0010111",
];
const R = [
  "1110010",
  "1100110",
  "1101100",
  "1000010",
  "1011100",
  "1001110",
  "1010000",
  "1000100",
  "1001000",
  "1110100",
];
const PARITY = ["LLLLLL", "LLGLGG", "LLGGLG", "LLGGGL", "LGLLGG", "LGGLLG", "LGGGLL", "LGLGLG", "LGLGGL", "LGGLGL"];

export function ean13Bits(code: string): string | null {
  if (!/^\d{13}$/.test(code)) return null;
  const d = code.split("").map(Number);
  const sum = d.slice(0, 12).reduce((s, v, i) => s + v * (i % 2 ? 3 : 1), 0);
  if ((10 - (sum % 10)) % 10 !== d[12]) return null;
  const parity = PARITY[d[0]];
  let bits = "101";
  for (let i = 1; i <= 6; i++) bits += (parity[i - 1] === "L" ? L : G)[d[i]];
  bits += "01010";
  for (let i = 7; i <= 12; i++) bits += R[d[i]];
  return bits + "101";
}

export function Ean13({ code, height = 48 }: { code: string; height?: number }) {
  const bits = ean13Bits(code);
  if (!bits) return <span className="font-mono text-sm">{code}</span>;
  const w = bits.length + 18;
  return (
    <svg
      viewBox={`0 0 ${w} ${height + 12}`}
      className="h-auto w-full max-w-[220px]"
      role="img"
      aria-label={`Code-barres ${code}`}
    >
      <rect width={w} height={height + 12} fill="#fff" />
      {bits
        .split("")
        .map((b, i) =>
          b === "1" ? (
            <rect
              key={i}
              x={9 + i}
              y={0}
              width={1}
              height={[0, 1, 2, 45, 46, 47, 48, 49, 92, 93, 94].includes(i) ? height + 5 : height}
              fill="#000"
            />
          ) : null,
        )}
      <text x={w / 2} y={height + 11} textAnchor="middle" fontSize={9} fontFamily="monospace">
        {code}
      </text>
    </svg>
  );
}
