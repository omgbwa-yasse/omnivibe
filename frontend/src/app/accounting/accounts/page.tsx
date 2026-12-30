import type { Metadata } from "next";

import { Field, Select } from "@/components/form";
import { SubmitForm } from "@/components/submit-form";
import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { currentEntity } from "@/lib/entity";
import { accountingReport, accountingSetup, accountsOf } from "@/lib/finance";

import { createAccount, toggleAccount } from "../actions";
import { NotSetUp } from "../not-set-up";
import { ConfirmButton } from "@/components/confirm-button";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("accounting.chart") };
}

const KINDS = ["asset", "liability", "equity", "income", "expense", "off_balance"];
const NATURES = ["receivable", "payable", "bank", "cash", "tax", "transfer", "other"];

type Ledger = {
  account: string;
  name: string;
  opening: string;
  closing: string;
  rows: {
    id: number;
    date: string;
    number: string;
    label: string;
    partner: string;
    debit: string;
    credit: string;
    balance: string;
    matching: string;
  }[];
};

/** F01 — chart of accounts; R02 — general ledger of one account (?account=). */
export default async function AccountsPage({
  searchParams,
}: {
  searchParams: Promise<{ q?: string; account?: string }>;
}) {
  const sp = await searchParams;
  const { t } = await getT();
  const entity = await currentEntity().catch(() => null);
  if (!entity) return <EmptyState title={t("org.noEntity")} />;
  const load = async () => {
    const setup = await accountingSetup(entity.id);
    const admin = setup.can.includes("accounting.admin");
    // Without a ledger the API refuses the list of accounts: the page offers the installation instead.
    if (setup.ledgers.length === 0) return { setup, list: { data: [] }, admin, gl: null };
    const list = await accountsOf(entity.id, sp.q);
    const gl = sp.account
      ? await accountingReport<Ledger>(
          "general-ledger",
          new URLSearchParams({ entity: String(entity.id), account: sp.account, start: "1900-01-01" }),
        )
      : null;
    return { setup, list, admin, gl };
  };
  let loaded: Awaited<ReturnType<typeof load>>;
  try {
    loaded = await load();
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const { setup, list, admin, gl } = loaded;
  const header = (
    <ControlPanel crumbs={[{ label: t("accounting.title"), href: "/accounting" }, { label: t("accounting.chart") }]} />
  );
  if (setup.ledgers.length === 0)
    return (
      <>
        {header}
        <NotSetUp entity={entity.id} admin={admin} />
      </>
    );
  return (
    <>
      {header}
      <div className="flex flex-col gap-4 p-4">
        {gl && (
          <section aria-label={t("accounting.generalLedger")}>
            <h2 className="mb-2 text-lg font-semibold">
              {t("accounting.generalLedger")} — {gl.account} {gl.name}
            </h2>
            <table className="w-full rounded border border-line bg-surface text-sm">
              <thead className="text-muted">
                <tr>
                  {["date", "number", "label", "partner", "debit", "credit", "balance", "matching"].map((k) => (
                    <th key={k} className="p-2 text-start">
                      {t(`accounting.${k}`)}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {gl.rows.map((r) => (
                  <tr key={r.id} className="border-t border-line">
                    <td className="p-2">{r.date}</td>
                    <td className="p-2">{r.number}</td>
                    <td className="p-2">{r.label}</td>
                    <td className="p-2">{r.partner}</td>
                    <td className="p-2 tabular-nums">{Number(r.debit) ? r.debit : ""}</td>
                    <td className="p-2 tabular-nums">{Number(r.credit) ? r.credit : ""}</td>
                    <td className="p-2 tabular-nums">{r.balance}</td>
                    <td className="p-2">{r.matching}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </section>
        )}
        <form className="flex items-end gap-3 text-sm">
          <label className="flex flex-col gap-1">
            {t("common.search")}
            <input name="q" defaultValue={sp.q} className="input" />
          </label>
          <ConfirmButton className="btn-secondary">{t("audit.filter")}</ConfirmButton>
        </form>
        {admin && (
          <SubmitForm action={createAccount} label={t("accounting.addAccount")}>
            <input type="hidden" name="entity_id" value={entity.id} />
            <Field name="code" label={t("accounting.account")} required />
            <Field name="name" label={t("accounting.name")} required />
            <Select
              name="kind"
              label={t("accounting.kind")}
              required
              options={KINDS.map((k) => ({ value: k, label: t(`accounting.kinds.${k}`) }))}
            />
            <Select
              name="nature"
              label={t("accounting.nature")}
              options={NATURES.map((k) => ({ value: k, label: t(`accounting.natures.${k}`) }))}
            />
            <Field name="parent_code" label={t("accounting.parent")} />
          </SubmitForm>
        )}
        {list.data.length === 0 ? (
          <EmptyState
            title={t("accounting.noAccounts")}
            hint={sp.q ? t("accounting.noMatchHint") : t("accounting.noAccountsHint")}
          />
        ) : (
          <table className="w-full rounded border border-line bg-surface text-sm">
            <thead className="text-muted">
              <tr>
                <th className="p-2 text-start">{t("accounting.account")}</th>
                <th className="p-2 text-start">{t("accounting.name")}</th>
                <th className="p-2 text-start">{t("accounting.kind")}</th>
                <th className="p-2 text-start">{t("accounting.nature")}</th>
                <th className="p-2 text-start">{t("accounting.state")}</th>
              </tr>
            </thead>
            <tbody>
              {list.data.map((a) => (
                <tr key={a.id} className="border-t border-line">
                  <td
                    className="p-2"
                    style={{ paddingInlineStart: `${0.5 + Math.max(a.code.length - 1, 0) * 0.5}rem` }}
                  >
                    <a
                      href={`/accounting/accounts?account=${encodeURIComponent(a.code)}`}
                      className="text-brand hover:underline"
                    >
                      {a.code}
                    </a>
                  </td>
                  <td className="p-2">{a.name}</td>
                  <td className="p-2">{t(`accounting.kinds.${a.kind}`)}</td>
                  <td className="p-2">{t(`accounting.natures.${a.nature}`)}</td>
                  <td className="p-2">
                    <Badge tone={a.is_active ? "success" : "info"}>
                      {a.is_active ? t("finance.active") : t("finance.inactive")}
                    </Badge>
                    {admin && (
                      <SubmitForm
                        action={toggleAccount}
                        label={a.is_active ? t("finance.deactivate") : t("finance.activate")}
                        tone="secondary"
                        inline
                      >
                        <input type="hidden" name="id" value={a.id} />
                        <input type="hidden" name="active" value={a.is_active ? "false" : "true"} />
                      </SubmitForm>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </>
  );
}
