"use client";

import { CloudOff, RefreshCw, X } from "lucide-react";
import { useCallback, useEffect, useRef, useState, useSyncExternalStore } from "react";

import {
  addApplied,
  addRefused,
  clearRefused,
  deviceCode,
  dropOps,
  readOutbox,
  readRefused,
  subscribeOffline,
  type OfflineResult,
} from "@/lib/offline";
import { syncOffline } from "@/lib/offline-actions";

/**
 * Shared offline banner: registers the service worker of the app's pages, shows the connection state and the
 * operations waiting, sends them in order when the network is back, and keeps the refusals with their reason.
 */
export function OfflineBar({
  app,
  entity,
  scope,
  onSynced,
}: {
  app: string;
  entity: number;
  scope: string;
  onSynced?: (results: OfflineResult[]) => void;
}) {
  const state = useSyncExternalStore(
    subscribeOffline,
    () =>
      `${navigator.onLine ? 1 : 0}|${readOutbox(app, entity).length}|${JSON.stringify(readRefused(app, entity))}`,
    () => "1|0|[]",
  );
  const [on, count, refusedRaw] = splitState(state);
  const online = on === "1";
  const pending = Number(count);
  const refused = JSON.parse(refusedRaw) as { id: string; label: string; error: string }[];
  const [syncing, setSyncing] = useState(false);
  const [error, setError] = useState("");
  const busy = useRef(false);

  useEffect(() => {
    if ("serviceWorker" in navigator)
      navigator.serviceWorker.register("/omni-offline-sw.js", { scope }).catch(() => {});
  }, [scope]);

  const sync = useCallback(async () => {
    if (busy.current || !navigator.onLine) return;
    const ops = readOutbox(app, entity);
    if (!ops.length) return;
    busy.current = true;
    setSyncing(true);
    setError("");
    const r = await syncOffline(
      app,
      entity,
      deviceCode(),
      ops.map(({ id, kind, at, data }) => ({ id, kind, at, data })),
    ).catch((e: unknown) => ({ ok: false as const, error: String(e), network: true }));
    if (r.ok) {
      const byId = new Map(ops.map((o) => [o.id, o]));
      addApplied(app, entity, r.results.filter((x) => x.status === "applied"));
      addRefused(
        app,
        entity,
        r.results
          .filter((x) => x.status === "refused")
          .map((x) => ({ id: x.id, label: byId.get(x.id)?.label ?? x.id, error: x.error, at: byId.get(x.id)?.at ?? "" })),
      );
      dropOps(app, entity, r.results.map((x) => x.id));
      onSynced?.(r.results);
    } else if (!r.network) setError(r.error);
    busy.current = false;
    setSyncing(false);
  }, [app, entity, onSynced]);

  useEffect(() => {
    if (online && pending && !busy.current) {
      const id = setTimeout(sync, 0);
      return () => clearTimeout(id);
    }
  }, [online, pending, sync]);

  if (online && !pending && !refused.length && !error) return null;
  return (
    <div role="status" className={`card flex flex-col gap-1 p-3 text-sm ${online ? "" : "border-warning"}`}>
      {!online && (
        <p className="flex items-center gap-2 font-medium text-warning-text">
          <CloudOff className="size-4" aria-hidden /> Hors ligne : vous pouvez continuer, tout est gardé sur
          l&apos;appareil.
        </p>
      )}
      {pending > 0 && (
        <p className="flex flex-wrap items-center gap-2">
          {pending} opération{pending > 1 ? "s" : ""} en attente d&apos;envoi
          {online && (
            <button type="button" className="btn-secondary h-8 text-xs" onClick={sync} disabled={syncing}>
              <RefreshCw className={`size-3 ${syncing ? "animate-spin" : ""}`} aria-hidden />
              Synchroniser
            </button>
          )}
        </p>
      )}
      {error && <p className="text-danger">Envoi impossible : {error}</p>}
      {refused.length > 0 && (
        <div className="flex flex-col gap-1">
          <p className="flex items-center justify-between gap-2 font-medium text-danger">
            Refusé par le serveur :
            <button type="button" className="btn-ghost h-7 text-xs" onClick={() => clearRefused(app, entity)}>
              <X className="size-3" aria-hidden /> Effacer
            </button>
          </p>
          {refused.map((f) => (
            <p key={f.id} className="text-danger">
              {f.label} — {f.error}
            </p>
          ))}
        </div>
      )}
    </div>
  );
}

function splitState(s: string): [string, string, string] {
  const a = s.indexOf("|");
  const b = s.indexOf("|", a + 1);
  return [s.slice(0, a), s.slice(a + 1, b), s.slice(b + 1)];
}
