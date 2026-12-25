import type { Metadata } from "next";

import { ApiErrorState, ControlPanel } from "@/components/ui";
import { getT } from "@/i18n/server";
import {
  Contact,
  Mail,
  Unit,
  allRows,
  findRow,
  mailCircuits,
  type ContactRow,
  type MailCircuitRow,
  type EntityRow,
  type MailRow,
  type UnitRow,
} from "@/lib/api";
import { currentEntity } from "@/lib/entity";
import { today } from "@/lib/labels";

import { MailForm } from "./mail-form";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("mail.register") };
}

/** A01 / A02 (register) and A07 (answer, with ?reply_to=<id>). */
export default async function NewMailPage({
  searchParams,
}: {
  searchParams: Promise<{ reply_to?: string; correspondent?: string }>;
}) {
  const { reply_to, correspondent } = await searchParams;
  const { t } = await getT();
  let entity: EntityRow | null;
  let original: MailRow | null = null;
  let contacts: ContactRow[] = [];
  let units: UnitRow[] = [];
  let circuits: MailCircuitRow[] = [];
  try {
    entity = await currentEntity();
    if (entity) {
      original = reply_to ? await findRow<MailRow>(Mail, reply_to) : null;
      if (!original) {
        [contacts, units, circuits] = await Promise.all([
          allRows<ContactRow>(Contact.where("entity", "=", entity.id).orderBy("name", "asc")),
          allRows<UnitRow>(Unit.where("entity", "=", entity.id).orderBy("name", "asc")),
          mailCircuits(entity.id),
        ]);
      }
    }
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  if (!entity) return <ApiErrorState error={t("errors.noEntity")} />;
  return (
    <>
      <ControlPanel
        crumbs={[
          { label: t("mail.title"), href: "/mail" },
          ...(original ? [{ label: original.number, href: `/mail/${original.id}` }] : []),
          { label: original ? t("mail.actions.answer") : t("mail.register") },
        ]}
      />
      <div className="p-4">
        <MailForm
          entity={entity}
          contacts={contacts}
          units={units}
          circuits={circuits.filter((c) => c.is_active)}
          replyTo={original}
          today={today()}
          correspondentId={correspondent}
        />
      </div>
    </>
  );
}
