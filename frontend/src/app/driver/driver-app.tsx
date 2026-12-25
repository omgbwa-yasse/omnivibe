"use client";

import { MapPin, Phone } from "lucide-react";
import { useCallback, useEffect, useRef, useState, useSyncExternalStore } from "react";

import { OfflineBar } from "@/components/offline-bar";
import { enqueue, readSnapshot, saveSnapshot, subscribeOffline, type OfflineOp } from "@/lib/offline";
import { fetchSnapshot } from "@/lib/offline-actions";

type Stop = {
  id: string;
  number: string;
  sequence: number;
  recipient_name: string;
  recipient_phone: string;
  address: string;
  window: string;
  packages: number;
  instructions: string;
  status: string;
  received_by: string;
  failure_reason: string;
};
type RoundRow = {
  id: string;
  number: string;
  date: string;
  status: string;
  plate: string;
  vehicle_id: string;
  vehicle_odometer: number | null;
  start_km: number | null;
  stops: Stop[];
};
export type FleetSnapshot = {
  taken_at: string;
  entity_name: string;
  today: string;
  require_signature: boolean;
  reasons: { id: string; label: string }[];
  rounds: RoundRow[];
};

const APP = "fleet";
const ROUND_LABEL: Record<string, string> = {
  planned: "Prévue",
  in_progress: "En cours",
  completed: "Terminée",
  draft: "Brouillon",
};
const STOP_LABEL: Record<string, string> = {
  out: "À livrer",
  planned: "Prévue",
  delivered: "Livrée",
  failed: "Échec",
  pending: "En attente",
};

/** Applies the operations still on the phone to the server copy, so the screen shows what the driver did. */
function view(snap: FleetSnapshot, outbox: OfflineOp[]): RoundRow[] {
  const rounds: RoundRow[] = structuredClone(snap.rounds);
  for (const o of outbox) {
    const r = rounds.find((x) => x.id === o.data.round);
    if (o.kind === "start" && r) {
      r.status = "in_progress";
      for (const s of r.stops) if (s.status === "planned") s.status = "out"; // as the server does at departure
    }
    if (o.kind === "complete" && r) r.status = "completed";
    for (const x of rounds)
      for (const s of x.stops)
        if (s.id === o.data.delivery) {
          if (o.kind === "deliver") {
            s.status = "delivered";
            s.received_by = String(o.data.received_by ?? "");
          }
          if (o.kind === "fail") {
            s.status = "failed";
            s.failure_reason = String(o.data.reason ?? "");
          }
        }
  }
  return rounds;
}

export function DriverApp({ entity, initial }: { entity: number; initial: FleetSnapshot | null }) {
  useEffect(() => {
    const kept = readSnapshot<FleetSnapshot>(APP, entity);
    if (initial && (!kept || kept.taken_at < initial.taken_at)) saveSnapshot(APP, entity, initial);
  }, [entity, initial]);
  const raw = useSyncExternalStore(
    subscribeOffline,
    () =>
      `${localStorage.getItem(`omni.offline.${APP}.${entity}.snapshot`) ?? "null"}§${localStorage.getItem(`omni.offline.${APP}.${entity}.outbox`) ?? "[]"}`,
    () => `${JSON.stringify(initial)}§[]`,
  );
  const [snapRaw, outRaw] = raw.split("§");
  const snap = (JSON.parse(snapRaw) as FleetSnapshot | null) ?? initial;
  const outbox = JSON.parse(outRaw) as OfflineOp[];
  const refresh = useCallback(async () => {
    const s = await fetchSnapshot<FleetSnapshot>(APP, entity);
    if (s) saveSnapshot(APP, entity, s);
  }, [entity]);

  if (!snap)
    return (
      <main className="mx-auto max-w-xl p-4">
        <p className="card p-4">
          Aucune copie de la tournée sur ce téléphone. Ouvrez cette page une fois avec le réseau.
        </p>
      </main>
    );
  const rounds = view(snap, outbox);
  return (
    <main className="mx-auto flex max-w-2xl flex-col gap-4 p-4">
      <header>
        <h1 className="text-xl font-semibold">Ma tournée — {snap.entity_name}</h1>
        <p className="text-xs text-muted">Copie du {new Date(snap.taken_at).toLocaleString("fr-FR")}</p>
      </header>
      <OfflineBar app={APP} entity={entity} scope="/driver" onSynced={refresh} />
      {rounds.length === 0 && <p className="card p-4">Aucune tournée prévue pour vous aujourd&apos;hui ou demain.</p>}
      {rounds.map((r) => (
        <RoundCard key={r.id} entity={entity} r={r} snap={snap} />
      ))}
    </main>
  );
}

