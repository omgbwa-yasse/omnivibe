"use client";

import { MapPin } from "lucide-react";
import { useEffect, useRef, useState } from "react";

import { useT } from "@/i18n/client";

import { sendPosition } from "./actions";

const EVERY_MS = 2 * 60 * 1000;

/** Add-on fleet_gps — the driver shares the vehicle's position: once, or every 2 minutes while the page is open. */
export function SharePosition({ vehicleId }: { vehicleId: string }) {
  const { t } = useT();
  const [state, setState] = useState<"idle" | "sending" | "sent" | "error" | "denied">("idle");
  const [auto, setAuto] = useState(false);
  const [at, setAt] = useState<string>("");
  const timer = useRef<ReturnType<typeof setInterval> | null>(null);

  const send = () => {
    if (!("geolocation" in navigator)) return setState("error");
    setState("sending");
    navigator.geolocation.getCurrentPosition(
      async (p) => {
        const r = await sendPosition(vehicleId, p.coords.latitude, p.coords.longitude, p.coords.speed);
        setState(r.ok ? "sent" : "error");
        if (r.ok) setAt(new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }));
      },
      (err) => setState(err.code === err.PERMISSION_DENIED ? "denied" : "error"),
      { enableHighAccuracy: true, timeout: 20000, maximumAge: 30000 },
    );
  };

  useEffect(() => {
    if (!auto) return;
    timer.current = setInterval(send, EVERY_MS);
    return () => {
      if (timer.current) clearInterval(timer.current);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps -- restart only when the switch changes
  }, [auto]);

  return (
    <div className="flex flex-wrap items-center gap-3 text-sm">
      <button type="button" className="btn-secondary h-9" onClick={send} disabled={state === "sending"}>
        <MapPin className="size-4" aria-hidden />
        {t("fleet.gps.send")}
      </button>
      <label className="flex items-center gap-2">
        <input
          type="checkbox"
          checked={auto}
          onChange={(e) => {
            setAuto(e.target.checked);
            if (e.target.checked) send(); // first position at once, then every 2 minutes
          }}
        />
        {t("fleet.gps.auto")}
      </label>
      <span role="status" className={state === "error" || state === "denied" ? "text-danger" : "text-muted"}>
        {state === "sent" && t("fleet.gps.sent", { time: at })}
        {state === "sending" && t("fleet.gps.sending")}
        {state === "denied" && t("fleet.gps.denied")}
        {state === "error" && t("fleet.gps.error")}
      </span>
    </div>
  );
}
