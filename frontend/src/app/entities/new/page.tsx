import type { Metadata } from "next";

import { ControlPanel } from "@/components/ui";
import { getT } from "@/i18n/server";

import { EntityForm } from "./entity-form";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("entities.new") };
}

export default async function NewEntityPage() {
  const { t } = await getT();
  return (
    <>
      <ControlPanel crumbs={[{ label: t("entities.title"), href: "/entities" }, { label: t("common.new") }]} />
      <div className="p-4">
        <EntityForm />
      </div>
    </>
  );
}
