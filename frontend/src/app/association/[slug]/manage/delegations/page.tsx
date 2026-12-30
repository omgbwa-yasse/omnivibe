import type { Metadata } from "next";
import { notFound, redirect } from "next/navigation";

import { AssociationManageShell } from "@/components/association-manage-shell";
import { ConfirmButton } from "@/components/confirm-button";
import { DialogSlot } from "@/components/dialog-slot";
import { ApiErrorState, Badge, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import {
  areaLabel,
  associationIdOf,
  delegations,
  manageSchema,
  type Delegations,
  type ManageSchema,
} from "@/lib/association-manage";
import { ApiForbiddenError } from "@/lib/outlet";

import { revokeDelegation } from "./actions";
import { DelegateForm } from "./delegate-form";

export async function generateMetadata(): Promise<Metadata> {
  const { locale } = await getT();
  return { title: locale === "en" ? "Delegations" : "Délégations" };
}

/** A manager lends some of his rights to other members, and takes them back. */
export default async function DelegationsPage({ params }: { params: Promise<{ slug: string }> }) {
  const { slug } = await params;
  const id = associationIdOf(slug);
  if (!id) notFound();
  const { locale } = await getT();
  const en = locale === "en";
  let s: ManageSchema, d: Delegations;
  try {
    [s, d] = await Promise.all([manageSchema(id), delegations(id)]);
  } catch (error) {
    if (error instanceof ApiForbiddenError) redirect(`/association/${slug}`);
    return <ApiErrorState error={error} />;
  }
  return (
    <AssociationManageShell
      schema={s}
      slug={slug}
      area="delegations"
      en={en}
      crumb={[{ label: en ? "Delegations" : "Délégations" }]}
    >
      <div className="flex flex-wrap items-center justify-between gap-3">
        <p className="max-w-2xl text-sm text-muted">
          {en
            ? "Give a member the right to manage part of the association. They cannot pass it on, and it stops if you lose it."
            : "Donnez à un adhérent le droit de gérer une partie de l’association. Il ne peut pas le transmettre, et ce droit s’arrête si vous perdez le vôtre."}
        </p>
        {d.members.length > 0 && (
          <DialogSlot label={en ? "Delegate a right" : "Déléguer un droit"}>
            <DelegateForm
              association={id}
              members={d.members}
              areas={d.areas.map((a) => ({ value: a, label: areaLabel(a, en) }))}
              en={en}
            />
          </DialogSlot>
        )}
      </div>
      {d.data.length === 0 ? (
        <EmptyState
          title={en ? "No delegation" : "Aucune délégation"}
          hint={
            d.members.length
              ? undefined
              : en
                ? "No other member has an active portal account. Ask the administrator to create one."
                : "Aucun autre adhérent n’a de compte actif sur le portail. Demandez à l’administrateur d’en créer un."
          }
        />
      ) : (
        <div className="card overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="text-muted">
              <tr>
                {(en
                  ? ["Member", "Manages", "Given by", "Until", ""]
                  : ["Adhérent", "Gère", "Délégué par", "Jusqu’au", ""]
                ).map((h, i) => (
                  <th key={i} scope="col" className="p-2 text-start font-medium">
                    {h}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {d.data.map((x) => (
                <tr key={x.id} className="border-t border-line">
                  <td className="p-2 font-medium">{x.member}</td>
                  <td className="p-2">
                    {areaLabel(x.area, en)} {!x.effective && <Badge tone="warning">{en ? "Inactive" : "Inactif"}</Badge>}
                  </td>
                  <td className="p-2">{x.grantor}</td>
                  <td className="p-2">
                    {x.valid_until
                      ? new Date(`${x.valid_until}T00:00:00`).toLocaleDateString(en ? "en-GB" : "fr-FR")
                      : "—"}
                  </td>
                  <td className="p-2 text-end">
                    {x.can_revoke && (
                      <form action={revokeDelegation}>
                        <input type="hidden" name="association" value={id} />
                        <input type="hidden" name="id" value={x.id} />
                        <ConfirmButton className="btn-secondary text-danger">{en ? "Remove" : "Retirer"}</ConfirmButton>
                      </form>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </AssociationManageShell>
  );
}
