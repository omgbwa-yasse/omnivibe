"use client";

import { useEffect, useRef, useState } from "react";

import { useT } from "@/i18n/client";

import { Dialog } from "./dialog";
import { richWords } from "./rich/words";
import { PALETTE } from "./toolbar";

type Stroke = { color: string; size: number; alpha: number; erase: boolean; points: [number, number][] };
const [CW, CH] = [1000, 620];

/** Freehand drawing with a mouse, a finger or a pen; gives back a picture. */
export function DrawDialog({ onDone, onClose }: { onDone: (f: File) => void; onClose: () => void }) {
  const { locale } = useT();
  const w = richWords(locale);
  const canvas = useRef<HTMLCanvasElement>(null);
  const [strokes, setStrokes] = useState<Stroke[]>([]);
  const [tool, setTool] = useState<"pen" | "marker" | "eraser">("pen");
  const [color, setColor] = useState("#17202e");
  const [size, setSize] = useState(4);
  const live = useRef<Stroke | null>(null);

  const draw = (list: Stroke[]) => {
    const ctx = canvas.current?.getContext("2d");
    if (!ctx) return;
    ctx.clearRect(0, 0, CW, CH);
    ctx.lineCap = ctx.lineJoin = "round";
    for (const s of list) {
      ctx.globalCompositeOperation = s.erase ? "destination-out" : "source-over";
      ctx.globalAlpha = s.alpha;
      ctx.strokeStyle = s.color;
      ctx.lineWidth = s.size;
      ctx.beginPath();
      s.points.forEach(([x, y], i) => (i ? ctx.lineTo(x, y) : ctx.moveTo(x, y)));
      if (s.points.length === 1) ctx.lineTo(s.points[0][0] + 0.1, s.points[0][1]);
      ctx.stroke();
    }
    ctx.globalAlpha = 1;
    ctx.globalCompositeOperation = "source-over";
  };
  useEffect(() => draw(strokes), [strokes]);
  const at = (e: React.PointerEvent): [number, number] => {
    const b = canvas.current!.getBoundingClientRect();
    return [((e.clientX - b.left) * CW) / b.width, ((e.clientY - b.top) * CH) / b.height];
  };
  const finish = () => {
    if (live.current) setStrokes((l) => [...l, live.current!]);
    requestAnimationFrame(() => (live.current = null));
  };
  function save() {
    // Only the drawn part, on a white background so that it stays readable in dark mode.
    const pts = strokes.filter((s) => !s.erase).flatMap((s) => s.points.map((p) => [...p, s.size] as const));
    const x1 = Math.max(0, Math.min(...pts.map((p) => p[0] - p[2])) - 12);
    const y1 = Math.max(0, Math.min(...pts.map((p) => p[1] - p[2])) - 12);
    const x2 = Math.min(CW, Math.max(...pts.map((p) => p[0] + p[2])) + 12);
    const y2 = Math.min(CH, Math.max(...pts.map((p) => p[1] + p[2])) + 12);
    const out = document.createElement("canvas");
    [out.width, out.height] = [Math.ceil(x2 - x1), Math.ceil(y2 - y1)];
    const ctx = out.getContext("2d")!;
    ctx.fillStyle = "#fff";
    ctx.fillRect(0, 0, out.width, out.height);
    ctx.drawImage(canvas.current!, -x1, -y1);
    out.toBlob((b) => {
      if (b) onDone(new File([b], `${w.drawing}.png`, { type: "image/png" }));
      onClose();
    }, "image/png");
  }
  return (
    <Dialog title={w.drawing} closeLabel={w.close} onClose={onClose}>
      <div className="mb-2 flex flex-wrap items-center gap-1.5">
        {(["pen", "marker", "eraser"] as const).map((t) => (
          <button
            key={t}
            type="button"
            aria-pressed={tool === t}
            className={tool === t ? "btn-primary" : "btn-secondary"}
            onClick={() => (setTool(t), setSize(t === "pen" ? 4 : 24))}
          >
            {w[t]}
          </button>
        ))}
        <label className="flex items-center gap-1.5 text-sm">
          {w.thickness}
          <input type="range" min={1} max={48} value={size} onChange={(e) => setSize(Number(e.target.value))} />
        </label>
      </div>
      <div className="mb-2 flex flex-wrap gap-1">
        {PALETTE.slice(0, 12).map((c) => (
          <button
            key={c}
            type="button"
            aria-label={c}
            aria-pressed={color === c}
            onClick={() => setColor(c)}
            style={{ background: c }}
            className={`size-7 rounded border border-gray-400 ${color === c ? "ring-2 ring-brand" : ""}`}
          />
        ))}
      </div>
      <canvas
        ref={canvas}
        width={CW}
        height={CH}
        aria-label={w.drawing}
        className="w-full cursor-crosshair touch-none rounded-md border border-line bg-white"
        onPointerDown={(e) => {
          e.currentTarget.setPointerCapture(e.pointerId);
          live.current = {
            color,
            size,
            alpha: tool === "marker" ? 0.35 : 1,
            erase: tool === "eraser",
            points: [at(e)],
          };
          draw([...strokes, live.current]);
        }}
        onPointerMove={(e) => {
          if (!live.current || !e.buttons) return;
          live.current.points.push(at(e));
          draw([...strokes, live.current]);
        }}
        onPointerUp={finish}
        onPointerCancel={finish}
      />
      <div className="mt-3 flex gap-2">
        <button
          type="button"
          className="btn-secondary"
          disabled={!strokes.length}
          onClick={() => setStrokes(strokes.slice(0, -1))}
        >
          {w.undo}
        </button>
        <button
          type="button"
          className="btn-secondary me-auto"
          disabled={!strokes.length}
          onClick={() => setStrokes([])}
        >
          {w.clear}
        </button>
        <button type="button" className="btn-primary" disabled={!strokes.some((s) => !s.erase)} onClick={save}>
          {w.ok}
        </button>
      </div>
    </Dialog>
  );
}
