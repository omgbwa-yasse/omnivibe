import { Smartphone } from "lucide-react";

import { SubmitForm } from "@/components/submit-form";
import { modulesFor, request } from "@/lib/api";

import { AddonButton } from "@/components/addon-button";

import { CopyLink } from "./copy-link";
import { createPayLink } from "./mobile-money-actions";

type Link = {
  token: string;
  status: string;
  status_label: string;
  url: string;
  phone: string;
  expires_at: string;
  message: string;
};

/** Add-on payments_mobile_money — the payment's mobile money link and the customer's attempts. */
export async function MobileMoneyPanel({
  entityId,
  payment,
}: {
  entityId: number;
  payment: { id: number; status: string; direction: string };
}) {
  const mods = await modulesFor(entityId).catch(() => []);
  const enabled = (name: string) => mods.some((m) => m.name === name && m.enabled !== false);
  if (!enabled("payments_mobile_money")) return null;
  const sending = enabled("payments_links")
    ? await request<{ channel: string; to: Record<string, string>; sms_available: boolean }>(
        "GET",
        `/payments_links/payments/${payment.id}/send`,
      ).catch(() => null)
    : null;
  const links = await request<Link[]>("GET", `/payments_mobile_money/links?payment=${payment.id}`).catch(() => []);
  const live = links.find((l) => l.status === "waiting" || l.status === "sent");
  const canAsk = payment.status === "pending" && payment.direction === "in";
  if (!canAsk && links.length === 0) return null;
  return (
    <section className="card p-4" aria-labelledby="momo">
      <h2 id="momo" className="mb-2 flex items-center gap-2 font-medium">
        <Smartphone className="size-4" aria-hidden /> Paiement mobile
      </h2>
      {live ? (
        <div className="flex flex-col gap-2 text-sm">
          <p>
            Envoyez ce lien au client (SMS, WhatsApp, e-mail) : il paie avec MTN MoMo, Orange Money ou Wave, et le
            paiement se confirme tout seul.
          </p>
          <CopyLink url={live.url} />
          {sending && <SendLink paymentId={payment.id} sending={sending} />}
          <p className="text-muted">
            {live.status_label}
            {live.phone ? ` · ${live.phone}` : ""} · valable jusqu&apos;au{" "}
            {new Date(live.expires_at).toLocaleString("fr-FR", { dateStyle: "short", timeStyle: "short" })}
          </p>
        </div>
      ) : (
        canAsk && (
          <div className="flex flex-col gap-2">
            <SubmitForm action={createPayLink} label="Créer un lien de paiement" confirm={false}>
              <input type="hidden" name="payment" value={payment.id} />
            </SubmitForm>
            {sending && <SendLink paymentId={payment.id} sending={sending} />}
          </div>
        )
      )}
      {links.filter((l) => l !== live).length > 0 && (
        <ul className="mt-3 divide-y divide-line text-sm">
          {links
            .filter((l) => l !== live)
            .map((l) => (
              <li key={l.token} className="py-1.5">
                {l.status_label}
                {l.phone ? ` · ${l.phone}` : ""}
                {l.message && !l.message.startsWith("demo:") && !l.message.startsWith("http") ? ` — ${l.message}` : ""}
              </li>
            ))}
        </ul>
      )}
    </section>
  );
}

/** Add-on payments_links — send the link by SMS, WhatsApp or email (the contact's number or address by default). */
function SendLink({
  paymentId,
  sending,
}: {
  paymentId: number;
  sending: { channel: string; to: Record<string, string>; sms_available: boolean };
}) {
  const channels = sending.sms_available ? ["sms", "whatsapp", "email"] : ["email"];
  const first = channels.includes(sending.channel) ? sending.channel : channels[0];
  return (
    <AddonButton
      path={`/payments_links/payments/${paymentId}/send`}
      page={`/payments/${paymentId}`}
      label="Envoyer"
      ok="Lien envoyé."
    >
      <label className="sr-only" htmlFor={`ch-${paymentId}`}>
        Canal
      </label>
      <select id={`ch-${paymentId}`} name="channel" defaultValue={first} className="input w-auto">
        {channels.map((c) => (
          <option key={c} value={c}>
            {c === "sms" ? "SMS" : c === "whatsapp" ? "WhatsApp" : "E-mail"}
          </option>
        ))}
      </select>
      <label className="sr-only" htmlFor={`to-${paymentId}`}>
        Destinataire
      </label>
      <input
        id={`to-${paymentId}`}
        name="to"
        placeholder={[sending.to.sms, sending.to.email].filter(Boolean).join(" / ") || "Numéro ou e-mail"}
        title="Vide : le numéro ou l'e-mail de la fiche du client"
        className="input w-44"
      />
    </AddonButton>
  );
}
