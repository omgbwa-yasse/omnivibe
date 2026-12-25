import type { Metadata } from "next";

import { AddonButton } from "@/components/addon-button";
import { type SignRequest, SignatureRequests, SignerFields } from "@/components/signature-requests";
import { ApiErrorState, ControlPanel } from "@/components/ui";
import { request } from "@/lib/api";

export const metadata: Metadata = { title: "Signature de la réponse" };

type Data = { id: string; number: string; subject: string; direction: string; requests: SignRequest[] };

/** Add-on correspondence_sign: an outgoing mail signed electronically before it is sent. */
export default async function MailSignPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  let d: Data;
  try {
    d = await request<Data>("GET", `/correspondence_sign/mails/${id}`);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const page = `/mail/${id}/sign`;
  return (
    <>
      <ControlPanel
        crumbs={[
          { label: "Courrier", href: "/mail" },
          { label: d.number, href: `/mail/${id}` },
          { label: "Signature" },
        ]}
      />
      <div className="mx-auto flex w-full max-w-3xl flex-col gap-4 p-4">
        <h1 className="text-xl font-semibold">Signature électronique — {d.subject}</h1>
        <p className="text-sm text-muted">
          La réponse est mise en page sur le papier à en-tête, puis envoyée au signataire. Une fois signée, le courrier
          est marqué « copie numérique » et le certificat est classé à côté de son archive.
        </p>
        <section className="card flex flex-col gap-3 p-4">
          <AddonButton
            path={`/correspondence_sign/mails/${id}`}
            page={page}
            label="Envoyer à la signature"
            ok="Demande envoyée."
            primary
          >
            <SignerFields />
          </AddonButton>
          <SignatureRequests rows={d.requests} />
        </section>
      </div>
    </>
  );
}
