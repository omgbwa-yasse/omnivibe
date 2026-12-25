import type { Metadata } from "next";
import { Ban, Download, FileCheck2, FileText, Send } from "lucide-react";

import { Badge } from "@/components/badge";
import { ConfirmButton } from "@/components/confirm-button";
import { ApiErrorState, ControlPanel } from "@/components/ui";

import { CopyLink } from "../../../payments/[id]/copy-link";
import { signAction, signRequest, type SignRequest } from "../actions";
import { signTone } from "../tone";
import { QualifiedPanel } from "./qualified-panel";

export const metadata: Metadata = { title: "Signature électronique" };

/** Add-on documents_sign — one request: signers, their links, the proof once everybody signed. */
export default async function SignRequestPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  let r: SignRequest;
  try {
    r = await signRequest(id);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const when = new Intl.DateTimeFormat("fr-FR", { dateStyle: "medium", timeStyle: "short" });
  const file = (which: string, dl = false) => `/documents/signatures/${r.id}/file/${which}${dl ? "?download=1" : ""}`;
  const pending = r.status === "pending";
  return (
    <>
      <ControlPanel
        crumbs={[
          { label: "Documents", href: "/documents" },
          { label: "Signatures électroniques", href: "/documents/signatures" },
          { label: r.title },
        ]}
        actions={
          pending && (
            <div className="flex gap-2">
              <form action={signAction}>
                <input type="hidden" name="id" value={r.id} />
                <input type="hidden" name="action" value="remind" />
                <ConfirmButton className="btn-secondary">
                  <Send className="size-4" aria-hidden /> Relancer
                </ConfirmButton>
              </form>
              <form action={signAction}>
                <input type="hidden" name="id" value={r.id} />
                <input type="hidden" name="action" value="cancel" />
                <ConfirmButton className="btn-secondary" confirm="Annuler cette demande de signature ?">
                  <Ban className="size-4" aria-hidden /> Annuler
                </ConfirmButton>
              </form>
            </div>
          )
        }
      />
      <div className="mx-auto flex max-w-4xl flex-col gap-4 p-4">
        <section className="card flex flex-col gap-2 p-4">
          <div className="flex flex-wrap items-center gap-3">
            <h1 className="flex-1 text-lg font-semibold">{r.title}</h1>
            <Badge tone={signTone(r.status)}>{r.status_label}</Badge>
          </div>
          {r.message && <p className="text-sm">{r.message}</p>}
          <p className="text-sm text-muted">
            Envoyé le {when.format(new Date(r.created_at))}
            {r.created_by && ` par ${r.created_by}`} · à signer avant le {when.format(new Date(r.expires_at))}
            {r.completed_at && ` · signé entièrement le ${when.format(new Date(r.completed_at))}`}
          </p>
          <p className="break-all font-mono text-xs text-muted">Empreinte SHA-256 : {r.original_sha256}</p>
          <div className="mt-2 flex flex-wrap gap-2">
            <a href={file("original")} data-viewer data-file-name={r.original_name} className="btn-secondary">
              <FileText className="size-4" aria-hidden /> {r.original_name}
            </a>
            {r.has_certificate && (
              <>
                <a
                  href={file("certificate")}
                  data-viewer
                  data-file-name="certificat-de-signature.pdf"
                  className="btn-secondary"
                >
                  <FileCheck2 className="size-4" aria-hidden /> Certificat de signature
                </a>
                <a href={file("proof", true)} download className="btn-primary">
                  <Download className="size-4" aria-hidden /> Dossier de preuve (.zip)
                </a>
              </>
            )}
          </div>
        </section>
        <section className="card p-4" aria-labelledby="signers">
          <h2 id="signers" className="mb-3 font-semibold">
            Signataires
          </h2>
          <ul className="flex flex-col divide-y divide-line">
            {r.signers.map((s) => (
              <li key={s.id} className="flex flex-col gap-2 py-3">
                <div className="flex flex-wrap items-center gap-3">
                  <span className="font-medium">
                    {s.order}. {s.name}
                  </span>
                  <span className="text-sm text-muted">{s.email || s.phone}</span>
                  <span className="flex-1" />
                  <Badge tone={signTone(s.status)}>{s.status_label}</Badge>
                </div>
                <p className="text-sm text-muted">
                  {s.signed_at
                    ? `${s.status === "signed" ? "Signé" : "Refusé"} le ${when.format(new Date(s.signed_at))} · IP ${s.ip}`
                    : s.viewed_at
                      ? `Document ouvert le ${when.format(new Date(s.viewed_at))}`
                      : "Pas encore ouvert"}
                </p>
                {s.declined_reason && <p className="text-sm text-red-700">Motif : {s.declined_reason}</p>}
                {s.evidence_sha256 && (
                  <p className="break-all font-mono text-xs text-muted">Preuve : {s.evidence_sha256}</p>
                )}
                {pending && s.url && <CopyLink url={s.url} label={`Lien de signature de ${s.name}`} />}
              </li>
            ))}
          </ul>
        </section>
        <QualifiedPanel id={r.id} />
      </div>
    </>
  );
}
