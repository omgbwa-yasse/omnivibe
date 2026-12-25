import type { Metadata } from "next";
import Link from "next/link";

import { Badge } from "@/components/badge";
import { ApiErrorState, ControlPanel, EmptyState } from "@/components/ui";
import { NoEntity, currentEntity } from "@/lib/entity";

import { signRequests, type SignRequest } from "./actions";
import { NewSignRequest } from "./new-form";
import { signTone } from "./tone";

export const metadata: Metadata = { title: "Signatures électroniques" };

/** Add-on documents_sign — documents sent for signature, and a form to send a new one. */
export default async function SignaturesPage() {
  let entityId: number;
  let rows: SignRequest[];
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    entityId = entity.id;
    rows = await signRequests(entity.id);
  } catch (error) {
    return <ApiErrorState error={error instanceof NoEntity ? "Aucune entité" : error} />;
  }
  const day = new Intl.DateTimeFormat("fr-FR", { dateStyle: "medium" });
  return (
    <>
      <ControlPanel crumbs={[{ label: "Documents", href: "/documents" }, { label: "Signatures électroniques" }]} />
      <div className="grid gap-6 p-4 lg:grid-cols-[1fr_1.3fr]">
        <section className="card p-4" aria-labelledby="new-sign">
          <h2 id="new-sign" className="mb-3 text-lg font-semibold">
            Envoyer un document à signer
          </h2>
          <NewSignRequest entityId={entityId} />
        </section>
        <section aria-labelledby="list-sign">
          <h2 id="list-sign" className="mb-3 text-lg font-semibold">
            Documents envoyés
          </h2>
          {rows.length === 0 ? (
            <EmptyState title="Aucun document envoyé pour signature." />
          ) : (
            <ul className="divide-y divide-line rounded border border-line bg-surface">
              {rows.map((r) => {
                const done = r.signers.filter((s) => s.status === "signed").length;
                return (
                  <li key={r.id}>
                    <Link
                      href={`/documents/signatures/${r.id}`}
                      className="flex flex-wrap items-center gap-3 px-4 py-3 hover:bg-canvas"
                    >
                      <span className="min-w-0 flex-1 font-medium">{r.title}</span>
                      <span className="text-sm text-muted tabular-nums">
                        {done}/{r.signers.length} signé{done > 1 ? "s" : ""}
                      </span>
                      <Badge tone={signTone(r.status)}>{r.status_label}</Badge>
                      <time className="text-sm text-muted" dateTime={r.created_at}>
                        {day.format(new Date(r.created_at))}
                      </time>
                    </Link>
                  </li>
                );
              })}
            </ul>
          )}
        </section>
      </div>
    </>
  );
}
