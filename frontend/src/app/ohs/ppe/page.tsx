import type { Metadata } from "next";

import { Field, Select } from "@/components/form";
import { SubmitForm } from "@/components/submit-form";
import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { currentEntity } from "@/lib/entity";
import { listEmployees } from "@/lib/hr";
import { formatDate, today } from "@/lib/labels";
import { me, ppeIssues, references } from "@/lib/ohs";

import { issuePpe, ppeStep } from "../actions";
import { OhsTabs } from "../tabs";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("ohs.tabs.ppe") };
}

/** F09 — PPE issued to employees: sizes, acknowledgement, renewal date, return or loss. */
export default async function PpePage({ searchParams }: { searchParams: Promise<{ filter?: string }> }) {
  const { filter = "issued" } = await searchParams;
  const { t, intl } = await getT();
  const entity = await currentEntity().catch(() => null);
  if (!entity) return <EmptyState title={t("errors.noEntity")} />;
  let rows, mine, refs;
  try {
    [rows, mine, refs] = await Promise.all([
      ppeIssues(entity.id, filter === "due" ? { due: 30 } : filter === "all" ? {} : { status: filter }),
      me(entity.id),
      references(entity.id),
    ]);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const manage = mine.rights.manage;
  const emps = manage
    ? await listEmployees({ entity: entity.id, limit: 500 }).catch(() => ({ data: [] }))
    : { data: [] };
  const items = refs.ppe.filter((x) => x.is_active);
  const sizes = [...new Set(items.flatMap((x) => x.sizes ?? []))];
  return (
    <>
      <ControlPanel crumbs={[{ label: t("ohs.title"), href: "/ohs" }, { label: t("ohs.tabs.ppe") }]} />
      <OhsTabs current="/ohs/ppe" rights={mine.rights} />
      <div className="space-y-4 p-4">
        <nav className="flex gap-2 text-sm">
          {["issued", "due", "returned", "lost", "all"].map((x) => (
            <a
              key={x}
              href={`?filter=${x}`}
              className={`rounded px-2 py-0.5 ${filter === x ? "bg-brand-subtle text-brand" : "text-muted"}`}
            >
              {x === "all" ? t("ohs.all") : x === "due" ? t("ohs.renewSoon") : t(`ohs.ppeStatus.${x}`)}
            </a>
          ))}
        </nav>
        <section className="card overflow-x-auto p-2">
          {rows.length === 0 ? (
            <p className="p-3 text-sm text-muted">{t("ohs.none")}</p>
          ) : (
            <table className="w-full text-sm">
              <thead className="text-left text-muted">
                <tr>
                  <th className="p-1.5">{t("ohs.employee")}</th>
                  <th className="p-1.5">{t("ohs.ppeItem")}</th>
                  <th className="p-1.5">{t("ohs.size")}</th>
                  <th className="p-1.5">{t("ohs.issuedOn")}</th>
                  <th className="p-1.5">{t("ohs.renewOn")}</th>
                  <th className="p-1.5">{t("ohs.statusLabel")}</th>
                  {manage && <th className="p-1.5" />}
                </tr>
              </thead>
              <tbody className="divide-y divide-line">
                {rows.map((x) => (
                  <tr key={x.id}>
                    <td className="p-1.5">{x.employee}</td>
                    <td className="p-1.5">
                      {x.item} {x.quantity > 1 && <span className="text-muted">×{x.quantity}</span>}
                    </td>
                    <td className="p-1.5">{x.size || "—"}</td>
                    <td className="p-1.5">{formatDate(x.issued_on, intl)}</td>
                    <td className={`p-1.5 ${x.renew_due ? "text-danger-text" : ""}`}>
                      {x.renew_on ? formatDate(x.renew_on, intl) : "—"}
                    </td>
                    <td className="p-1.5">
                      <Badge tone={x.status === "issued" ? "brand" : x.status === "lost" ? "warning" : "neutral"}>
                        {t(`ohs.ppeStatus.${x.status}`)}
                      </Badge>{" "}
                      {x.acknowledged && <Badge tone="success">{t("ohs.acknowledged")}</Badge>}
                    </td>
                    {manage && (
                      <td className="flex gap-1 p-1.5">
                        {x.status === "issued" && (
                          <>
                            <SubmitForm action={ppeStep} label={t("ohs.returned")} tone="secondary">
                              <input type="hidden" name="id" value={x.id} />
                              <input type="hidden" name="step" value="return" />
                            </SubmitForm>
                            <SubmitForm action={ppeStep} label={t("ohs.lostWorn")} tone="secondary">
                              <input type="hidden" name="id" value={x.id} />
                              <input type="hidden" name="step" value="lost" />
                              <Field name="note" label={t("ohs.note")} />
                            </SubmitForm>
                          </>
                        )}
                      </td>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </section>

        {manage && (
          <section aria-labelledby="issue" className="card p-4">
            <h2 id="issue" className="mb-2 text-lg font-semibold">
              {t("ohs.issuePpe")}
            </h2>
            <SubmitForm action={issuePpe} label={t("ohs.issue")} inline>
              <input type="hidden" name="entity_id" value={entity.id} />
              <Select
                picker
                name="employee_id"
                label={t("ohs.employee")}
                required
                placeholder=""
                options={emps.data.map((e) => ({ value: e.id, label: `${e.full_name} (${e.number})` }))}
              />
              <Select
                name="item_id"
                label={t("ohs.ppeItem")}
                required
                placeholder=""
                options={items.map((x) => ({
                  value: x.id,
                  label: `${x.name}${x.sizes?.length ? ` (${x.sizes.join(", ")})` : ""}`,
                }))}
              />
              <Select
                name="size"
                label={t("ohs.size")}
                placeholder="—"
                options={sizes.map((z) => ({ value: z, label: z }))}
              />
              <Field
                name="quantity"
                label={t("ohs.quantity")}
                type="number"
                min={1}
                defaultValue={1}
                className="w-24"
              />
              <Field name="issued_on" label={t("ohs.issuedOn")} type="date" defaultValue={today()} max={today()} />
            </SubmitForm>
          </section>
        )}
      </div>
    </>
  );
}
