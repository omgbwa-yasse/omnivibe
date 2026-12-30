import Link from "next/link";

import { Download } from "lucide-react";

import { Field, Select } from "@/components/form";
import { BalanceMeter } from "@/components/balance-meter";
import { SubmitForm } from "@/components/submit-form";
import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { formatDate } from "@/lib/labels";
import { currentEntity } from "@/lib/entity";
import {
  accountingReport,
  accountingSetup,
  entriesOf,
  type AccountingSetup,
  type EntryRow,
  type Page,
  type Statement,
  type TaxReport,
  type TrialBalance,
} from "@/lib/finance";

import {
  closeFiscalYear,
  createEntry,
  installAccounting,
  openFiscalYear,
  periodAction,
  revalue,
  saveJournal,
  setRate,
} from "./actions";
import { NotSetUp } from "./not-set-up";
import { ConfirmButton } from "@/components/confirm-button";

export type Tab = "entries" | "new" | "balance" | "statements" | "taxes" | "settings";
export type SP = { journal?: string; state?: string; q?: string; start?: string; end?: string; offset?: string };
const JOURNAL_KINDS = ["sale", "purchase", "bank", "cash", "general", "opening"];

/** Module 25 — entries (F03, F04), reports (R01–R06), closing and settings (F02, F06, F07).
 *  One address per screen (/accounting, /accounting/new, /accounting/balance…): the module menu links to them. */
