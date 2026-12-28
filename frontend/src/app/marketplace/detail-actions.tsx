"use client";

import { useRouter } from "next/navigation";
import { useState, useTransition } from "react";

import { setInstalled } from "./actions";

export function MarketplaceDetailActions({
  name,
  label,
  installed,
  canManage,
  records,
  requiredBy,
  href,
  en,
}: {
  name: string;
  label: string;
  installed: boolean;
  canManage: boolean;
  records: number;
  requiredBy: string[];
  href: string | null;
  en: boolean;
}) {
  const router = useRouter();
  const [busy, start] = useTransition();
  const [confirm, setConfirm] = useState(false);
  const [error, setError] = useState("");
  const T = (fr: string, enText: string) => (en ? enText : fr);

  const run = (install: boolean) => {
    setError("");
    start(async () => {
      const result = await setInstalled(name, install);
      if (!result.ok) setError(result.message);
      setConfirm(false);
      router.refresh();
    });
  };

  return (
    <div className="flex flex-col gap-3">
      {error && (
        <p role="alert" className="text-sm text-danger">
          {error}
        </p>
      )}
      <div className="flex flex-wrap items-center gap-2">
        {installed && href && (
          <a href={href} className="btn-primary">
            {T("Ouvrir l'application", "Open application")}
          </a>
        )}
        {canManage &&
          (installed ? (
            <button type="button" className="btn-secondary" disabled={busy} onClick={() => setConfirm(true)}>
              {T("Désactiver", "Switch off")}
            </button>
          ) : (
            <button type="button" className="btn-primary" disabled={busy} onClick={() => run(true)}>
              {busy ? T("Installation…", "Installing…") : T("Installer", "Install")}
            </button>
          ))}
      </div>
      {confirm && (
        <div className="fixed inset-0 z-[1050] grid place-items-center bg-black/40 p-4" role="presentation">
          <div
            role="alertdialog"
            aria-modal="true"
            aria-labelledby="marketplace-confirm"
            className="card w-full max-w-md p-5"
          >
            <h2 id="marketplace-confirm" className="mb-2 text-lg font-semibold">
              {T("Désactiver", "Switch off")} {label} ?
            </h2>
            {requiredBy.length > 0 ? (
              <p className="text-sm">
                {T(
                  "Impossible : d'autres applications installées en ont besoin.",
                  "Not possible: other installed apps need it.",
                )}
              </p>
            ) : (
              <p className="text-sm">
                {records > 0
                  ? T(
                      `${records.toLocaleString("fr-FR")} fiche(s) seront conservées.`,
                      `${records.toLocaleString("en-GB")} record(s) will be kept.`,
                    )
                  : T("Aucune fiche ne sera supprimée.", "No records will be deleted.")}{" "}
                {T("Les données seront retrouvées à la réactivation.", "The data will return when reactivated.")}
              </p>
            )}
            <div className="mt-4 flex justify-end gap-2">
              <button type="button" className="btn-secondary" onClick={() => setConfirm(false)} autoFocus>
                {T("Annuler", "Cancel")}
              </button>
              {requiredBy.length === 0 && (
                <button type="button" className="btn-primary bg-danger" disabled={busy} onClick={() => run(false)}>
                  {T("Désactiver", "Switch off")}
                </button>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
