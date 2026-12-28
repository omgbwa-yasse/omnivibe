"use client";

import { UsersRound } from "lucide-react";

import { selectAssociation } from "@/app/actions";
import { useT } from "@/i18n/client";
import type { AssociationOption } from "@/lib/association-context";

export function AssociationSwitcher({
  associations,
  selectedId,
}: {
  associations: AssociationOption[];
  selectedId: number | null;
}) {
  const { t } = useT();
  if (!associations.length) return null;

  return (
    <form action={selectAssociation} className="flex items-center gap-1.5">
      <UsersRound className="size-4 shrink-0 text-muted" aria-hidden />
      <span className="text-xs font-medium text-muted">{t("associations.scope")}</span>
      <label htmlFor="association-switcher" className="sr-only">
        {t("associations.scope")}
      </label>
      <select
        id="association-switcher"
        name="association"
        defaultValue={selectedId ?? "all"}
        onChange={(event) => event.currentTarget.form?.requestSubmit()}
        className="input h-9 max-w-52 cursor-pointer text-sm max-sm:max-w-40"
      >
        <option value="all">{t("associations.all")}</option>
        {associations.map((association) => (
          <option key={association.id} value={association.id}>
            {association.name}
          </option>
        ))}
      </select>
    </form>
  );
}
