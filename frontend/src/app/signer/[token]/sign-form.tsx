"use client";

import { useRef, useState, useTransition } from "react";
import { Eraser, PenLine } from "lucide-react";

import { askCode, declineSignature, submitSignature, type PublicSign } from "./actions";

/** Consent, typed name, drawn signature, code received; or a refusal with a reason. */
export function SignForm({ token, initial }: { token: string; initial: PublicSign }) {
  const [data, setData] = useState(initial);
  const [error, setError] = useState("");
  const [info, setInfo] = useState("");
  const [drawn, setDrawn] = useState(false);
  const [refusing, setRefusing] = useState(false);
  const [busy, start] = useTransition();
  const canvas = useRef<HTMLCanvasElement>(null);
  const last = useRef<{ x: number; y: number } | null>(null);

  if (data.me.status !== "pending" || data.status !== "pending") {
    const signed = data.me.status === "signed";
    return (
      <div role="status" className={`rounded p-4 ${signed ? "bg-green-50 text-green-900" : "bg-canvas"}`}>
        {signed
          ? data.done
            ? "Merci, le document est signé par tous. Le certificat de signature est disponible ci-dessous."
            : "Merci, votre signature est enregistrée. Vous serez prévenu quand tous auront signé."
          : data.me.status === "declined"
            ? "Vous avez refusé de signer ce document."
            : `Ce document n'est plus à signer (${data.status_label}).`}
      </div>
    );
  }

  const point = (e: React.PointerEvent<HTMLCanvasElement>) => {
    const r = e.currentTarget.getBoundingClientRect();
    return {
      x: ((e.clientX - r.left) * e.currentTarget.width) / r.width,
      y: ((e.clientY - r.top) * e.currentTarget.height) / r.height,
    };
  };
  const draw = (e: React.PointerEvent<HTMLCanvasElement>) => {
    if (!last.current) return;
    const ctx = e.currentTarget.getContext("2d");
    if (!ctx) return;
    const p = point(e);
    ctx.lineWidth = 3;
    ctx.lineCap = "round";
    ctx.strokeStyle = "#111827";
    ctx.beginPath();
    ctx.moveTo(last.current.x, last.current.y);
    ctx.lineTo(p.x, p.y);
    ctx.stroke();
    last.current = p;
    setDrawn(true);
  };
  const clear = () => {
    const c = canvas.current;
    c?.getContext("2d")?.clearRect(0, 0, c.width, c.height);
    setDrawn(false);
  };

  const onSign = (form: FormData) =>
    start(async () => {
      setError("");
      const r = await submitSignature(token, {
        code: String(form.get("code") ?? ""),
        typed_name: String(form.get("typed_name") ?? ""),
        consent: form.get("consent") === "on",
        signature: drawn && canvas.current ? canvas.current.toDataURL("image/png") : "",
      });
      if (r.ok) setData(r.data);
      else setError(r.error);
    });

  return (
    <div className="flex flex-col gap-4">
      {error && (
        <p role="alert" className="rounded bg-red-50 p-2 text-sm text-red-800">
          {error}
        </p>
      )}
      {refusing ? (
        <form
          className="flex flex-col gap-2"
          action={(form) =>
            start(async () => {
              const r = await declineSignature(token, String(form.get("reason") ?? ""));
              if (r.ok) setData(r.data);
              else setError(r.error);
            })
          }
        >
          <label htmlFor="reason" className="text-sm font-medium">
            Pourquoi refusez-vous de signer ?
          </label>
          <textarea id="reason" name="reason" rows={3} maxLength={500} className="input" required />
          <div className="flex gap-2">
            <button type="submit" className="btn-secondary" disabled={busy}>
              Confirmer le refus
            </button>
            <button type="button" className="text-sm text-brand hover:underline" onClick={() => setRefusing(false)}>
              Revenir à la signature
            </button>
          </div>
        </form>
      ) : (
        <form action={onSign} className="flex flex-col gap-3">
          <label htmlFor="typed_name" className="text-sm font-medium">
            Votre nom complet
          </label>
          <input
            id="typed_name"
            name="typed_name"
            required
            defaultValue={data.me.name}
            className="input"
            autoComplete="name"
          />
          <div className="flex items-center justify-between">
            <span id="pad-label" className="flex items-center gap-1 text-sm font-medium">
              <PenLine className="size-4" aria-hidden /> Votre signature
            </span>
            <button
              type="button"
              onClick={clear}
              className="flex items-center gap-1 text-sm text-brand hover:underline"
            >
              <Eraser className="size-4" aria-hidden /> Effacer
            </button>
          </div>
          <canvas
            ref={canvas}
            width={600}
            height={200}
            role="img"
            aria-labelledby="pad-label"
            className="h-40 w-full touch-none rounded border border-dashed border-line bg-white"
            onPointerDown={(e) => {
              e.currentTarget.setPointerCapture(e.pointerId);
              last.current = point(e);
            }}
            onPointerMove={draw}
            onPointerUp={() => (last.current = null)}
            onPointerCancel={() => (last.current = null)}
          />
          {data.code_needed && (
            <div className="flex flex-col gap-2 rounded bg-canvas p-3">
              <p className="text-sm">Pour confirmer votre identité, recevez un code à {data.me.contact}.</p>
              <div className="flex flex-wrap items-end gap-2">
                <button
                  type="button"
                  className="btn-secondary"
                  disabled={busy}
                  onClick={() =>
                    start(async () => {
                      setError("");
                      const r = await askCode(token);
                      if (r.ok) setInfo("Code envoyé. Il est valable 10 minutes.");
                      else setError(r.error ?? "Envoi impossible.");
                    })
                  }
                >
                  Recevoir le code
                </button>
                <label className="flex flex-col gap-1 text-sm">
                  <span className="font-medium">Code reçu</span>
                  <input
                    name="code"
                    inputMode="numeric"
                    autoComplete="one-time-code"
                    maxLength={7}
                    required
                    className="input w-36 text-center tracking-widest"
                  />
                </label>
              </div>
              {info && (
                <p role="status" className="text-sm text-green-800">
                  {info}
                </p>
              )}
            </div>
          )}
          <label className="flex items-start gap-2 text-sm">
            <input type="checkbox" name="consent" required className="mt-1" />
            <span>
              J&apos;ai lu le document et je le signe. Je sais que cette signature électronique m&apos;engage.
            </span>
          </label>
          <div className="flex flex-wrap items-center gap-3">
            <button type="submit" className="btn-primary" disabled={busy || !drawn}>
              Signer le document
            </button>
            <button type="button" className="text-sm text-muted hover:underline" onClick={() => setRefusing(true)}>
              Refuser de signer
            </button>
          </div>
        </form>
      )}
    </div>
  );
}