export async function AccountingScreen({ tab, sp }: { tab: Tab; sp: SP }) {
  const { t, intl } = await getT();
  const entity = await currentEntity().catch(() => null);
  if (!entity) return <EmptyState title={t("org.noEntity")} />;
  let setup: AccountingSetup;
  try {
    setup = await accountingSetup(entity.id);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const can = (p: string) => setup.can.includes(`accounting.${p}`);
  const money = (v: string, currency = setup.ledgers[0]?.currency ?? entity.currency) =>
    new Intl.NumberFormat(intl, { style: "currency", currency }).format(Number(v));
  const period = new URLSearchParams({ entity: String(entity.id) });
  if (sp.start) period.set("start", sp.start);
  if (sp.end) period.set("end", sp.end);

  const header = (
    <ControlPanel
      crumbs={[{ label: t("accounting.title"), href: "/accounting" }, { label: t(`accounting.tabs.${tab}`) }]}
      actions={
        setup.ledgers.length > 0 && (
          <a href={`/accounting/export?${period}`} className="btn-secondary">
            <Download className="size-4" aria-hidden /> {t("accounting.export")}
          </a>
        )
      }
    />
  );

  if (setup.ledgers.length === 0) {
    return (
      <>
        {header}
        <NotSetUp entity={entity.id} admin={can("admin")} />
      </>
    );
  }
  // Country without a chart in its pack: the ledger exists but has no journal yet, so nothing can be entered.
  const noJournal = !setup.journals.some((j) => j.is_active);
  const newEntry = can("enter_entries") ? (
    <Link href="/accounting/new" className="btn-primary">
      {t("accounting.tabs.new")}
    </Link>
  ) : undefined;

  const periodForm = (
    <form className="mb-4 flex flex-wrap items-end gap-3 text-sm">
      <label className="flex flex-col gap-1">
        {t("accounting.start")}
        <input type="date" name="start" defaultValue={sp.start} className="input" />
      </label>
      <label className="flex flex-col gap-1">
        {t("accounting.end")}
        <input type="date" name="end" defaultValue={sp.end} className="input" />
      </label>
      <ConfirmButton className="btn-secondary">{t("audit.filter")}</ConfirmButton>
    </form>
  );

  let page: Page<EntryRow> | null = null;
  let tb: TrialBalance | null = null;
  let statements: Statement[] = [];
  let taxReport: TaxReport | null = null;
  try {
    if (tab === "entries") {
      const params = new URLSearchParams({ entity: String(entity.id), limit: "50", offset: sp.offset ?? "0" });
      for (const k of ["journal", "state", "q", "start", "end"] as const) if (sp[k]) params.set(k, sp[k] as string);
      page = await entriesOf(params);
    } else if (tab === "balance") {
      tb = await accountingReport<TrialBalance>("trial-balance", period);
    } else if (tab === "statements") {
      statements = await Promise.all([
        accountingReport<Statement>("balance-sheet", period),
        accountingReport<Statement>("income-statement", period),
      ]);
    } else if (tab === "taxes") {
      taxReport = await accountingReport<TaxReport>("taxes", period);
    }
  } catch (error) {
    return (
      <>
        {header}
        <ApiErrorState error={error} />
      </>
    );
  }

  let body: React.ReactNode = null;
  {
    if (page) {
      const filtered = !!(sp.q || sp.journal || sp.state || sp.start || sp.end);
      body = (
        <>
          <form className="mb-4 flex flex-wrap items-end gap-3 text-sm">
            <label className="flex flex-col gap-1">
              {t("accounting.journal")}
              <select name="journal" defaultValue={sp.journal ?? ""} className="input">
                <option value="">{t("common.all")}</option>
                {setup.journals.map((j) => (
                  <option key={j.id} value={j.code}>
                    {j.code} — {j.name}
                  </option>
                ))}
              </select>
            </label>
            <label className="flex flex-col gap-1">
              {t("accounting.state")}
              <select name="state" defaultValue={sp.state ?? ""} className="input">
                <option value="">{t("common.all")}</option>
                <option value="draft">{t("accounting.states.draft")}</option>
                <option value="posted">{t("accounting.states.posted")}</option>
              </select>
            </label>
            <label className="flex flex-col gap-1">
              {t("common.search")}
              <input name="q" defaultValue={sp.q} className="input" />
            </label>
            <ConfirmButton className="btn-secondary">{t("audit.filter")}</ConfirmButton>
          </form>
          {page.data.length === 0 ? (
            <EmptyState
              title={t("accounting.noEntries")}
              hint={filtered ? t("accounting.noMatchHint") : t("accounting.noEntriesHint")}
              action={filtered ? undefined : newEntry}
            />
          ) : (
            <table className="w-full rounded border border-line bg-surface text-sm">
              <thead className="text-muted">
                <tr>
                  <th className="p-2 text-start">{t("accounting.date")}</th>
                  <th className="p-2 text-start">{t("accounting.number")}</th>
                  <th className="p-2 text-start">{t("accounting.journal")}</th>
                  <th className="p-2 text-start">{t("accounting.label")}</th>
                  <th className="p-2 text-end">{t("accounting.amount")}</th>
                  <th className="p-2 text-start">{t("accounting.state")}</th>
                </tr>
              </thead>
              <tbody>
                {page.data.map((e) => (
                  <tr key={e.id} className="border-t border-line">
                    <td className="p-2">{formatDate(e.date, intl)}</td>
                    <td className="p-2">
                      <Link href={`/accounting/entries/${e.id}`} className="text-brand hover:underline">
                        {e.number || t("accounting.states.draft")}
                      </Link>
                    </td>
                    <td className="p-2">{e.journal}</td>
                    <td className="p-2">{e.label}</td>
                    <td className="p-2 text-end tabular-nums">{money(e.total)}</td>
                    <td className="p-2">
                      <Badge tone={e.state === "posted" ? "success" : "warning"}>
                        {t(`accounting.states.${e.state}`)}
                      </Badge>
                      {e.reversed && <span className="ms-2 text-muted">{t("accounting.reversed")}</span>}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </>
      );
    } else if (tab === "new") {
      body = !can("enter_entries") ? (
        <EmptyState title={t("finance.forbidden")} />
      ) : noJournal ? (
        <EmptyState
          title={t("accounting.noJournal")}
          hint={t("accounting.noJournalHint")}
          action={
            <Link href="/accounting/settings" className="btn-primary">
              {t("accounting.tabs.settings")}
            </Link>
          }
        />
      ) : (
        <SubmitForm action={createEntry} label={t("accounting.save")} className="flex flex-col gap-3" inline>
          <input type="hidden" name="entity_id" value={entity.id} />
          <div className="flex flex-wrap gap-3">
            <Select
              name="journal"
              label={t("accounting.journal")}
              required
              options={setup.journals
                .filter((j) => j.is_active)
                .map((j) => ({ value: j.code, label: `${j.code} — ${j.name}` }))}
            />
            <Field name="date" type="date" label={t("accounting.date")} required />
            <Field name="label" label={t("accounting.label")} required />
            <Field name="reference" label={t("accounting.reference")} />
            <Field
              name="currency"
              label={t("accounting.currency")}
              placeholder={setup.ledgers[0].currency}
              maxLength={3}
            />
            <Field name="rate" label={t("accounting.rate")} inputMode="decimal" />
          </div>
          <table className="w-full text-sm">
            <thead className="text-muted">
              <tr>
                <th className="p-1 text-start">{t("accounting.account")}</th>
                <th className="p-1 text-start">{t("accounting.partner")}</th>
                <th className="p-1 text-start">{t("accounting.label")}</th>
                <th className="p-1 text-start">{t("accounting.debit")}</th>
                <th className="p-1 text-start">{t("accounting.credit")}</th>
              </tr>
            </thead>
            <tbody>
              {Array.from({ length: 6 }, (_, i) => (
                <tr key={i}>
                  {(["account", "partner", "label", "debit", "credit"] as const).map((f) => (
                    <td key={f} className="p-1">
                      <input
                        name={`${f}_${i}`}
                        aria-label={`${t(`accounting.${f}`)} ${i + 1}`}
                        className="input w-full"
                        inputMode={f === "debit" || f === "credit" ? "decimal" : undefined}
                      />
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
          <BalanceMeter lines={6} />
          <label className="flex items-center gap-2 text-sm">
            <input type="checkbox" name="post" /> {t("accounting.postNow")}
          </label>
        </SubmitForm>
      );
    } else if (tb) {
      body = (
        <>
          {periodForm}
          {!tb.balanced && <p className="mb-2 text-danger-text">{t("accounting.unbalanced")}</p>}
          {tb.rows.length === 0 ? (
            <EmptyState title={t("accounting.noMovement")} hint={t("accounting.noMovementHint")} action={newEntry} />
          ) : (
            <table className="w-full rounded border border-line bg-surface text-sm">
              <thead className="text-muted">
                <tr>
                  <th className="p-2 text-start">{t("accounting.account")}</th>
                  <th className="p-2 text-end">{t("accounting.opening")}</th>
                  <th className="p-2 text-end">{t("accounting.debit")}</th>
                  <th className="p-2 text-end">{t("accounting.credit")}</th>
                  <th className="p-2 text-end">{t("accounting.closing")}</th>
                </tr>
              </thead>
              <tbody>
                {tb.rows.map((r) => (
                  <tr key={r.account} className="border-t border-line">
                    <td className="p-2">
                      <Link
                        href={`/accounting/accounts?account=${encodeURIComponent(r.account)}`}
                        className="text-brand hover:underline"
                      >
                        {r.account}
                      </Link>{" "}
                      {r.name}
                    </td>
                    {([r.opening, r.debit, r.credit, r.closing] as const).map((v, i) => (
                      <td key={i} className="p-2 text-end tabular-nums">
                        {money(v, tb.currency)}
                      </td>
                    ))}
                  </tr>
                ))}
                <tr className="border-t-2 border-line font-semibold">
                  <td className="p-2">{t("accounting.total")}</td>
                  {([tb.totals.opening, tb.totals.debit, tb.totals.credit, tb.totals.closing] as const).map((v, i) => (
                    <td key={i} className="p-2 text-end tabular-nums">
                      {money(v, tb.currency)}
                    </td>
                  ))}
                </tr>
              </tbody>
            </table>
          )}
        </>
      );
    } else if (statements.length) {
      const [bs, inc] = statements;
      body = (
        <>
          {periodForm}
          {[bs, inc].every((st) => !st.message && st.lines.every((l) => !Number(l.amount))) && (
            <p className="mb-4 rounded border border-line bg-surface p-3 text-sm text-muted">
              {t("accounting.noMovement")} {t("accounting.noMovementHint")}
            </p>
          )}
          <div className="grid gap-6 lg:grid-cols-2">
            {[bs, inc].map((st) => (
              <section key={st.kind} aria-label={t(`accounting.statements.${st.kind}`)}>
                <h2 className="mb-2 text-lg font-semibold">{t(`accounting.statements.${st.kind}`)}</h2>
                {st.message ? (
                  <p className="text-muted">{st.message}</p>
                ) : (
                  <table className="w-full rounded border border-line bg-surface text-sm">
                    <tbody>
                      {st.lines.map((l) => (
                        <tr key={l.code} className="border-t border-line">
                          <td className="p-2 text-muted">{l.code}</td>
                          <td className="p-2">{l.label}</td>
                          <td className="p-2 text-end tabular-nums">{money(l.amount, st.currency)}</td>
                        </tr>
                      ))}
                      {Object.entries(st.totals ?? {}).map(([side, v]) => (
                        <tr key={side} className="border-t-2 border-line font-semibold">
                          <td className="p-2" colSpan={2}>
                            {t(`accounting.sides.${side}`)}
                          </td>
                          <td className="p-2 text-end tabular-nums">{money(v, st.currency)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                )}
              </section>
            ))}
          </div>
        </>
      );
    } else if (taxReport) {
      const tr = taxReport;
      body = (
        <>
          {periodForm}
          <dl className="mb-4 grid max-w-xl grid-cols-3 gap-3 text-sm">
            {(["collected", "deductible", "due"] as const).map((k) => (
              <div key={k} className="rounded border border-line bg-surface p-3">
                <dt className="text-muted">{t(`accounting.tax.${k}`)}</dt>
                <dd className="text-lg font-semibold tabular-nums">{money(tr[k], tr.currency)}</dd>
              </div>
            ))}
          </dl>
          {tr.rows.length === 0 ? (
            <EmptyState title={t("accounting.noTax")} hint={t("accounting.noTaxHint")} />
          ) : (
            <table className="w-full rounded border border-line bg-surface text-sm">
              <thead className="text-muted">
                <tr>
                  <th className="p-2 text-start">{t("taxes.tax")}</th>
                  <th className="p-2 text-start">{t("accounting.account")}</th>
                  <th className="p-2 text-start">{t("accounting.tax.side")}</th>
                  <th className="p-2 text-end">{t("taxes.base")}</th>
                  <th className="p-2 text-end">{t("accounting.amount")}</th>
                </tr>
              </thead>
              <tbody>
                {tr.rows.map((r, i) => (
                  <tr key={i} className="border-t border-line">
                    <td className="p-2">{r.tax}</td>
                    <td className="p-2">{r.account}</td>
                    <td className="p-2">{t(`accounting.tax.${r.side}`)}</td>
                    <td className="p-2 text-end tabular-nums">{money(r.base, tr.currency)}</td>
                    <td className="p-2 text-end tabular-nums">{money(r.amount, tr.currency)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </>
      );
    } else {
      body = (
        <div className="flex flex-col gap-6">
          {setup.fiscal_years.length === 0 && <p className="text-muted">{t("accounting.noYear")}</p>}
          {setup.fiscal_years.map((fy) => (
            <section key={fy.id} className="rounded border border-line bg-surface p-3">
              <div className="mb-2 flex flex-wrap items-center gap-3">
                <h2 className="text-lg font-semibold">
                  {t("accounting.fiscalYear")} {fy.name}
                </h2>
                <Badge tone={fy.state === "open" ? "success" : "info"}>{t(`accounting.states.${fy.state}`)}</Badge>
                <span className="text-muted">
                  {formatDate(fy.start, intl)} → {formatDate(fy.end, intl)}
                </span>
                {fy.state === "open" && can("close_periods") && (
                  <SubmitForm
                    action={closeFiscalYear}
                    label={t("accounting.closeYear")}
                    tone="secondary"
                    confirm={t("accounting.closeYearConfirm", { name: fy.name })}
                  >
                    <input type="hidden" name="id" value={fy.id} />
                  </SubmitForm>
                )}
              </div>
              <ul className="flex flex-wrap gap-2 text-sm">
                {fy.periods.map((p) => (
                  <li key={p.id} className="flex items-center gap-1 rounded border border-line px-2 py-1">
                    {p.start.slice(0, 7)}
                    <Badge tone={p.state === "open" ? "success" : "info"}>{t(`accounting.states.${p.state}`)}</Badge>
                    {fy.state === "open" && (p.state === "open" ? can("close_periods") : can("admin")) && (
                      <SubmitForm
                        action={periodAction}
                        label={p.state === "open" ? t("accounting.close") : t("accounting.reopen")}
                        tone="secondary"
                      >
                        <input type="hidden" name="id" value={p.id} />
                        <input type="hidden" name="action" value={p.state === "open" ? "close" : "reopen"} />
                      </SubmitForm>
                    )}
                  </li>
                ))}
              </ul>
            </section>
          ))}
          <section aria-label={t("accounting.journals")} className="rounded border border-line bg-surface p-3">
            <h2 className="mb-2 text-lg font-semibold">{t("accounting.journals")}</h2>
            {setup.journals.length === 0 ? (
              <p className="text-sm text-muted">{t("accounting.noJournal")}</p>
            ) : (
              <ul className="flex flex-wrap gap-2 text-sm">
                {setup.journals.map((j) => (
                  <li key={j.id} className="rounded border border-line px-2 py-1">
                    <strong>{j.code}</strong> {j.name}
                    {j.default_account && <span className="text-muted"> · {j.default_account}</span>}
                  </li>
                ))}
              </ul>
            )}
            <div className="mt-3">
              {" "}
              {can("admin") && (
                <SubmitForm action={saveJournal} label={t("accounting.addJournal")} tone="secondary">
                  <input type="hidden" name="entity_id" value={entity.id} />
                  <Field name="code" label={t("accounting.code")} maxLength={10} required />
                  <Field name="name" label={t("accounting.name")} required />
                  <Select
                    name="kind"
                    label={t("accounting.kind")}
                    required
                    options={JOURNAL_KINDS.map((k) => ({ value: k, label: t(`accounting.journalKinds.${k}`) }))}
                  />
                  <Field name="default_account" label={t("accounting.defaultAccount")} />
                </SubmitForm>
              )}
            </div>
          </section>
          <div className="flex flex-wrap items-center gap-2 border-t border-line pt-4">
            {can("admin") && (
              <>
                <SubmitForm action={openFiscalYear} label={t("accounting.openYear")}>
                  <input type="hidden" name="entity_id" value={entity.id} />
                  <Field name="start" type="date" label={t("accounting.start")} required />
                  <Field
                    name="months"
                    type="number"
                    min={1}
                    max={24}
                    defaultValue={12}
                    label={t("accounting.months")}
                  />
                </SubmitForm>
                <SubmitForm action={setRate} label={t("accounting.saveRate")}>
                  <input type="hidden" name="entity_id" value={entity.id} />
                  <Field name="currency" label={t("accounting.currency")} maxLength={3} required />
                  <Field name="date" type="date" label={t("accounting.date")} required />
                  <Field name="rate" label={t("accounting.rate")} inputMode="decimal" required />
                </SubmitForm>
              </>
            )}
            {can("post_entries") && (
              <SubmitForm action={revalue} label={t("accounting.revalue")} tone="secondary">
                <input type="hidden" name="entity_id" value={entity.id} />
                <Field name="date" type="date" label={t("accounting.date")} required />
              </SubmitForm>
            )}
            {can("admin") && (
              <SubmitForm action={installAccounting} label={t("accounting.install")} tone="secondary">
                <input type="hidden" name="entity_id" value={entity.id} />
              </SubmitForm>
            )}
          </div>
        </div>
      );
    }
  }

  return (
    <>
      {header}
      <div className="p-4">{body}</div>
    </>
  );
}
