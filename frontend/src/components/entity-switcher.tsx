"use client";

import { Building2 } from "lucide-react";

import { selectEntity } from "@/app/actions";
import { useT } from "@/i18n/client";
import type { EntityRow } from "@/lib/api";

/** Picks the current entity (cookie set by a Server Action). Submits on change.
 *  Phones: only the building icon shows (44 px target); the invisible list over it opens the native picker. */
export function EntitySwitcher({ entities, currentId }: { entities: EntityRow[]; currentId: number | null }) {
  const { t } = useT();
  if (!entities.length) return null;
  return (
    <form action={selectEntity} className="relative flex size-11 items-center justify-center gap-1.5 md:size-auto">
      <Building2 className="size-5 shrink-0 text-muted md:size-4" aria-hidden />
      <label htmlFor="entity-switcher" className="sr-only">
        {t("nav.entity")}
      </label>
      <select
        id="entity-switcher"
        name="entity"
        defaultValue={currentId ?? undefined}
        onChange={(e) => e.currentTarget.form?.requestSubmit()}
        className="input absolute inset-0 h-full w-full cursor-pointer opacity-0 md:static md:w-48 md:border-transparent md:bg-transparent md:opacity-100 md:hover:border-line"
      >
        {entities.map((e) => (
          <option key={e.id} value={e.id}>
            {e.name}
          </option>
        ))}
      </select>
    </form>
  );
}
