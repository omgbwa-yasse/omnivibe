"use client";

import { Building2 } from "lucide-react";

import { selectEntity } from "@/app/actions";
import { useT } from "@/i18n/client";
import type { EntityRow } from "@/lib/api";

/** Picks the current entity (cookie set by a Server Action). Submits on change. */
export function EntitySwitcher({ entities, currentId }: { entities: EntityRow[]; currentId: number | null }) {
  const { t } = useT();
  if (!entities.length) return null;
  return (
    <form action={selectEntity} className="flex items-center gap-1.5">
      <Building2 className="size-4 shrink-0 text-muted" aria-hidden />
      <label htmlFor="entity-switcher" className="sr-only">
        {t("nav.entity")}
      </label>
      <select
        id="entity-switcher"
        name="entity"
        defaultValue={currentId ?? undefined}
        onChange={(e) => e.currentTarget.form?.requestSubmit()}
        className="input w-48 border-transparent bg-transparent hover:border-line"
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