function RoundCard({ entity, r, snap }: { entity: number; r: RoundRow; snap: FleetSnapshot }) {
  const [km, setKm] = useState(String(r.vehicle_odometer ?? ""));
  const [endKm, setEndKm] = useState("");
  const today = r.date === snap.today;
  const left = r.stops.filter((s) => s.status === "out" || s.status === "planned").length;
  return (
    <section className="card flex flex-col">
      <div className="flex flex-wrap items-center gap-2 border-b border-line p-4">
        <h2 className="flex-1 font-semibold">
          {r.number} · {r.plate}
          {!today && <span className="ml-2 text-xs text-muted">(demain)</span>}
        </h2>
        <span className="rounded-full bg-brand-subtle px-2 py-0.5 text-xs">{ROUND_LABEL[r.status] ?? r.status}</span>
      </div>
      {r.status === "planned" && today && (
        <div className="flex flex-wrap items-end gap-2 border-b border-line p-4">
          <label className="flex flex-1 flex-col gap-1 text-sm">
            Kilométrage au départ
            <input className="input" inputMode="numeric" value={km} onChange={(e) => setKm(e.target.value)} />
          </label>
          <button
            type="button"
            className="btn-primary"
            disabled={!km}
            onClick={() => enqueue(APP, entity, "start", { round: r.id, start_km: Number(km) }, `Départ ${r.number}`)}
          >
            Partir
          </button>
        </div>
      )}
      <ol className="divide-y divide-line">
        {r.stops.map((s) => (
          <StopRow key={s.id} entity={entity} s={s} active={r.status === "in_progress"} snap={snap} />
        ))}
      </ol>
      {r.status === "in_progress" && (
        <>
          <Position entity={entity} vehicle={r.vehicle_id} />
          <div className="flex flex-wrap items-end gap-2 border-t border-line p-4">
            <label className="flex flex-1 flex-col gap-1 text-sm">
              Kilométrage au retour{" "}
              {left > 0 && <span className="text-xs text-warning-text">({left} arrêt(s) non traité(s))</span>}
              <input className="input" inputMode="numeric" value={endKm} onChange={(e) => setEndKm(e.target.value)} />
            </label>
            <button
              type="button"
              className="btn-primary"
              disabled={!endKm}
              onClick={() =>
                enqueue(APP, entity, "complete", { round: r.id, end_km: Number(endKm) }, `Retour ${r.number}`)
              }
            >
              Terminer la tournée
            </button>
          </div>
        </>
      )}
    </section>
  );
}

