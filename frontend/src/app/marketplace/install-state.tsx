"use client";

import { Import } from "lucide-react";
import { useRouter } from "next/navigation";
import { useState, useTransition } from "react";

import { setInstalled } from "./actions";

/** Foot of an app card: « Installée », or the button that installs it (administrators only). */
export function InstallState({
  name,
  label,
  installed,
  canManage,
  en,
}: {
  name: string;
  label: string;
  installed: boolean;
  canManage: boolean;
  en: boolean;
}) {
  const router = useRouter();
  const [busy, start] = useTransition();
  const [error, setError] = useState("");
  const T = (fr: string, enText: string) => (en ? enText : fr);

  if (installed)
    return (
      <span className="inline-flex items-center gap-1 rounded-full bg-success-subtle px-2 py-0.5 text-xs font-medium text-success-text">
        <Import className="size-3.5" aria-hidden />
        {T("Installée", "Installed")}
      </span>
    );
  if (!canManage)
    return <span className="text-xs text-muted">{T("Demandez à votre administrateur", "Ask your administrator")}</span>;
  return (
    <span className="flex flex-col items-center gap-1">
      <button
        type="button"
        className="btn-primary text-sm"
        disabled={busy}
        aria-label={`${T("Installer", "Install")} ${label}`}
        onClick={() => {
          setError("");
          start(async () => {
            const result = await setInstalled(name, true);
            if (!result.ok) setError(result.message);
            router.refresh();
          });
        }}
      >
        {busy ? T("Installation…", "Installing…") : T("Installer", "Install")}
      </button>
      {error && (
        <span role="alert" className="text-xs text-danger-text">
          {error}
        </span>
      )}
    </span>
  );
}
