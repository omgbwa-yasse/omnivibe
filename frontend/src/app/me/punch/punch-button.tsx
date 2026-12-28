"use client";

import { useState, useTransition } from "react";
import { MapPin } from "lucide-react";

import { geoPunch, type PunchResult } from "./actions";

/** Reads the phone's position (high accuracy) and sends it; the server decides inside / outside. */
export function PunchButton() {
  const [state, setState] = useState<PunchResult>({});
  const [pending, start] = useTransition();
  const [locating, setLocating] = useState(false);
  const punch = () => {
    if (!("geolocation" in navigator)) {
      setState({ error: "Ce navigateur ne donne pas la position." });
      return;
    }
    setLocating(true);
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        setLocating(false);
        start(async () =>
          setState(
            await geoPunch({
              latitude: pos.coords.latitude,
              longitude: pos.coords.longitude,
              accuracy_m: Math.round(pos.coords.accuracy),
            }),
          ),
        );
      },
      (err) => {
        setLocating(false);
        setState({ error: err.code === 1 ? "Autorisez l'accès à la position pour pointer." : "Position introuvable." });
      },
      { enableHighAccuracy: true, timeout: 20000, maximumAge: 0 },
    );
  };
  return (
    <div className="flex flex-col items-center gap-4">
      <button
        type="button"
        onClick={punch}
        disabled={pending || locating}
        className="btn-primary h-28 w-28 flex-col rounded-full text-base"
      >
        <MapPin className="size-8" aria-hidden />
        {locating ? "Localisation…" : pending ? "Envoi…" : "Pointer"}
      </button>
      <p role="status" aria-live="polite" className={state.error ? "text-danger-text" : "text-success-text"}>
        {state.error ?? state.ok}
      </p>
    </div>
  );
}