function StopRow({ entity, s, active, snap }: { entity: number; s: Stop; active: boolean; snap: FleetSnapshot }) {
  const [mode, setMode] = useState<"" | "deliver" | "fail">("");
  const [name, setName] = useState("");
  const [note, setNote] = useState("");
  const [reason, setReason] = useState("");
  const [signature, setSignature] = useState("");
  const [error, setError] = useState("");
  const open = s.status === "out" && active;
  const done = () => {
    setMode("");
    setError("");
  };
  return (
    <li className="flex flex-col gap-2 px-4 py-3">
      <div className="flex items-start gap-3">
        <span className="grid size-7 shrink-0 place-items-center rounded-full bg-brand-subtle text-sm font-semibold text-brand">
          {s.sequence}
        </span>
        <div className="min-w-0 flex-1">
          <p className="font-medium">
            {s.number} · {s.recipient_name}
          </p>
          <p className="text-sm">{s.address}</p>
          <p className="text-sm text-muted">
            {[s.window, `${s.packages} colis`, s.instructions].filter(Boolean).join(" · ")}
          </p>
          {s.status === "delivered" && s.received_by && <p className="text-sm text-muted">Reçu par {s.received_by}</p>}
          {s.status === "failed" && (
            <p className="text-sm text-danger">{snap.reasons.find((x) => x.id === s.failure_reason)?.label}</p>
          )}
        </div>
        <span className="text-xs">{STOP_LABEL[s.status] ?? s.status}</span>
      </div>
      {open && !mode && (
        <div className="flex flex-wrap gap-2">
          {s.recipient_phone && (
            <a className="btn-secondary h-9" href={`tel:${s.recipient_phone}`}>
              <Phone className="size-4" aria-hidden /> Appeler
            </a>
          )}
          <button type="button" className="btn-primary h-9" onClick={() => setMode("deliver")}>
            Livré
          </button>
          <button type="button" className="btn-secondary h-9" onClick={() => setMode("fail")}>
            Échec
          </button>
        </div>
      )}
      {mode === "deliver" && (
        <div className="flex flex-col gap-2">
          <label className="flex flex-col gap-1 text-sm">
            Nom de la personne qui reçoit
            <input className="input" value={name} onChange={(e) => setName(e.target.value)} />
          </label>
          <SignaturePad onChange={setSignature} />
          {snap.require_signature && (
            <p className="text-xs text-muted">La signature du destinataire est obligatoire.</p>
          )}
          <label className="flex flex-col gap-1 text-sm">
            Remarque
            <input className="input" value={note} onChange={(e) => setNote(e.target.value)} />
          </label>
          {error && <p className="text-sm text-danger">{error}</p>}
          <div className="flex gap-2">
            <button type="button" className="btn-secondary flex-1" onClick={done}>
              Annuler
            </button>
            <button
              type="button"
              className="btn-primary flex-1"
              onClick={() => {
                if (!name.trim()) return setError("Donnez le nom de la personne qui reçoit.");
                if (snap.require_signature && !signature) return setError("Faites signer le destinataire.");
                enqueue(
                  APP,
                  entity,
                  "deliver",
                  { delivery: s.id, received_by: name.trim(), signature, note },
                  `Livraison ${s.number}`,
                );
                done();
              }}
            >
              Valider la livraison
            </button>
          </div>
        </div>
      )}
      {mode === "fail" && (
        <div className="flex flex-col gap-2">
          <label className="flex flex-col gap-1 text-sm">
            Motif
            <select className="input" value={reason} onChange={(e) => setReason(e.target.value)}>
              <option value="">—</option>
              {snap.reasons.map((x) => (
                <option key={x.id} value={x.id}>
                  {x.label}
                </option>
              ))}
            </select>
          </label>
          <label className="flex flex-col gap-1 text-sm">
            Remarque {reason === "other" && "(obligatoire)"}
            <input className="input" value={note} onChange={(e) => setNote(e.target.value)} />
          </label>
          {error && <p className="text-sm text-danger">{error}</p>}
          <div className="flex gap-2">
            <button type="button" className="btn-secondary flex-1" onClick={done}>
              Annuler
            </button>
            <button
              type="button"
              className="btn-primary flex-1"
              onClick={() => {
                if (!reason) return setError("Choisissez le motif.");
                if (reason === "other" && !note.trim()) return setError("Expliquez ce qui s'est passé.");
                enqueue(APP, entity, "fail", { delivery: s.id, reason, note }, `Échec ${s.number}`);
                done();
              }}
            >
              Enregistrer l&apos;échec
            </button>
          </div>
        </div>
      )}
    </li>
  );
}

