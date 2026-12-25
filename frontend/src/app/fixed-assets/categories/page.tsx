import type { Metadata } from "next";

import { Field, Select } from "@/components/form";
import { SubmitForm } from "@/components/submit-form";
import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { currentEntity } from "@/lib/entity";
import { type Category, categoriesOf } from "@/lib/fixed-assets";

import { saveCategory, setCategoryActive } from "../actions";
import { AssetTabs } from "../tabs";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("fixedAssets.tabs.categories") };
}

/** Module 30 — categories (T1): accounts, method and default life. */
export default async function CategoriesPage() {
  const { t } = await getT();
  const entity = await currentEntity().catch(() => null);
  if (!entity) return <EmptyState title={t("org.noEntity")} />;
  let cats;
  try {
    cats = await categoriesOf(entity.id, true);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const admin = cats.can.includes("fixed_assets.admin");
  const form = (c?: Category) => (
    <>
      <input type="hidden" name="entity_id" value={entity.id} />
      {c && <input type="hidden" name="id" value={c.id} />}
      <Field name="code" label={t("fixedAssets.code")} required defaultValue={c?.code} />
      <Field name="label" label={t("fixedAssets.label")} required defaultValue={c?.label} />
      <Field
        name="asset_account"
        label={t("fixedAssets.assetAccount")}
        hint="2…"
        required
        defaultValue={c?.asset_account}
      />
      <Field
        name="depreciation_account"
        label={t("fixedAssets.depAccount")}
        hint="28…"
        required
        defaultValue={c?.depreciation_account ?? "28"}
      />
      <Field
        name="expense_account"
        label={t("fixedAssets.expenseAccount")}
        hint="68…"
        required
        defaultValue={c?.expense_account ?? "68"}
      />
      <Field
        name="disposal_expense_account"
        label={t("fixedAssets.disposalExpense")}
        defaultValue={c?.disposal_expense_account ?? "81"}
      />
      <Field
        name="disposal_income_account"
        label={t("fixedAssets.disposalIncome")}
        defaultValue={c?.disposal_income_account ?? "82"}
      />
      <Select
        name="method"
        label={t("fixedAssets.method")}
        defaultValue={c?.method ?? "linear"}
        options={(["linear", "declining", "none"] as const).map((m) => ({
          value: m,
          label: t(`fixedAssets.methods.${m}`),
        }))}
      />
      <Field
        name="years"
        type="number"
        min={1}
        max={100}
        label={t("fixedAssets.years")}
        required
        defaultValue={c?.years ?? 5}
      />
    </>
  );

  return (
    <>
      <ControlPanel
        crumbs={[{ label: t("fixedAssets.title"), href: "/fixed-assets" }, { label: t("fixedAssets.tabs.categories") }]}
      >
        {admin && (
          <SubmitForm action={saveCategory} label={t("fixedAssets.newCategory")}>
            {form()}
          </SubmitForm>
        )}
      </ControlPanel>
      <AssetTabs current="categories" />
      <div className="flex flex-col gap-4 p-4">
        {cats.data.length === 0 ? (
          <EmptyState title={t("fixedAssets.noCategory")} />
        ) : (
          <div className="card overflow-x-auto">
            <table className="w-full text-sm">
              <caption className="sr-only">{t("fixedAssets.tabs.categories")}</caption>
              <thead>
                <tr className="border-b border-line text-left text-muted">
                  <th scope="col" className="p-2">
                    {t("fixedAssets.label")}
                  </th>
                  <th scope="col" className="p-2">
                    {t("fixedAssets.accounts")}
                  </th>
                  <th scope="col" className="p-2">
                    {t("fixedAssets.method")}
                  </th>
                  <th scope="col" className="p-2">
                    {t("fixedAssets.state")}
                  </th>
                  {admin && (
                    <th scope="col" className="p-2">
                      <span className="sr-only">{t("fixedAssets.actions")}</span>
                    </th>
                  )}
                </tr>
              </thead>
              <tbody>
                {cats.data.map((c) => (
                  <tr key={c.id} className="border-b border-line">
                    <th scope="row" className="p-2 text-left font-normal">
                      {c.label} <span className="font-mono text-xs text-muted">{c.code}</span>
                    </th>
                    <td className="p-2 font-mono text-xs">
                      {c.asset_account} / {c.depreciation_account} / {c.expense_account}
                    </td>
                    <td className="p-2">
                      {t(`fixedAssets.methods.${c.method}`)} · {t("fixedAssets.yearsCount", { count: c.years })}
                    </td>
                    <td className="p-2">
                      <Badge tone={c.is_active ? "success" : "neutral"}>
                        {t(c.is_active ? "fixedAssets.active" : "fixedAssets.archived")}
                      </Badge>
                    </td>
                    {admin && (
                      <td className="p-2">
                        <div className="flex gap-1">
                          <SubmitForm action={saveCategory} tone="secondary" label={t("fixedAssets.edit")}>
                            {form(c)}
                          </SubmitForm>
                          <SubmitForm
                            action={setCategoryActive}
                            tone="secondary"
                            label={t(c.is_active ? "fixedAssets.archive" : "fixedAssets.restore")}
                            confirm={c.is_active ? t("fixedAssets.archiveConfirm") : false}
                          >
                            <input type="hidden" name="id" value={c.id} />
                            <input type="hidden" name="active" value={String(!c.is_active)} />
                          </SubmitForm>
                        </div>
                      </td>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </>
  );
}
