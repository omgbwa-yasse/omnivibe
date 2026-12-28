import type { Metadata } from "next";
import { notFound } from "next/navigation";

import { API_URL } from "@/lib/api";

export const metadata: Metadata = { title: "Tableau de bord partagé", robots: { index: false } };

type Widget = {
  label: string;
  status: string;
  value: number | string | null;
  unit?: string;
  previous?: number | string | null;
  series?: [string, number | string | null][];
};

const fmt = (v: unknown, unit?: string) =>
  v === null || v === undefined
    ? "—"
    : `${Number(v).toLocaleString("fr-FR", { maximumFractionDigits: 2 })}${unit === "%" ? " %" : ""}`;

/** Add-on dashboards_share: public read-only view of a shared dashboard. */
export default async function SharedDashboard({ params }: { params: Promise<{ token: string }> }) {
  const { token } = await params;
  if (!/^[\w-]{20,80}$/.test(token)) notFound();
  const res = await fetch(`${API_URL}/dashboards_share/public/${token}`, { cache: "no-store" });
  if (!res.ok)
    return (
      <main className="mx-auto max-w-xl p-8 text-center">
        <h1 className="text-xl font-semibold">Lien expiré ou révoqué</h1>
        <p className="text-muted">Demandez un nouveau lien à la personne qui vous l&apos;a envoyé.</p>
      </main>
    );
  const d = (await res.json()) as {
    name: string;
    entity: string;
    generated_at: string;
    expires_at: string;
    widgets: Widget[];
  };
  return (
    <main className="mx-auto flex w-full max-w-5xl flex-col gap-4 p-6">
      <header>
        <p className="text-sm text-muted">{d.entity}</p>
        <h1 className="text-2xl font-semibold">{d.name}</h1>
        <p className="text-xs text-muted">
          Chiffres du {new Date(d.generated_at).toLocaleString("fr-FR")} · lecture seule · lien valable jusqu&apos;au{" "}
          {new Date(d.expires_at).toLocaleDateString("fr-FR")}
        </p>
      </header>
      {d.widgets.length === 0 && <p className="text-muted">Ce tableau de bord ne contient encore aucun indicateur.</p>}
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
        {d.widgets.map((w, i) => (
          <section key={i} className="card flex flex-col gap-1 p-4">
            <h2 className="text-sm text-muted">{w.label}</h2>
            <p className="text-2xl font-semibold">{w.status === "ok" ? fmt(w.value, w.unit) : "—"}</p>
            {w.previous !== null && w.previous !== undefined && (
              <p className="text-xs text-muted">Avant : {fmt(w.previous, w.unit)}</p>
            )}
            {(w.series ?? []).slice(0, 8).map(([label, v]) => (
              <p key={label} className="flex justify-between text-xs">
                <span>{label}</span>
                <span>{fmt(v, w.unit)}</span>
              </p>
            ))}
          </section>
        ))}
      </div>
    </main>
  );
}
