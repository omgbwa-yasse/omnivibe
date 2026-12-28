"use client";

import { Bell, BellOff } from "lucide-react";
import { useEffect, useState } from "react";

import { dropPushSubscription, savePushSubscription, testPush } from "./actions";

const TEXT = {
  fr: { on: "Recevoir sur cet appareil", off: "Ne plus recevoir sur cet appareil", denied: "Notifications bloquées par le navigateur", test: "Essai", sent: "Envoyé" },
  en: { on: "Receive on this device", off: "Stop on this device", denied: "Notifications blocked by the browser", test: "Test", sent: "Sent" },
};

function bytes(base64url: string) {
  const s = atob(base64url.replace(/-/g, "+").replace(/_/g, "/") + "=".repeat((4 - (base64url.length % 4)) % 4));
  return Uint8Array.from(s, (c) => c.charCodeAt(0));
}

/** Add-on notifications_push: subscribe this browser (the browser asks the permission). */
export function PushToggle({ publicKey, locale }: { publicKey: string; locale: string }) {
  const t = TEXT[locale === "en" ? "en" : "fr"];
  const [sub, setSub] = useState<PushSubscription | null>(null);
  const [state, setState] = useState<"loading" | "ready" | "unsupported" | "denied">("loading");
  const [note, setNote] = useState("");

  useEffect(() => {
    if (!("serviceWorker" in navigator) || !("PushManager" in window)) {
      void Promise.resolve().then(() => setState("unsupported"));
      return;
    }
    void navigator.serviceWorker.ready
      .then((reg) => reg.pushManager.getSubscription())
      .then((s) => {
        setSub(s);
        setState(Notification.permission === "denied" ? "denied" : "ready");
      });
  }, []);

  if (state === "unsupported" || state === "loading") return null;
  if (state === "denied") return <span className="text-xs text-muted">{t.denied}</span>;

  async function toggle() {
    const reg = await navigator.serviceWorker.ready;
    if (sub) {
      await dropPushSubscription(sub.endpoint);
      await sub.unsubscribe();
      setSub(null);
      return;
    }
    if ((await Notification.requestPermission()) !== "granted") {
      setState("denied");
      return;
    }
    const created = await reg.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: bytes(publicKey) });
    await savePushSubscription(created.toJSON());
    setSub(created);
  }

  return (
    <span className="flex items-center gap-1">
      <button type="button" className="btn-secondary" onClick={() => void toggle()}>
        {sub ? <BellOff className="size-4" aria-hidden /> : <Bell className="size-4" aria-hidden />}
        {sub ? t.off : t.on}
      </button>
      {sub && (
        <button
          type="button"
          className="btn-secondary"
          onClick={() => void testPush().then(() => setNote(t.sent))}
        >
          {note || t.test}
        </button>
      )}
    </span>
  );
}
