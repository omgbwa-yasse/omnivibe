import type { Metadata } from "next";

import { Field, Select } from "@/components/form";
import { SubmitForm } from "@/components/submit-form";
import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { currentEntity } from "@/lib/entity";
import { listEmployees } from "@/lib/hr";
import { formatDate } from "@/lib/labels";
import { config } from "@/lib/payroll";

import {
  addConstantValue,
  addItemVersion,
  confirmValue,
  createItem,
  installDefaults,
  saveEmployeeFile,
  saveRegistration,
  toggleItem,
} from "../actions";
import { PayrollTabs } from "../tabs";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("payroll.tabs.config") };
}

const KINDS = ["earning", "deduction", "contribution", "tax", "info"] as const;

/** F01–F06, F20 and the assistant of §3.8: pack, registration, values to verify, items, constants, scales,
 * profiles, payroll files. No employee amount is shown here (the payroll administrator sees none). */
export default async function ConfigPage() {
  const { t, intl } = await getT();
  const entity = await currentEntity().catch(() => null);
  if (!entity) return <EmptyState title={t("errors.noEntity")} />;
  let c, emps;
  try {
    [c, emps] = await Promise.all([
      config(entity.id),
      listEmployees({ entity: entity.id, limit: 500 }).catch(() => ({ data: [] })),
    ]);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const ent = <input type="hidden" name="entity_id" value={entity.id} />;
  const reg = c.registration;
  const baseBoxes = (
    <fieldset className="flex flex-wrap items-center gap-2 text-sm">
      <legend className="text-xs text-muted">{t("payroll.basesFed")}</legend>
      {c.bases.map((b) => (
        <label key={b.code} className="flex items-center gap-1">
          <input type="checkbox" name="bases" value={b.code} /> {b.code}
        </label>
      ))}
    </fieldset>
  );
  const expr = (
    <>
      <Field name="amount" label={t("payroll.amountExpr")} className="w-72 font-mono" placeholder="montant" />
      <Field name="base" label={t("payroll.baseExpr")} className="w-48 font-mono" placeholder='base("BRUT")' />
      <Field name="rate" label={t("payroll.rateExpr")} className="w-32 font-mono" />
      <Field name="employer_rate" label={t("payroll.employerRateExpr")} className="w-32 font-mono" />
    </>
  );
  return (
    <>
      <ControlPanel
        crumbs={[{ label: t("payroll.title"), href: "/payroll" }, { label: t("payroll.tabs.config") }]}
        actions={
          c.can_manage ? (
            <SubmitForm action={installDefaults} label={t("payroll.installPack")} tone="secondary">
              {ent}
            </SubmitForm>
          ) : undefined
        }
      />
      <PayrollTabs current="/payroll/config" />
      <div className="grid gap-4 p-4 lg:grid-cols-2">
        <section aria-labelledby="reg" className="card p-4">
          <h2 id="reg" className="mb-2 text-lg font-semibold">
            {t("payroll.registration")}
          </h2>
          <SubmitForm action={saveRegistration} label={t("payroll.save")} tone="secondary">
            {ent}
            <Field name="social_number" label={t("payroll.socialNumber")} defaultValue={reg.social_number} required />
            <Field name="tax_id" label={t("payroll.taxId")} defaultValue={reg.tax_id} required />
            <Select
              name="family_regime"
              label={t("payroll.familyRegime")}
              defaultValue={reg.family_regime}
              required
              options={["general", "agricole", "enseignement"].map((v) => ({
                value: v,
                label: t(`payroll.regimes.${v}`),
              }))}
            />
            <Select
              name="risk_class"
              label={t("payroll.riskClass")}
              defaultValue={reg.risk_class}
              required
              options={["A", "B", "C"].map((v) => ({ value: v, label: v }))}
            />
          </SubmitForm>
          <p className="mt-2 text-sm">
            {t("payroll.nextNumber")} : <span className="font-mono">{c.next_number}</span>
          </p>
        </section>

        <section aria-labelledby="verify" className="card p-4">
          <h2 id="verify" className="mb-2 text-lg font-semibold">
            {t("payroll.toVerify")} ({c.to_verify.length})
          </h2>
          <p className="mb-2 text-xs text-muted">{t("payroll.toVerifyHint")}</p>
          <ul className="max-h-80 divide-y divide-line overflow-y-auto text-sm">
            {c.to_verify.map((v) => (
              <li key={`${v.kind}-${v.id}`} className="flex flex-wrap items-center gap-2 py-1.5">
                <span className="font-mono text-xs">{v.code}</span>
                <span>{v.name}</span>
                {v.value && <span className="tabular-nums font-medium">{Number(v.value)}</span>}
                <span className="text-xs text-muted">
                  {formatDate(v.valid_from, intl)} — {v.source}
                </span>
                {c.can_manage && (
                  <SubmitForm
                    action={confirmValue}
                    label={t("payroll.confirm")}
                    tone="secondary"
                    className="ml-auto inline-flex"
                  >
                    {ent}
                    <input type="hidden" name="kind" value={v.kind} />
                    <input type="hidden" name="id" value={v.id} />
                  </SubmitForm>
                )}
              </li>
            ))}
          </ul>
        </section>

        <section aria-labelledby="items" className="card overflow-x-auto p-4 lg:col-span-2">
          <h2 id="items" className="mb-2 text-lg font-semibold">
            {t("payroll.items")}
          </h2>
          <table className="w-full min-w-[900px] text-sm">
            <thead className="text-left text-muted">
              <tr>
                <th className="p-1.5">{t("payroll.order")}</th>
                <th className="p-1.5">{t("payroll.item")}</th>
                <th className="p-1.5">{t("payroll.kind")}</th>
                <th className="p-1.5">{t("payroll.formula")}</th>
                <th className="p-1.5">{t("payroll.validFrom")}</th>
                <th className="p-1.5" />
              </tr>
            </thead>
            <tbody className="divide-y divide-line align-top">
              {c.items.map((i) => (
                <tr key={i.id} className={i.is_active ? "" : "opacity-60"}>
                  <td className="p-1.5 tabular-nums">{i.order}</td>
                  <td className="p-1.5">
                    <span className="font-mono text-xs">{i.code}</span> {i.name}{" "}
                    {i.is_system && <Badge tone="brand">{t("payroll.system")}</Badge>}
                  </td>
                  <td className="p-1.5">{t(`payroll.kinds.${i.kind}`)}</td>
                  <td className="p-1.5 font-mono text-xs break-all">
                    {i.version &&
                      [
                        i.version.amount && `= ${i.version.amount}`,
                        i.version.base && `base ${i.version.base}`,
                        i.version.rate && `× ${i.version.rate} %`,
                        i.version.employer_rate && `patr. ${i.version.employer_rate} %`,
                      ]
                        .filter(Boolean)
                        .join(" · ")}
                  </td>
                  <td className="p-1.5">{i.version ? formatDate(i.version.valid_from, intl) : "—"}</td>
                  <td className="p-1.5">
                    {c.can_manage && (
                      <div className="flex flex-col gap-1">
                        <SubmitForm
                          action={toggleItem}
                          label={i.is_active ? t("payroll.archive") : t("payroll.restore")}
                          tone="secondary"
                        >
                          <input type="hidden" name="id" value={i.id} />
                          <input type="hidden" name="active" value={i.is_active ? "false" : "true"} />
                        </SubmitForm>
                        {!i.is_system && (
                          <details>
                            <summary className="cursor-pointer text-xs text-brand">{t("payroll.newVersion")}</summary>
                            <SubmitForm action={addItemVersion} label={t("payroll.save")} tone="secondary">
                              <input type="hidden" name="id" value={i.id} />
                              <Field name="valid_from" type="date" label={t("payroll.validFrom")} required />
                              {expr}
                              {baseBoxes}
                              <Field name="source" label={t("payroll.source.label")} className="w-48" />
                            </SubmitForm>
                          </details>
                        )}
                      </div>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          {c.can_manage && (
            <details className="mt-3">
              <summary className="cursor-pointer text-brand">{t("payroll.newItem")}</summary>
              <SubmitForm action={createItem} label={t("payroll.create")} tone="secondary">
                {ent}
                <Field name="code" label={t("payroll.code")} required className="w-28" />
                <Field name="name" label={t("payroll.name")} required className="w-48" />
                <Select
                  name="kind"
                  label={t("payroll.kind")}
                  required
                  options={KINDS.map((k) => ({ value: k, label: t(`payroll.kinds.${k}`) }))}
                />
                <Field name="order" type="number" min={1} label={t("payroll.order")} required className="w-20" />
                {expr}
                {baseBoxes}
                <Field name="valid_from" type="date" label={t("payroll.validFrom")} />
              </SubmitForm>
              <p className="mt-1 text-xs text-muted">{t("payroll.formulaHint")}</p>
            </details>
          )}
        </section>

        <section aria-labelledby="consts" className="card p-4">
          <h2 id="consts" className="mb-2 text-lg font-semibold">
            {t("payroll.constants")}
          </h2>
          <ul className="divide-y divide-line text-sm">
            {c.constants.map((k) => (
              <li key={k.id} className="space-y-1 py-2">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="font-mono text-xs">{k.code}</span>
                  <span>{k.name}</span>
                  <span className="ml-auto tabular-nums font-medium">
                    {k.value !== null ? Number(k.value).toLocaleString(intl) : "—"}
                    {k.unit === "percent" ? " %" : ""}
                  </span>
                  {k.verify && <Badge tone="warning">{t("payroll.verify")}</Badge>}
                </div>
                <div className="text-xs text-muted">
                  {k.valid_from && formatDate(k.valid_from, intl)} — {k.source}
                </div>
                {c.can_manage && (
                  <details>
                    <summary className="cursor-pointer text-xs text-brand">{t("payroll.newValue")}</summary>
                    <SubmitForm action={addConstantValue} label={t("payroll.save")} tone="secondary">
                      <input type="hidden" name="id" value={k.id} />
                      <Field name="value" label={t("payroll.value")} required className="w-28" inputMode="decimal" />
                      <Field name="valid_from" type="date" label={t("payroll.validFrom")} required />
                      <Field name="source" label={t("payroll.source.label")} required className="w-56" />
                    </SubmitForm>
                  </details>
                )}
              </li>
            ))}
          </ul>
        </section>

        <section aria-labelledby="scales" className="card space-y-4 p-4">
          <h2 id="scales" className="text-lg font-semibold">
            {t("payroll.scales")}
          </h2>
          {c.scales.map((sc) => (
            <div key={sc.id} className="text-sm">
              <div className="flex flex-wrap items-center gap-2">
                <span className="font-mono text-xs">{sc.code}</span>
                <span className="font-medium">{sc.name}</span>
                <Badge>{t(`payroll.scaleModes.${sc.mode}`)}</Badge>
                {sc.verify && <Badge tone="warning">{t("payroll.verify")}</Badge>}
              </div>
              <table className="mt-1 w-full text-xs tabular-nums">
                <tbody>
                  {sc.brackets.map((b, n) => (
                    <tr key={n}>
                      <td className="pr-2">
                        {Number(b.lower).toLocaleString(intl)} → {b.upper ? Number(b.upper).toLocaleString(intl) : "∞"}
                      </td>
                      <td>
                        {sc.mode === "progressive" ? `${Number(b.rate)} %` : Number(b.amount).toLocaleString(intl)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
              <p className="text-xs text-muted">{sc.source}</p>
            </div>
          ))}
          <div>
            <h3 className="font-semibold">{t("payroll.profiles")}</h3>
            <ul className="text-sm">
              {c.profiles.map((p) => (
                <li key={p.id}>
                  <span className="font-mono text-xs">{p.code}</span> {p.name} —{" "}
                  <span className="text-xs text-muted">{p.items.join(", ")}</span>
                </li>
              ))}
            </ul>
          </div>
        </section>

        {emps.data.length > 0 && (
          <section aria-labelledby="files" className="card p-4 lg:col-span-2">
            <h2 id="files" className="mb-2 text-lg font-semibold">
              {t("payroll.employeeFile")}
            </h2>
            <SubmitForm action={saveEmployeeFile} label={t("payroll.save")} tone="secondary">
              <Select
                picker
                name="employee_id"
                label={t("payroll.employee")}
                required
                options={emps.data.map((e) => ({ value: e.id, label: `${e.full_name} (${e.number})` }))}
              />
              <Select
                name="profile_id"
                label={t("payroll.profile")}
                placeholder={t("payroll.defaultProfile")}
                options={c.profiles.map((p) => ({ value: p.id, label: p.name }))}
              />
              <Select
                name="item_id"
                label={t("payroll.fixedItem")}
                placeholder="—"
                options={c.items
                  .filter((i) => i.is_active && i.kind === "earning")
                  .map((i) => ({ value: i.id, label: `${i.code} — ${i.name}` }))}
              />
              <Field name="amount" label={t("payroll.amount")} className="w-28" inputMode="decimal" />
              <Field name="valid_from" type="date" label={t("payroll.validFrom")} />
            </SubmitForm>
            <p className="mt-1 text-xs text-muted">{t("payroll.employeeFileHint")}</p>
          </section>
        )}
      </div>
    </>
  );
}
