"use client";

import { useEffect, useRef, useState } from "react";

import { type ScanDone, type ScanLookup, lookupCode, saveScan } from "./actions";

type Detector = { detect: (src: HTMLVideoElement) => Promise<{ rawValue: string }[]> };
declare global {
  interface Window {
    BarcodeDetector?: new (opts: { formats: string[] }) => Detector;
  }
}

const KINDS = [
  ["receipt", "Entrée"],
  ["issue", "Sortie"],
  ["count", "Comptage"],
] as const;

/** Camera scan (BarcodeDetector when the browser has it), or a typed / hand-scanner code. */
export function Scanner({ entity }: { entity: number }) {
  const video = useRef<HTMLVideoElement>(null);
  const [camera, setCamera] = useState<"off" | "on" | "none">("off");
  const [code, setCode] = useState("");
  const [found, setFound] = useState<ScanLookup | null>(null);
  const [kind, setKind] = useState<string>("issue");
  const [qty, setQty] = useState("1");
  const [wh, setWh] = useState("");
  const [error, setError] = useState("");
  const [done, setDone] = useState<ScanDone | null>(null);
  const [busy, setBusy] = useState(false);

  async function find(value: string) {
    const v = value.trim();
    if (!v) return;
    setCode(v);
    setError("");
    setDone(null);
    const r = await lookupCode(entity, v);
    if (r.error || !r.ok) {
      setFound(null);
      setError(r.error ?? "Code inconnu");
      return;
    }
    setFound(r.ok);
    setKind(r.ok.default_kind);
    setWh(r.ok.stock[0]?.warehouse ?? "");
    setQty(r.ok.default_kind === "count" ? (r.ok.stock[0]?.available ?? "0") : "1");
  }

  useEffect(() => {
    if (camera !== "on") return;
    let stream: MediaStream | null = null;
    let timer: number | undefined;
    let stopped = false;
    (async () => {
      if (!window.BarcodeDetector || !navigator.mediaDevices?.getUserMedia) {
        setCamera("none");
        return;
      }
      try {
        stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: "environment" } });
      } catch {
        setCamera("none");
        return;
      }
      const v = video.current;
      if (!v || stopped) return;
      v.srcObject = stream;
      await v.play();
      const detector = new window.BarcodeDetector({ formats: ["ean_13", "ean_8", "code_128", "upc_a", "qr_code"] });
      const tick = async () => {
        if (stopped) return;
        const hits = await detector.detect(v).catch(() => []);
        if (hits[0]?.rawValue) {
          setCamera("off");
          void find(hits[0].rawValue);
          return;
        }
        timer = window.setTimeout(tick, 250);
      };
      void tick();
    })();
    return () => {
      stopped = true;
      if (timer) window.clearTimeout(timer);
      stream?.getTracks().forEach((t) => t.stop());
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [camera]);

  async function submit() {
    setBusy(true);
    setError("");
    const r = await saveScan({ entity, code, kind, quantity: qty, warehouse: wh });
    setBusy(false);
    if (r.error || !r.ok) {
      setError(r.error ?? "Erreur");
      return;
    }
    setDone(r.ok);
    setFound(null);
    setCode("");
  }

  return (
    <div className="flex flex-col gap-3">
      <div className="flex flex-wrap gap-2">
        <button type="button" className="btn-primary" onClick={() => setCamera(camera === "on" ? "off" : "on")}>
          {camera === "on" ? "Arrêter la caméra" : "Scanner avec la caméra"}
        </button>
        <form
          className="flex flex-1 gap-2"
          onSubmit={(e) => {
            e.preventDefault();
            void find(code);
          }}
        >
          <label htmlFor="code" className="sr-only">
            Code-barres ou code article
          </label>
          <input
            id="code"
            value={code}
            onChange={(e) => setCode(e.target.value)}
            placeholder="Code-barres ou code article"
            className="input min-w-0 flex-1"
            autoComplete="off"
            inputMode="numeric"
          />
          <button type="submit" className="btn-secondary">
            Chercher
          </button>
        </form>
      </div>
      {camera === "on" && <video ref={video} className="w-full max-w-md rounded bg-black" muted playsInline />}
      {camera === "none" && (
        <p className="text-sm text-warning">
          Ce navigateur ne lit pas les codes-barres par la caméra : saisissez le code ou utilisez une douchette.
        </p>
      )}
      {error && (
        <p role="alert" className="text-sm text-danger">
          {error}
        </p>
      )}
      {done && (
        <p role="status" className="text-sm text-success">
          {done.kind_label} de {done.quantity} · {done.product} · reste {done.available} ({done.warehouse})
        </p>
      )}
      {found && (
        <section className="card flex flex-col gap-3 p-4" aria-label={found.product.name}>
          <div>
            <h2 className="font-semibold">{found.product.name}</h2>
            <p className="text-xs text-muted">
              {found.product.code} · {found.product.barcode}
            </p>
          </div>
          <div className="flex flex-wrap gap-2" role="radiogroup" aria-label="Opération">
            {KINDS.map(([k, label]) => (
              <button
                key={k}
                type="button"
                role="radio"
                aria-checked={kind === k}
                className={kind === k ? "btn-primary" : "btn-secondary"}
                onClick={() => {
                  setKind(k);
                  if (k === "count") setQty(found.stock.find((s) => s.warehouse === wh)?.available ?? "0");
                  else setQty("1");
                }}
              >
                {label}
              </button>
            ))}
          </div>
          <div className="flex flex-wrap items-end gap-2">
            <label className="flex flex-col text-xs">
              {kind === "count" ? "Quantité comptée" : "Quantité"}
              <input value={qty} onChange={(e) => setQty(e.target.value)} inputMode="decimal" className="input w-28" />
            </label>
            <label className="flex flex-col text-xs">
              Magasin
              <select value={wh} onChange={(e) => setWh(e.target.value)} className="input w-auto">
                {found.stock.map((s) => (
                  <option key={s.warehouse} value={s.warehouse}>
                    {s.name} ({s.available})
                  </option>
                ))}
              </select>
            </label>
            <button type="button" className="btn-primary" disabled={busy} onClick={() => void submit()}>
              {busy ? "…" : "Valider"}
            </button>
          </div>
        </section>
      )}
    </div>
  );
}
