import { Download, ShieldCheck } from "lucide-react";

import { AddonButton } from "@/components/addon-button";
import { Badge } from "@/components/badge";
import { request } from "@/lib/api";

type Qualified = {
  enabled: boolean;
  can_send: boolean;
  provider: string;
  envelope: null | {
    status: "sent" | "signed" | "declined" | "expired" | "error";
    status_label: string;
    ref: string;
    provider: string;
    message: string;
    sent_at: string;
    signed_at: string | null;
    has_pdf: boolean;
  };
  timestamp: null | { sha256: string; date_utc: string; serial: string; provider: string; tsa: string; demo: boolean };
};

const TONE = { sent: "info", signed: "success", declined: "danger", expired: "neutral", error: "danger" } as const;

/** Add-on documents_sign_qualified: RFC 3161 timestamp of the proof, and the qualified signature circuit. */
export async function QualifiedPanel({ id }: { id: string }) {
  let q: Qualified;
  try {
    q = await request("GET", `/documents_sign_qualified/requests/${id}`);
  } catch {
    return null; // add-on not installed
  }
  if (!q.enabled) return null;
  const when = new Intl.DateTimeFormat("fr-FR", { dateStyle: "medium", timeStyle: "medium" });
  const page = `/documents/signatures/${id}`;
  const base = `/documents_sign_qualified/requests/${id}`;
  const e = q.envelope;
  return (
    <section className="card flex flex-col gap-3 p-4">
      <h2 className="flex items-center gap-2 font-medium">
        <ShieldCheck size={18} aria-hidden /> Signature qualifiée et horodatage
      </h2>
      {q.timestamp && (
        <div className="text-sm">
          <p>
            Dossier de preuve horodaté le {when.format(new Date(q.timestamp.date_utc))} (jeton n° {q.timestamp.serial}
            {q.timestamp.tsa
              ? `, ${
                  q.timestamp.tsa
                    .split(",")
                    .find((x) => x.startsWith("CN="))
                    ?.slice(3) ?? ""
                }`
              : ""}
            ).
          </p>
          {q.timestamp.demo && <p className="text-muted">Horodatage de démonstration, sans valeur probante.</p>}
          <p className="break-all font-mono text-xs text-muted">Empreinte : {q.timestamp.sha256}</p>
        </div>
      )}
      {!e && q.can_send && (
        <>
          <p className="text-sm text-muted">
            Plutôt qu&apos;une signature simple, faites signer ce document chez un prestataire de signature qualifiée (
            {q.provider === "demo" ? "démonstration" : q.provider}). Les liens de signature simple seront désactivés.
          </p>
          <AddonButton
            path={`${base}/send`}
            page={page}
            label="Envoyer en signature qualifiée"
            ok="Envoyé au prestataire."
          />
        </>
      )}
      {e && (
        <div className="flex flex-col gap-2 text-sm">
          <div className="flex flex-wrap items-center gap-2">
            <span>Enveloppe {e.ref}</span>
            <Badge tone={TONE[e.status]}>{e.status_label}</Badge>
          </div>
          <p className="text-muted">
            Envoyée le {when.format(new Date(e.sent_at))}
            {e.signed_at && ` · signée le ${when.format(new Date(e.signed_at))}`}
          </p>
          {e.message && <p>{e.message}</p>}
          {e.status === "sent" && (
            <div className="flex flex-wrap gap-2">
              <AddonButton path={`${base}/refresh`} page={page} label="Actualiser" ok="État relu." />
              {e.provider === "demo" && (
                <>
                  <AddonButton path={`${base}/demo`} page={page} fields={{ answer: "ok" }} label="Simuler : signé" />
                  <AddonButton path={`${base}/demo`} page={page} fields={{ answer: "ko" }} label="Simuler : refusé" />
                </>
              )}
            </div>
          )}
          {e.has_pdf && (
            <a href={`${page}/file/qualified`} download className="btn-primary inline-flex w-fit items-center gap-2">
              <Download size={16} aria-hidden /> PDF signé (qualifié)
            </a>
          )}
        </div>
      )}
    </section>
  );
}
