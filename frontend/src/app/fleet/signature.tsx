"use client";

import { useRef, useState } from "react";

import { useT } from "@/i18n/client";

/** Finger or mouse signature on a canvas, sent as a PNG data URL in the hidden field `signature`. */
export function SignatureField() {
  const { t } = useT();
  const canvas = useRef<HTMLCanvasElement>(null);
  const drawing = useRef(false);
  const [value, setValue] = useState("");
  const point = (e: React.PointerEvent<HTMLCanvasElement>) => {
    const r = e.currentTarget.getBoundingClientRect();
    return [
      ((e.clientX - r.left) * e.currentTarget.width) / r.width,
      ((e.clientY - r.top) * e.currentTarget.height) / r.height,
    ];
  };
  const down = (e: React.PointerEvent<HTMLCanvasElement>) => {
    const ctx = e.currentTarget.getContext("2d");
    if (!ctx) return;
    e.currentTarget.setPointerCapture(e.pointerId);
    drawing.current = true;
    ctx.lineWidth = 2.5;
    ctx.lineCap = "round";
    ctx.strokeStyle = "#111827";
    ctx.beginPath();
    const [x, y] = point(e);
    ctx.moveTo(x, y);
  };
  const move = (e: React.PointerEvent<HTMLCanvasElement>) => {
    if (!drawing.current) return;
    const ctx = e.currentTarget.getContext("2d");
    const [x, y] = point(e);
    ctx?.lineTo(x, y);
    ctx?.stroke();
  };
  const up = () => {
    if (!drawing.current || !canvas.current) return;
    drawing.current = false;
    setValue(canvas.current.toDataURL("image/png"));
  };
  const clear = () => {
    const c = canvas.current;
    c?.getContext("2d")?.clearRect(0, 0, c.width, c.height);
    setValue("");
  };
  return (
    <div className="flex flex-col gap-1">
      <span className="text-sm font-medium">{t("fleet.form.signature")}</span>
      <canvas
        ref={canvas}
        width={600}
        height={200}
        aria-label={t("fleet.form.signature")}
        className="h-36 w-full touch-none rounded-md border border-line bg-white"
        onPointerDown={down}
        onPointerMove={move}
        onPointerUp={up}
        onPointerLeave={up}
      />
      <input type="hidden" name="signature" value={value} />
      <button type="button" onClick={clear} className="btn-secondary self-start text-sm">
        {t("fleet.form.clearSignature")}
      </button>
    </div>
  );
}
