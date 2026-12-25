import type { Metadata } from "next";

import { Field, Select } from "@/components/form";
import { SubmitForm } from "@/components/submit-form";
import { ApiErrorState, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { currentEntity } from "@/lib/entity";
import { references } from "@/lib/hr";

import { createEmployee } from "../actions";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("hr.new") };
}

/** F03 — new employee (form template). */
export default async function NewEmployeePage() {
  const { t } = await getT();
  const entity = await currentEntity().catch(() => null);
  if (!entity) return <EmptyState title={t("errors.noEntity")} />;
  let types;
  try {
    types = await references(entity.id, "employee-types");
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  return (
    <>
      <ControlPanel crumbs={[{ label: t("hr.title"), href: "/hr" }, { label: t("hr.new") }]} />
      <div className="mx-auto max-w-3xl p-4">
        <SubmitForm action={createEmployee} label={t("hr.create")} className="grid gap-3 sm:grid-cols-2">
          <input type="hidden" name="entity_id" value={entity.id} />
          <Field name="last_name" label={t("hr.fields.lastName")} required />
          <Field name="first_names" label={t("hr.fields.firstNames")} required />
          <Select
            name="employee_type_id"
            label={t("hr.fields.type")}
            required
            options={types
              .filter((x) => x.is_active !== false)
              .map((x) => ({ value: x.id, label: x.name ?? x.code ?? "" }))}
          />
          <Select
            name="sex"
            label={t("hr.fields.sex")}
            placeholder="—"
            options={[
              { value: "M", label: t("hr.sex.M") },
              { value: "F", label: t("hr.sex.F") },
            ]}
          />
          <Field name="birth_date" type="date" label={t("hr.fields.birthDate")} />
          <Field name="nationality" label={t("hr.fields.nationality")} maxLength={2} hint="ISO 3166 (CM, FR…)" />
          <Field name="phone" type="tel" label={t("hr.fields.phone")} />
          <Field name="work_email" type="email" label={t("hr.fields.workEmail")} />
          <label className="flex items-center gap-2 text-sm sm:col-span-2">
            <input type="checkbox" name="confirm_not_duplicate" /> {t("hr.confirmNotDuplicate")}
          </label>
        </SubmitForm>
      </div>
    </>
  );
}