function SignaturePad({ onChange }: { onChange: (v: string) => void }) {
  const ref = useRef<HTMLCanvasElement>(null);
  const drawing = useRef(false);
  const point = (e: React.PointerEvent<HTMLCanvasElement>) => {
    const r = e.currentTarget.getBoundingClientRect();
    return [
      ((e.clientX - r.left) * e.currentTarget.width) / r.width,
      ((e.clientY - r.top) * e.currentTarget.height) / r.height,
    ];
  };
  return (
    <div className="flex flex-col gap-1 text-sm">
      Signature du destinataire
      <canvas
        ref={ref}
        width={500}
        height={160}
        className="h-32 w-full touch-none rounded border border-line bg-white"
        onPointerDown={(e) => {
          const ctx = e.currentTarget.getContext("2d");
          if (!ctx) return;
          e.currentTarget.setPointerCapture(e.pointerId);
          drawing.current = true;
          ctx.lineWidth = 2.5;
          ctx.lineCap = "round";
          ctx.beginPath();
          const [x, y] = point(e);
          ctx.moveTo(x, y);
        }}
        onPointerMove={(e) => {
          if (!drawing.current) return;
          const ctx = e.currentTarget.getContext("2d");
          const [x, y] = point(e);
          ctx?.lineTo(x, y);
          ctx?.stroke();
        }}
        onPointerUp={(e) => {
          drawing.current = false;
          onChange(e.currentTarget.toDataURL("image/png"));
        }}
      />
      <button
        type="button"
        className="btn-ghost h-7 self-start text-xs"
        onClick={() => {
          const c = ref.current;
          c?.getContext("2d")?.clearRect(0, 0, c.width, c.height);
          onChange("");
        }}
      >
        Effacer
      </button>
    </div>
  );
}

const EVERY_MS = 2 * 60 * 1000;

/** Positions are noted on the phone (with their time) and sent with the rest when the network is back. */
function Position({ entity, vehicle }: { entity: number; vehicle: string }) {
  const [auto, setAuto] = useState(false);
  const [msg, setMsg] = useState("");
  const note = useCallback(() => {
    if (!("geolocation" in navigator)) return setMsg("Position indisponible sur cet appareil.");
    navigator.geolocation.getCurrentPosition(
      (p) => {
        const at = new Date().toISOString();
        enqueue(
          APP,
          entity,
          "positions",
          {
            vehicle,
            points: [
              {
                latitude: p.coords.latitude,
                longitude: p.coords.longitude,
                speed_kmh: p.coords.speed ? p.coords.speed * 3.6 : null,
                at,
              },
            ],
          },
          "Position",
        );
        setMsg(`Position notée à ${new Date().toLocaleTimeString("fr-FR", { hour: "2-digit", minute: "2-digit" })}`);
      },
      (err) => setMsg(err.code === err.PERMISSION_DENIED ? "Accès à la position refusé." : "Position introuvable."),
      { enableHighAccuracy: true, timeout: 20000, maximumAge: 30000 },
    );
  }, [entity, vehicle]);
  useEffect(() => {
    if (!auto) return;
    const id = setInterval(note, EVERY_MS);
    return () => clearInterval(id);
  }, [auto, note]);
  return (
    <div className="flex flex-wrap items-center gap-3 border-t border-line p-4 text-sm">
      <button type="button" className="btn-secondary h-9" onClick={note}>
        <MapPin className="size-4" aria-hidden /> Noter ma position
      </button>
      <label className="flex items-center gap-2">
        <input
          type="checkbox"
          checked={auto}
          onChange={(e) => {
            setAuto(e.target.checked);
            if (e.target.checked) note();
          }}
        />
        Toutes les 2 minutes
      </label>
      {msg && <span className="text-muted">{msg}</span>}
    </div>
  );
}
