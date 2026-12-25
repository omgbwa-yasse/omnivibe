"use client";

import { CloudOff, RefreshCw } from "lucide-react";
import { useCallback, useEffect, useRef, useState, useSyncExternalStore } from "react";
import { useRouter } from "next/navigation";

import { useT } from "@/i18n/client";
import { OUTBOX_EVENT, dropEntry, readOutbox, type OutboxEntry } from "@/lib/field-offline";

import { replayFieldAction } from "./actions";

const subscribe = (cb: () => void) => {
  window.addEventListener("online", cb);
  window.addEventListener("offline", cb);
  window.addEventListener(OUTBOX_EVENT, cb);
  window.addEventListener("storage", cb);
  return () => {
    window.removeEventListener("online", cb);
    window.removeEventListener("offline", cb);
    window.removeEventListener(OUTBOX_EVENT, cb);
    window.removeEventListener("storage", cb);
  };
};
const snapshot = () => `${navigator.onLine ? 1 : 0}|${window.localStorage.getItem("omni.field.outbox") ?? "[]"}`;

/**
 * Offline mode of the technician: registers the service worker (pages of the day kept on the phone),
 * shows the connection state and the actions waiting, and sends them in order when the network is back.
 */
export function OfflineBar() {
  const { t } = useT();
  const router = useRouter();
  const state = useSyncExternalStore(subscribe, snapshot, () => "1|[]");
  const online = state.startsWith("1");
  const pending: OutboxEntry[] = JSON.parse(state.slice(2));
  const [failed, setFailed] = useState<{ number: string; error: string }[]>([]);
  const [syncing, setSyncing] = useState(false);
  const busy = useRef(false);

  useEffect(() => {
    if ("serviceWorker" in navigator)
      navigator.serviceWorker.register("/field-sw.js", { scope: "/field" }).catch(() => {});
  }, []);

  const sync = useCallback(async () => {
    if (busy.current || !navigator.onLine) return;
    busy.current = true;
    setSyncing(true);
    let sent = 0;
    for (const e of readOutbox()) {
      const r = await replayFieldAction(e.id, e.action, e.body);
      if (r.ok) {
        dropEntry(e.key);
        sent += 1;
      } else if (r.final) {
        dropEntry(e.key);
        setFailed((f) => [...f, { number: e.number, error: r.error }]);
      } else break; // network lost again: keep the rest, in order
    }
    busy.current = false;
    setSyncing(false);
    if (sent) router.refresh();
  }, [router]);

  useEffect(() => {
    if (online && pending.length && !busy.current) {
      const id = setTimeout(sync, 0);
      return () => clearTimeout(id);
    }
  }, [online, pending.length, sync]);

  if (online && !pending.length && !failed.length) return null;
  return (
    <div role="status" className={`card flex flex-col gap-1 p-3 text-sm ${online ? "" : "border-warning"}`}>
      {!online && (
        <p className="flex items-center gap-2 font-medium text-warning-text">
          <CloudOff className="size-4" aria-hidden /> {t("field.offline.off")}
        </p>
      )}
      {pending.length > 0 && (
        <p className="flex flex-wrap items-center gap-2">
          {t("field.offline.pending", { count: pending.length })}
          {online && (
            <button type="button" className="btn-secondary h-8 text-xs" onClick={sync} disabled={syncing}>
              <RefreshCw className={`size-3 ${syncing ? "animate-spin" : ""}`} aria-hidden />
              {t("field.offline.sync")}
            </button>
          )}
        </p>
      )}
      {failed.map((f, n) => (
        <p key={n} className="text-danger">
          {t("field.offline.refused", { number: f.number, error: f.error })}
        </p>
      ))}
    </div>
  );
}
