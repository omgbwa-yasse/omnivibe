import type { Metadata } from "next";

import { ApiErrorState, ControlPanel } from "@/components/ui";
import { getT } from "@/i18n/server";
import { Contact, allRows, type ContactRow } from "@/lib/api";
import { currentEntity } from "@/lib/entity";

import { ContactForm } from "./contact-form";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("contacts.new") };
}

export default async function NewContactPage({ searchParams }: { searchParams: Promise<{ back?: string }> }) {
  const { back } = await searchParams;
  const { t } = await getT();
  let data: { entity: NonNullable<Awaited<ReturnType<typeof currentEntity>>>; companies: ContactRow[] } | null = null;
  try {
    const entity = await currentEntity();
    if (entity) {
      const companies = await allRows<ContactRow>(
        Contact.where("entity", "=", entity.id).where("kind", "=", "company").orderBy("name", "asc"),
      );
      data = { entity, companies };
    }
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  if (!data) return <ApiErrorState error={t("errors.noEntity")} />;
  return (
    <>
      <ControlPanel crumbs={[{ label: t("contacts.title"), href: "/contacts" }, { label: t("common.new") }]} />
      <div className="p-4">
        <ContactForm
          entityId={data.entity.id}
          entityCountry={data.entity.country}
          companies={data.companies}
          back={back}
        />
      </div>
    </>
  );
}
