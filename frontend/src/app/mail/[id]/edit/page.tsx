import { notFound, redirect } from "next/navigation";

import { ApiErrorState, ControlPanel } from "@/components/ui";
import { getT } from "@/i18n/server";
import { Contact, Mail, allRows, findRow, type ContactRow, type MailRow } from "@/lib/api";

import { EditForm } from "./edit-form";

/** A10 — Correct a mail (only the fields the service accepts). */
export default async function EditMailPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const { t } = await getT();
  let mail: MailRow | null;
  let contacts: ContactRow[] = [];
  try {
    mail = await findRow<MailRow>(Mail, id);
    if (mail) contacts = await allRows<ContactRow>(Contact.where("entity", "=", mail.entity_id).orderBy("name", "asc"));
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  if (!mail) notFound();
  if (!mail.allowed_actions?.includes("update")) redirect(`/mail/${mail.id}`);

  return (
    <>
      <ControlPanel
        crumbs={[
          { label: t("mail.title"), href: "/mail" },
          { label: mail.number, href: `/mail/${mail.id}` },
          { label: t("mail.edit.action") },
        ]}
      />
      <div className="p-4">
        <EditForm mail={mail} contacts={contacts} />
      </div>
    </>
  );
}
