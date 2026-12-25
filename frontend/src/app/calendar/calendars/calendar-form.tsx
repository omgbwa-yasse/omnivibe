"use client";

import { useActionState, useState } from "react";
import { Power, Save } from "lucide-react";

import { ActionForm, Field, FormAlert, Select, fieldError, type FormState } from "@/components/form";
import { useT } from "@/i18n/client";
import type { CalendarRow, UnitRow } from "@/lib/api";

import { saveCalendar, toggleCalendar } from "../actions";

/** A14 create (unit or entity calendar) / A15 edit (name, colour, visibility). */
export function CalendarForm({
  entityId,
  units,
  calendar,
}: {
  entityId: number;
  units: UnitRow[];
  calendar?: CalendarRow;
}) {
  const { t } = useT();
  const [state, action, pending] = useActionState<FormState, FormData>(saveCalendar, {});
  const [kind, setKind] = useState<string>(calendar?.kind ?? "unit");
  const err = (f: string) => fieldError(state, f);
  const key = calendar ? `c${calendar.id}-` : "new-";
  return (
    <ActionForm action={action} state={state} className="flex flex-col gap-3" noValidate>
      <FormAlert state={state} />
      <input type="hidden" name="entity_id" value={entityId} />
      {calendar && <input type="hidden" name="id" value={calendar.id} />}
      {!calendar && (
        <Select
          id={`${key}kind`}
          name="kind"
          label={t("calendar.col.kind")}
          value={kind}
          onChange={(e) => setKind(e.target.value)}
          error={err("kind")}
          options={[
            { value: "unit", label: t("calendar.kind.unit") },
            { value: "entity", label: t("calendar.kind.entity") },
          ]}
        />
      )}
      {!calendar && kind === "unit" && (
        <Select
          id={`${key}unit`}
          name="unit_id"
          label={t("calendar.unit")}
          required
          error={err("unit")}
          options={units.map((u) => ({ value: u.id, label: u.name }))}
        />
      )}
      <Field
        id={`${key}name`}
        name="name"
        label={t("calendar.col.name")}
        required
        defaultValue={calendar?.name}
        error={err("name")}
      />
      <Field
        id={`${key}color`}
        name="color"
        type="color"
        label={t("calendar.color")}
        defaultValue={calendar?.color ?? "#2563eb"}
        error={err("color")}
      />
      {(calendar?.kind ?? kind) !== "personal" && (
        <Select
          id={`${key}visibility`}
          name="visibility"
          label={t("calendar.col.visibility")}
          defaultValue={calendar?.visibility ?? (kind === "unit" ? "members" : "entity")}
          options={[
            { value: "members", label: t("calendar.visibility.members") },
            { value: "entity", label: t("calendar.visibility.entity") },
          ]}
        />
      )}
      {calendar?.kind === "personal" && <input type="hidden" name="visibility" value={calendar.visibility} />}
      <button type="submit" className="btn-primary justify-center" disabled={pending}>
        <Save className="size-4" aria-hidden /> {t("calendar.form.save")}
      </button>
    </ActionForm>
  );
}

/** A15 — deactivate (RG03) or reactivate a unit / entity calendar. */
export function CalendarToggle({ calendar }: { calendar: CalendarRow }) {
  const { t } = useT();
  const [state, action, pending] = useActionState<FormState, FormData>(toggleCalendar, {});
  return (
    <ActionForm action={action} state={state} className="flex flex-col gap-2" noValidate>
      <FormAlert state={state} />
      <input type="hidden" name="id" value={calendar.id} />
      <button
        type="submit"
        name="action"
        value={calendar.is_active ? "deactivate" : "reactivate"}
        className="btn-secondary justify-center"
        disabled={pending}
      >
        <Power className="size-4" aria-hidden /> {t(calendar.is_active ? "calendar.deactivate" : "calendar.reactivate")}
      </button>
    </ActionForm>
  );
}
