import type { Metadata } from "next";
import { FileCheck2, FileText } from "lucide-react";

import { readSign } from "./actions";
import { SignForm } from "./sign-form";

export const metadata: Metadata = { title: "Signature", robots: { index: false, follow: false } };

/** Add-on documents_sign — the page a signer opens from the link received (no Omni account needed). */
export default async function SignPage({ params }: { params: Promise<{ token: string }> }) {
  const { token } = await params;
  const r = await readSign(token);
  if (!r.ok) {
    return (
      <main className="mx-auto flex min-h-dvh max-w-md items-center p-5">
        <p role="alert" className="card w-full p-6 text-center">
          {r.error}
        </p>
      </main>
    );
  }
  const d = r.data;
  const until = new Date(d.expires_at).toLocaleDateString("fr-FR", { dateStyle: "long" });
  return (
    <main className="mx-auto grid min-h-dvh max-w-6xl gap-4 p-4 lg:grid-cols-[1.4fr_1fr]">
      <section className="card flex min-h-[60vh] flex-col overflow-hidden" aria-label="Document à signer">
        <div className="flex items-center justify-between gap-2 border-b border-line p-3 text-sm">
          <span className="flex items-center gap-2 font-medium">
            <FileText className="size-4" aria-hidden /> {d.title}
          </span>
          <a href={`/signer/${token}/file/original?download=1`} className="text-brand hover:underline">
            Télécharger
          </a>
        </div>
        <iframe src={`/signer/${token}/file/original`} title={d.title} className="min-h-[70vh] w-full flex-1" />
      </section>
      <section className="card flex flex-col gap-4 p-5" aria-labelledby="sign-title">
        <header>
          <p className="text-sm text-muted">{d.entity}</p>
          <h1 id="sign-title" className="text-lg font-semibold">
            {d.title}
          </h1>
          {d.message && <p className="mt-2 text-sm">{d.message}</p>}
          <p className="mt-2 text-xs text-muted">À signer avant le {until}.</p>
        </header>
        <SignForm token={token} initial={d} />
        {d.done && (
          <a href={`/signer/${token}/file/certificate?download=1`} className="btn-secondary w-fit">
            <FileCheck2 className="size-4" aria-hidden /> Certificat de signature
          </a>
        )}
        <div>
          <h2 className="mb-1 text-sm font-medium">Signataires</h2>
          <ul className="text-sm">
            {d.signers.map((s) => (
              <li key={s.order} className="flex justify-between gap-2 py-0.5">
                <span>{s.name}</span>
                <span className="text-muted">{s.status_label}</span>
              </li>
            ))}
          </ul>
        </div>
        <p className="break-all text-xs text-muted">Empreinte du document (SHA-256) : {d.sha256}</p>
      </section>
    </main>
  );
}
