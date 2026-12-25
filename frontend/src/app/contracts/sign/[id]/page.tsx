import type { Metadata } from "next";

import { AddonButton } from "@/components/addon-button";
import { type SignRequest, SignatureRequests, SignerFields } from "@/components/signature-requests";
import { ApiErrorState, ControlPanel } from "@/components/ui";
import { request } from "@/lib/api";

export const metadata: Metadata = { title: "Signature du contrat" };

type Data = {
  id: number;
  title: string;
  state: string;
  party: string;
  signed_on: string | null;
  amendments: { id: number; date: string; description: string }[];
  contract: SignRequest[];
  amendment_requests: Record<string, SignRequest[]>;
};

/** Add-on contracts_sign: send a contract (or an amendment) to electronic signature. */
export default async function ContractSignPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  let d: Data;
  try {
    d = await request<Data>("GET", `/contracts_sign/contracts/${id}`);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const page = `/contracts/sign/${id}`;
  return (
    <>
      <ControlPanel
        crumbs={[
          { label: "Contrats", href: "/apps/contracts/contracts" },
          { label: d.title, href: `/apps/contracts/contracts/${id}` },
          { label: "Signature" },
        ]}
      />
      <div className="mx-auto flex w-full max-w-3xl flex-col gap-4 p-4">
        <h1 className="text-xl font-semibold">Signature électronique — {d.title}</h1>
        <p className="text-sm text-muted">
          Client : {d.party}. Une fois signé par tous, le contrat en brouillon devient actif.
          {d.signed_on && ` Signé le ${d.signed_on}.`}
        </p>
        <section className="card flex flex-col gap-3 p-4">
          <h2 className="font-semibold">Envoyer le contrat à la signature</h2>
          <AddonButton
            path={`/contracts_sign/contracts/${id}`}
            page={page}
            label="Envoyer"
            ok="Demande envoyée."
            primary
          >
            <SignerFields />
          </AddonButton>
          <SignatureRequests rows={d.contract} />
        </section>
        {d.amendments.length > 0 && (
          <section className="card flex flex-col gap-3 p-4">
            <h2 className="font-semibold">Avenants</h2>
            {d.amendments.map((a) => (
              <div key={a.id} className="flex flex-col gap-2 border-t border-border pt-2">
                <p className="text-sm">
                  Avenant du {a.date} : {a.description}
                </p>
                <AddonButton
                  path={`/contracts_sign/contracts/${id}`}
                  page={page}
                  label="Faire signer l'avenant"
                  ok="Demande envoyée."
                  fields={{ amendment_id: a.id }}
                />
                <SignatureRequests rows={d.amendment_requests[String(a.id)] ?? []} />
              </div>
            ))}
          </section>
        )}
      </div>
    </>
  );
}
