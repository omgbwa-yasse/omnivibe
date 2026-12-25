import type { Metadata } from "next";
import Link from "next/link";

import { Field, Select } from "@/components/form";
import { SubmitForm } from "@/components/submit-form";
import { ApiErrorState, Badge, ControlPanel, EmptyState, StatusBar } from "@/components/ui";
import { flowSteps } from "@/lib/flows";
import { getT } from "@/i18n/server";
import { budgetDetail, type BudgetLine } from "@/lib/budgets";
import { currentEntity } from "@/lib/entity";

import {
  amend,
  budgetAction,
  commit,
  commitmentAction,
  decideTransfer,
  deleteLine,
  requestTransfer,
  saveLine,
} from "../actions";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("budgets.title") };
}

/** Module 29 — one budget: lines and execution (RG03), vote circuit, commitments (RG04–RG07), transfers (RG06). */
export default async function BudgetPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const { t, intl } = await getT();
  const entity = await currentEntity().catch(() => null);
  if (!entity) return <EmptyState title={t("org.noEntity")} />;
  let b;
  try {
    b = await budgetDetail(id);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const money = (v: string) =>
    new Intl.NumberFormat(intl, { style: "currency", currency: b.currency, maximumFractionDigits: 0 }).format(
      Number(v),
    );
  const can = (p: string) => b.can.includes(`budgets.${p}`);
  const draft = b.status === "draft";
  const voted = b.status === "voted";
  const expenses = b.lines.filter((l) => l.kind === "expense");
  const lineOptions = expenses.map((l) => ({ value: l.id, label: `${l.code} — ${l.label}` }));

  const lineForm = (l?: BudgetLine) => (
    <>
      <input type="hidden" name="budget_id" value={b.id} />
      {l && <input type="hidden" name="id" value={l.id} />}
      <Field name="code" label={t("budgets.code")} required defaultValue={l?.code} />
      <Field name="label" label={t("budgets.label")} required defaultValue={l?.label} />
      <Select
        name="kind"
        label={t("budgets.kind")}
        defaultValue={l?.kind ?? "expense"}
        options={[
          { value: "expense", label: t("budgets.expense") },
          { value: "income", label: t("budgets.income") },
        ]}
      />
      <Field
        name="account_prefix"
        label={t("budgets.accounts")}
        hint={t("budgets.accountsHint")}
        required
        defaultValue={l?.account_prefix}
      />
      <Field
        name="section_code"
        label={t("budgets.section")}
        hint={t("budgets.sectionHint")}
        defaultValue={l?.section_code}
      />
      <Field name="amount" label={t("budgets.amount")} inputMode="decimal" required defaultValue={l?.voted} />
    </>
  );

  const bar = (l: BudgetLine) => {
    const credit = Number(l.credit) || 0;
    const used = Number(l.committed) + Number(l.actual);
    const width = credit ? Math.min(100, (used / credit) * 100) : 0;
    const tone = used > credit ? "bg-danger" : width >= 80 ? "bg-warning" : "bg-success";
    return (
      <div className="h-1.5 w-24 rounded bg-gray-200 dark:bg-gray-700" aria-hidden>
        <div className={`h-1.5 rounded ${tone}`} style={{ width: `${width}%` }} />
      </div>
    );
  };

  const section = (kind: "expense" | "income") => {
    const rows = b.lines.filter((l) => l.kind === kind);
    if (!rows.length) return null;
    return (
      <section className="card overflow-x-auto" aria-labelledby={`h-${kind}`}>
        <h2 id={`h-${kind}`} className="p-3 font-medium">
          {t(kind === "expense" ? "budgets.expenses" : "budgets.incomes")}
        </h2>
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b border-line text-left text-muted">
              <th scope="col" className="p-2">
                {t("budgets.line")}
              </th>
              <th scope="col" className="p-2">
                {t("budgets.accounts")}
              </th>
              <th scope="col" className="p-2 text-right">
                {t("budgets.credit")}
              </th>
              {kind === "expense" && (
                <th scope="col" className="p-2 text-right">
                  {t("budgets.committed")}
                </th>
              )}
              <th scope="col" className="p-2 text-right">
                {t("budgets.actual")}
              </th>
              <th scope="col" className="p-2 text-right">
                {t(kind === "expense" ? "budgets.available" : "budgets.remaining")}
              </th>
              <th scope="col" className="p-2">
                {t("budgets.rate")}
              </th>
              {draft && can("prepare") && (
                <th scope="col" className="p-2">
                  <span className="sr-only">{t("budgets.actions")}</span>
                </th>
              )}
            </tr>
          </thead>
          <tbody>
            {rows.map((l) => (
              <tr key={l.id} className="border-b border-line">
                <th scope="row" className="p-2 text-left font-normal">
                  <span className="font-mono text-xs text-muted">{l.code}</span> {l.label}
                </th>
                <td className="p-2 font-mono text-xs">
                  {l.account_prefix}
                  {l.section_code && <span className="text-muted"> · {l.section_code}</span>}
                </td>
                <td className="p-2 text-right tabular-nums">
                  {money(l.credit)}
                  {l.credit !== l.voted && (
                    <div className="text-xs text-muted">{t("budgets.votedAmount", { amount: money(l.voted) })}</div>
                  )}
                </td>
                {kind === "expense" && <td className="p-2 text-right tabular-nums">{money(l.committed)}</td>}
                <td className="p-2 text-right tabular-nums">{money(l.actual)}</td>
                <td
                  className={`p-2 text-right tabular-nums ${Number(l.available) < 0 ? "text-danger-text font-medium" : ""}`}
                >
                  {money(l.available)}
                </td>
                <td className="p-2">
                  <div className="flex items-center gap-2">
                    {bar(l)}
                    <span className="tabular-nums text-xs">{Number(l.rate).toLocaleString(intl)} %</span>
                  </div>
                </td>
                {draft && can("prepare") && (
                  <td className="p-2">
                    <div className="flex gap-1">
                      <SubmitForm action={saveLine} tone="secondary" label={t("budgets.edit")}>
                        {lineForm(l)}
                      </SubmitForm>
                      <SubmitForm action={deleteLine} tone="secondary" label={t("budgets.delete")}>
                        <input type="hidden" name="id" value={l.id} />
                      </SubmitForm>
                    </div>
                  </td>
                )}
              </tr>
            ))}
          </tbody>
        </table>
      </section>
    );
  };

  return (
    <>
      <ControlPanel crumbs={[{ label: t("budgets.title"), href: "/budgets" }, { label: b.name }]}>
        <div className="flex flex-wrap gap-2">
          {draft && can("prepare") && (
            <SubmitForm action={saveLine} tone="secondary" label={t("budgets.addLine")}>
              {lineForm()}
            </SubmitForm>
          )}
          {draft && can("prepare") && b.lines.length > 0 && (
            <SubmitForm action={budgetAction} label={t("budgets.submit")} confirm={t("budgets.submitConfirm")}>
              <input type="hidden" name="id" value={b.id} />
              <input type="hidden" name="action" value="submit" />
            </SubmitForm>
          )}
          {b.status === "submitted" && can("vote") && (
            <>
              <SubmitForm action={budgetAction} label={t("budgets.vote")}>
                <input type="hidden" name="id" value={b.id} />
                <input type="hidden" name="action" value="vote" />
                <p className="text-sm text-muted">{t("budgets.voteHint")}</p>
                <Field name="voted_on" type="date" label={t("budgets.votedOn")} />
                <Field name="reference" label={t("budgets.voteReference")} hint={t("budgets.voteReferenceHint")} />
              </SubmitForm>
              <SubmitForm action={budgetAction} tone="secondary" label={t("budgets.reject")}>
                <input type="hidden" name="id" value={b.id} />
                <input type="hidden" name="action" value="reject" />
                <Field name="note" label={t("budgets.reason")} required />
              </SubmitForm>
            </>
          )}
          {voted && can("commit") && lineOptions.length > 0 && (
            <SubmitForm action={commit} label={t("budgets.commit")}>
              <input type="hidden" name="entity_id" value={entity.id} />
              <Select name="line_id" label={t("budgets.line")} options={lineOptions} required />
              <Field name="label" label={t("budgets.label")} required />
              <Field name="amount" label={t("budgets.amount")} inputMode="decimal" required />
              <Field name="date" type="date" label={t("budgets.date")} />
              <Field name="supplier" label={t("budgets.supplier")} />
              <Field name="reference" label={t("budgets.reference")} />
            </SubmitForm>
          )}
          {voted && can("transfer") && lineOptions.length > 1 && (
            <SubmitForm action={requestTransfer} tone="secondary" label={t("budgets.transfer")}>
              <Select name="source_id" label={t("budgets.from")} options={lineOptions} required />
              <Select name="target_id" label={t("budgets.to")} options={lineOptions} required />
              <Field name="amount" label={t("budgets.amount")} inputMode="decimal" required />
              <Field name="reason" label={t("budgets.reason")} required />
            </SubmitForm>
          )}
          {voted && can("prepare") && b.amending.length === 0 && (
            <SubmitForm action={amend} tone="secondary" label={t("budgets.amend")}>
              <input type="hidden" name="id" value={b.id} />
              <p className="text-sm text-muted">{t("budgets.amendHint")}</p>
              <Field name="name" label={t("budgets.name")} />
            </SubmitForm>
          )}
          {voted && can("admin") && (
            <SubmitForm
              action={budgetAction}
              tone="secondary"
              label={t("budgets.close")}
              confirm={t("budgets.closeConfirm")}
            >
              <input type="hidden" name="id" value={b.id} />
              <input type="hidden" name="action" value="close" />
            </SubmitForm>
          )}
        </div>
      </ControlPanel>
      <div className="overflow-x-auto border-b border-line bg-surface px-4 py-2">
        <StatusBar
          label={t("common.statusBar")}
          current={String(b.status)}
          steps={flowSteps("budget", String(b.status), (v) => t(`budgets.status.${v}`))}
        />
      </div>

      <div className="flex flex-col gap-4 p-4">
        <div className="flex flex-wrap items-center gap-3 text-sm">
          <span>
            {new Date(b.start).toLocaleDateString(intl)} – {new Date(b.end).toLocaleDateString(intl)}
          </span>
          {b.voted_on && (
            <span className="text-muted">
              {t("budgets.votedOnRef", {
                date: new Date(b.voted_on).toLocaleDateString(intl),
                ref: b.vote_reference || "—",
              })}
            </span>
          )}
          {b.amends && (
            <Link href={`/budgets/${b.amends}`} className="text-brand hover:underline">
              {t("budgets.amendsLink")}
            </Link>
          )}
          {b.amending.map((x) => (
            <Link key={x} href={`/budgets/${x}`} className="text-brand hover:underline">
              {t("budgets.amendingLink")}
            </Link>
          ))}
          {b.decision_note && <span className="text-danger-text">{b.decision_note}</span>}
        </div>

        <dl className="grid grid-cols-2 gap-3 md:grid-cols-4">
          {(
            [
              ["budgets.expenseCredit", b.expense.credit],
              ["budgets.committed", b.expense.committed],
              ["budgets.expenseActual", b.expense.actual],
              ["budgets.incomeActual", b.income.actual],
            ] as const
          ).map(([k, v]) => (
            <div key={k} className="card p-3">
              <dt className="text-xs text-muted">{t(k)}</dt>
              <dd className="text-lg font-semibold tabular-nums">{money(v)}</dd>
            </div>
          ))}
        </dl>

        {b.lines.length === 0 ? (
          <EmptyState title={t("budgets.noLine")} />
        ) : (
          <>
            {section("expense")}
            {section("income")}
          </>
        )}

        {b.transfers.length > 0 && (
          <section className="card overflow-x-auto" aria-labelledby="h-transfers">
            <h2 id="h-transfers" className="p-3 font-medium">
              {t("budgets.transfers")}
            </h2>
            <ul className="divide-y divide-line text-sm">
              {b.transfers.map((x) => (
                <li key={x.id} className="flex flex-wrap items-center gap-3 p-3">
                  <span className="font-mono">
                    {x.source} → {x.target}
                  </span>
                  <span className="tabular-nums font-medium">{money(x.amount)}</span>
                  <span className="text-muted">{x.reason}</span>
                  <Badge tone={x.state === "done" ? "success" : x.state === "pending" ? "warning" : "danger"}>
                    {t(`budgets.transferState.${x.state}`)}
                  </Badge>
                  {x.state === "pending" && can("vote") && (
                    <span className="ml-auto flex gap-1">
                      <SubmitForm action={decideTransfer} label={t("budgets.approve")} confirm={false}>
                        <input type="hidden" name="id" value={x.id} />
                        <input type="hidden" name="action" value="approve" />
                      </SubmitForm>
                      <SubmitForm action={decideTransfer} tone="secondary" label={t("budgets.reject")}>
                        <input type="hidden" name="id" value={x.id} />
                        <input type="hidden" name="action" value="reject" />
                        <Field name="note" label={t("budgets.reason")} required />
                      </SubmitForm>
                    </span>
                  )}
                </li>
              ))}
            </ul>
          </section>
        )}

        {b.commitments.length > 0 && (
          <section className="card overflow-x-auto" aria-labelledby="h-commitments">
            <h2 id="h-commitments" className="p-3 font-medium">
              {t("budgets.commitments")}
            </h2>
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-line text-left text-muted">
                  <th scope="col" className="p-2">
                    {t("budgets.date")}
                  </th>
                  <th scope="col" className="p-2">
                    {t("budgets.line")}
                  </th>
                  <th scope="col" className="p-2">
                    {t("budgets.label")}
                  </th>
                  <th scope="col" className="p-2 text-right">
                    {t("budgets.amount")}
                  </th>
                  <th scope="col" className="p-2">
                    {t("budgets.statusLabel")}
                  </th>
                  <th scope="col" className="p-2">
                    <span className="sr-only">{t("budgets.actions")}</span>
                  </th>
                </tr>
              </thead>
              <tbody>
                {b.commitments.map((c) => (
                  <tr key={c.id} className="border-b border-line">
                    <td className="p-2">{new Date(c.date).toLocaleDateString(intl)}</td>
                    <td className="p-2 font-mono text-xs">{c.line}</td>
                    <th scope="row" className="p-2 text-left font-normal">
                      {c.label}
                      {(c.supplier || c.reference) && (
                        <div className="text-xs text-muted">
                          {[c.supplier, c.reference].filter(Boolean).join(" · ")}
                        </div>
                      )}
                    </th>
                    <td className="p-2 text-right tabular-nums">{money(c.amount)}</td>
                    <td className="p-2">
                      <div className="flex flex-wrap gap-1">
                        <Badge tone={c.state === "open" ? "info" : c.state === "consumed" ? "success" : "neutral"}>
                          {t(`budgets.commitmentState.${c.state}`)}
                        </Badge>
                        {c.over_budget && <Badge tone="danger">{t("budgets.overBudget")}</Badge>}
                      </div>
                    </td>
                    <td className="p-2">
                      {c.state === "open" && can("commit") && (
                        <div className="flex gap-1">
                          <SubmitForm
                            action={commitmentAction}
                            tone="secondary"
                            label={t("budgets.consume")}
                            confirm={false}
                          >
                            <input type="hidden" name="id" value={c.id} />
                            <input type="hidden" name="action" value="consume" />
                          </SubmitForm>
                          <SubmitForm action={commitmentAction} tone="secondary" label={t("budgets.release")}>
                            <input type="hidden" name="id" value={c.id} />
                            <input type="hidden" name="action" value="release" />
                            <Field name="reason" label={t("budgets.reason")} required />
                          </SubmitForm>
                        </div>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </section>
        )}
      </div>
    </>
  );
}
