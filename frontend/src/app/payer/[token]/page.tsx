import type { Metadata } from "next";

import { PayForm } from "./pay-form";
import { readPayment } from "./actions";

export const metadata: Metadata = { title: "Paiement", robots: { index: false, follow: false } };

/** Add-on payments_mobile_money — the page a customer opens from a payment link (no Omni account needed). */
export default async function PayPage({ params }: { params: Promise<{ token: string }> }) {
  const { token } = await params;
  const r = await readPayment(token);
  return (
    <main className="mx-auto flex min-h-dvh max-w-md flex-col justify-center gap-5 p-5">
      {!r.ok ? (
        <p role="alert" className="card p-6 text-center">
          {r.error}
        </p>
      ) : (
        <section className="card flex flex-col gap-5 p-6" aria-labelledby="pay-title">
          <header>
            <p className="text-sm text-muted">{r.data.entity}</p>
            <h1 id="pay-title" className="text-lg font-medium">
              {r.data.label || `Paiement ${r.data.number}`}
            </h1>
            <p className="mt-2 text-3xl font-semibold tabular-nums">
              {new Intl.NumberFormat("fr-FR", {
                style: "currency",
                currency: r.data.currency || "XAF",
                maximumFractionDigits: 0,
              }).format(Number(r.data.amount))}
            </p>
            {r.data.number && <p className="text-xs text-muted">Référence {r.data.number}</p>}
          </header>
          <PayForm token={token} initial={r.data} />
          <p className="text-xs text-muted">
            Paiement par {r.data.provider}. Valable jusqu&apos;au{" "}
            {new Date(r.data.expires_at).toLocaleString("fr-FR", { dateStyle: "short", timeStyle: "short" })}.
          </p>
        </section>
      )}
    </main>
  );
}
