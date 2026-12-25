import { notFound, redirect } from "next/navigation";

import { ApiErrorState, ControlPanel } from "@/components/ui";
import { getT } from "@/i18n/server";
import { Contact, allRows, findRow, type ContactRow } from "@/lib/api";

import { ContactForm } from "../../new/contact-form";

/** A03 — Edit a contact. */
export default async function EditContactPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const { t } = await getT();
  let contact: ContactRow | null;
  let companies: ContactRow[] = [];
  try {
    contact = await findRow<ContactRow>(Contact, id);
    if (contact?.kind === "person") {
      companies = await allRows<ContactRow>(
        Contact.where("entity", "=", contact.entity_id).where("kind", "=", "company").orderBy("name", "asc"),
      );
    }
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  if (!contact) notFound();
  if (!contact.allowed_actions?.includes("update")) redirect(`/contacts/${contact.id}`);

  return (
    <>
      <ControlPanel
        crumbs={[
          { label: t("contacts.title"), href: "/contacts" },
          { label: contact.name, href: `/contacts/${contact.id}` },
          { label: t("contacts.edit.action") },
        ]}
      />
      <div className="p-4">
        <ContactForm
          entityId={contact.entity_id}
          entityCountry={contact.country}
          companies={companies}
          contact={contact}
        />
      </div>
    </>
  );
}
