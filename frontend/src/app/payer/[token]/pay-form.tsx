"use client";

import { useEffect, useState } from "react";
import { CircleCheck, CircleX, CreditCard, LoaderCircle, Smartphone } from "lucide-react";

import { cardDemoAnswer, demoAnswer, readPayment, startCard, startPayment, type PublicPayment } from "./actions";

const OPERATORS: Record<string, string> = { mtn: "MTN MoMo", orange: "Orange Money", wave: "Wave" };

export function PayForm({ token, initial }: { token: string; initial: PublicPayment }) {
  const [p, setP] = useState(initial);
  const [phone, setPhone] = useState("");
  const [operator, setOperator] = useState(initial.operators[0] ?? "");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  // While the customer validates on their phone, read the answer every 4 s.
  useEffect(() => {
    if (p.status !== "sent") return;
    const id = setInterval(async () => {
      const r = await readPayment(token);
      if (r.ok) setP(r.data);
    }, 4000);
    return () => clearInterval(id);
  }, [p.status, token]);

  async function run(call: Promise<{ ok: boolean; data?: PublicPayment; error?: string }>) {
    setBusy(true);
    const r = await call;
    setBusy(false);
    if (r.ok && r.data) {
      setP(r.data);
      setError("");
      if (r.data.status === "sent" && /^https:\/\//.test(r.data.message)) window.location.href = r.data.message;
      const card = r.data.card;
      if (card?.status === "pending" && card.redirect_url && /^https:\/\//.test(card.redirect_url)) {
        window.location.href = card.redirect_url;
      }
    } else setError(r.error ?? "Paiement impossible.");
  }

  if (p.status === "successful") {
    return (
      <div role="status" className="flex flex-col gap-3 rounded-md bg-success/10 p-4 text-success-text">
        <p className="flex items-center gap-2">
          <CircleCheck className="size-5" aria-hidden /> Paiement reçu, merci.
          {!p.return_url && " Vous pouvez fermer cette page."}
        </p>
        {p.return_url && (
          <a href={p.return_url} className="btn-primary w-fit">
            {p.return_url.startsWith("/booking/") ? "Voir ma commande" : "Retour à mon espace"}
          </a>
        )}
      </div>
    );
  }
  if (p.status === "expired") {
    return <p className="rounded-md bg-canvas p-4">Ce lien a expiré. Demandez un nouveau lien à {p.entity}.</p>;
  }
  if (p.status === "sent") {
    return (
      <div className="flex flex-col gap-3">
        <p role="status" className="flex items-center gap-2 rounded-md bg-info/10 p-4">
          <LoaderCircle className="size-5 animate-spin" aria-hidden />
          Validez le paiement sur votre téléphone (numéro se terminant par {p.phone}). Cette page se met à jour toute
          seule.
        </p>
        {p.demo && (
          <div className="rounded-md border border-dashed p-3 text-sm">
            <p className="mb-2 text-muted">Démonstration : aucun argent ne circule. Jouez le rôle du téléphone :</p>
            <div className="flex gap-2">
              <button
                type="button"
                className="btn-primary"
                disabled={busy}
                onClick={() => run(demoAnswer(token, true))}
              >
                Valider
              </button>
              <button
                type="button"
                className="btn-secondary"
                disabled={busy}
                onClick={() => run(demoAnswer(token, false))}
              >
                Refuser
              </button>
            </div>
          </div>
        )}
      </div>
    );
  }
  const card = p.card;
  if (card?.enabled && card.demo && card.status === "pending") {
    return (
      <div className="flex flex-col gap-3 rounded-md border border-dashed p-4 text-sm">
        <p className="flex items-center gap-2 font-medium">
          <CreditCard className="size-5" aria-hidden /> Page de paiement par carte (démonstration)
        </p>
        <p className="text-muted">Aucun argent ne circule. Jouez le rôle de la banque :</p>
        <div className="flex gap-2">
          <button
            type="button"
            className="btn-primary"
            disabled={busy}
            onClick={() => run(cardDemoAnswer(token, true))}
          >
            Carte acceptée
          </button>
          <button
            type="button"
            className="btn-secondary"
            disabled={busy}
            onClick={() => run(cardDemoAnswer(token, false))}
          >
            Carte refusée
          </button>
        </div>
      </div>
    );
  }
  return (
    <form
      className="flex flex-col gap-4"
      onSubmit={(e) => {
        e.preventDefault();
        void run(startPayment(token, phone, operator));
      }}
    >
      {p.status === "failed" && (
        <p role="alert" className="flex items-center gap-2 rounded-md bg-danger/10 p-3 text-sm text-danger-text">
          <CircleX className="size-4" aria-hidden /> {p.message || "Le paiement n'a pas abouti."} Vous pouvez réessayer.
        </p>
      )}
      <fieldset className="flex flex-col gap-2">
        <legend className="mb-1 text-sm font-medium">Payer avec</legend>
        <div className="grid grid-cols-3 gap-2">
          {p.operators.map((o) => (
            <label
              key={o}
              className={`flex cursor-pointer items-center justify-center rounded-md border p-3 text-sm font-medium ${operator === o ? "border-brand bg-brand/10" : ""}`}
            >
              <input
                type="radio"
                name="operator"
                value={o}
                checked={operator === o}
                onChange={() => setOperator(o)}
                className="sr-only"
              />
              {OPERATORS[o] ?? o}
            </label>
          ))}
        </div>
      </fieldset>
      <label className="flex flex-col gap-1 text-sm font-medium">
        Numéro de téléphone (avec l&apos;indicatif)
        <input
          type="tel"
          inputMode="tel"
          autoComplete="tel"
          required
          value={phone}
          onChange={(e) => setPhone(e.target.value)}
          placeholder="237 6XX XX XX XX"
          className="input text-base"
        />
      </label>
      {error && (
        <p role="alert" className="text-sm text-danger-text">
          {error}
        </p>
      )}
      <button type="submit" className="btn-primary h-11 justify-center text-base" disabled={busy || !phone}>
        <Smartphone className="size-5" aria-hidden /> Payer
      </button>
      {card?.enabled && (
        <>
          {card.status === "failed" && (
            <p role="alert" className="text-sm text-danger-text">
              {card.message || "Le paiement par carte n'a pas abouti."}
            </p>
          )}
          <p className="text-center text-sm text-muted">ou</p>
          <button
            type="button"
            className="btn-secondary h-11 justify-center text-base"
            disabled={busy}
            onClick={() => run(startCard(token))}
          >
            <CreditCard className="size-5" aria-hidden /> Payer par carte bancaire
          </button>
          <p className="text-center text-xs text-muted">
            Paiement sécurisé chez {card.provider} : Omni ne voit jamais le numéro de votre carte.
          </p>
        </>
      )}
    </form>
  );
}
