import type { Metadata } from "next";

import { Field } from "@/components/form";
import { SubmitForm } from "@/components/submit-form";
import { ApiErrorState, Badge, ControlPanel, EmptyState, StatusBar } from "@/components/ui";
import { flowSteps } from "@/lib/flows";
import { getT } from "@/i18n/server";
import { caseDetail } from "@/lib/collections";
import { currentEntity } from "@/lib/entity";

import { cancelPromise, caseAction, reminderAction, resolveDispute } from "../../actions";
import { PROMISE_TONE } from "../../status";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("collections.tabs.cases") };
}

/** Module 126 — one case: open items, reminders, promises and plans (RG05), disputes (RG04), litigation (RG07). */
export default async function CasePage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const { t, intl } = await getT();
  const entity = await currentEntity().catch(() => null);
  if (!entity) return <EmptyState title={t("org.noEntity")} />;
  let c;
  try {
    c = await caseDetail(id);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const money = (v: string) =>
    new Intl.NumberFormat(intl, { style: "currency", currency: entity.currency, maximumFractionDigits: 0 }).format(
      Number(v),
    );
  const date = (v: string) => new Date(v).toLocaleDateString(intl);
  const can = (p: string) => c.can.includes(`collections.${p}`);
  const workable = c.status === "active" || c.status === "promised";
  const open = c.status !== "closed";
  const hidden = (action: string) => (
    <>
      <input type="hidden" name="id" value={c.id} />
      <input type="hidden" name="action" value={action} />
    </>
  );

  return (
    <>
      <ControlPanel
        crumbs={[
          { label: t("collections.title"), href: "/collections" },
          { label: t("collections.tabs.cases"), href: "/collections/cases" },
          { label: c.partner_name },
        ]}
      >
        <div className="flex flex-wrap gap-2">
          {workable && can("manage") && (
            <>
              <SubmitForm action={caseAction} label={t("collections.promise")}>
                {hidden("promise")}
                <Field
                  name="amount"
                  label={t("collections.amount")}
                  inputMode="decimal"
                  required
                  defaultValue={c.overdue}
                />
                <Field name="due_on" type="date" label={t("collections.promisedFor")} required />
                <Field name="note" label={t("collections.note")} />
              </SubmitForm>
              <SubmitForm action={caseAction} tone="secondary" label={t("collections.plan")}>
                {hidden("plan")}
                <p className="text-sm text-muted">{t("collections.planHint", { amount: money(c.overdue) })}</p>
                <Field
                  name="installments"
                  type="number"
                  min={2}
                  max={36}
                  label={t("collections.installments")}
                  required
                  defaultValue={3}
                />
                <Field name="first_due" type="date" label={t("collections.firstDue")} required />
                <Field name="note" label={t("collections.note")} />
              </SubmitForm>
            </>
          )}
          {open && c.status !== "legal" && can("manage") && (
            <SubmitForm action={caseAction} tone="secondary" label={t("collections.dispute")}>
              {hidden("dispute")}
              <p className="text-sm text-muted">{t("collections.disputeHint")}</p>
              <Field name="amount" label={t("collections.amount")} inputMode="decimal" required />
              <Field name="reason" label={t("collections.reason")} required />
            </SubmitForm>
          )}
          {open && c.status !== "legal" && can("escalate") && (
            <SubmitForm action={caseAction} tone="secondary" label={t("collections.legal")}>
              {hidden("legal")}
              <p className="text-sm text-muted">{t("collections.legalHint")}</p>
              <Field name="reason" label={t("collections.reason")} required />
            </SubmitForm>
          )}
          {open && can("manage") && (
            <>
              <SubmitForm action={caseAction} tone="secondary" label={t("collections.saveEmail")}>
                {hidden("email")}
                <Field
                  name="email"
                  type="email"
                  label={t("collections.reminderEmail")}
                  defaultValue={c.email}
                  placeholder={c.contact_email}
                  hint={
                    c.contact_email
                      ? t("collections.emailFromContact", { email: c.contact_email })
                      : t("collections.noEmail")
                  }
                />
              </SubmitForm>
              <SubmitForm action={caseAction} tone="secondary" label={t("collections.assign")}>
                {hidden("assign")}
                <Field name="username" label={t("collections.username")} defaultValue={c.assigned_to} />
              </SubmitForm>
            </>
          )}
          {open && can("escalate") && (
            <SubmitForm action={caseAction} tone="secondary" label={t("collections.closeCase")}>
              {hidden("close")}
              <p className="text-sm text-muted">{t("collections.closeHint")}</p>
              <Field name="note" label={t("collections.reason")} required />
            </SubmitForm>
          )}
        </div>
      </ControlPanel>
      <div className="overflow-x-auto border-b border-line bg-surface px-4 py-2">
        <StatusBar
          label={t("common.statusBar")}
          current={String(c.status)}
          steps={flowSteps("collectionCase", String(c.status), (v) => t(`collections.status.${v}`))}
        />
      </div>

      <div className="flex flex-col gap-4 p-4">
        <div className="flex flex-wrap items-center gap-3">
          <h1 className="text-lg font-semibold">{c.partner_name}</h1>
          {c.suggest_legal && c.status !== "legal" && <Badge tone="danger">{t("collections.legalSuggested")}</Badge>}
          <span className="text-sm text-muted">
            {c.scenario} · {c.level > 0 ? t("collections.levelN", { level: c.level }) : t("collections.noReminderYet")}
            {c.assigned_to && ` · ${c.assigned_to}`}
          </span>
        </div>
        {(c.legal_reason || c.note) && <p className="text-sm text-muted">{c.legal_reason || c.note}</p>}

        <dl className="grid grid-cols-2 gap-3 md:grid-cols-3">
          {(
            [
              ["collections.overdue", money(c.overdue)],
              ["collections.balance", money(c.balance)],
              ["collections.oldestDue", c.oldest_due ? date(c.oldest_due) : "—"],
            ] as const
          ).map(([k, v]) => (
            <div key={k} className="card p-3">
              <dt className="text-xs text-muted">{t(k)}</dt>
              <dd className="text-lg font-semibold tabular-nums">{v}</dd>
            </div>
          ))}
        </dl>

        <section className="card overflow-x-auto" aria-labelledby="h-items">
          <h2 id="h-items" className="p-3 font-medium">
            {t("collections.openItems")}
          </h2>
          {c.items.length === 0 ? (
            <p className="px-3 pb-3 text-sm text-muted">{t("collections.noItem")}</p>
          ) : (
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-line text-left text-muted">
                  <th scope="col" className="p-2">
                    {t("collections.document")}
                  </th>
                  <th scope="col" className="p-2">
                    {t("collections.dueDate")}
                  </th>
                  <th scope="col" className="p-2 text-right">
                    {t("collections.lateDays")}
                  </th>
                  <th scope="col" className="p-2 text-right">
                    {t("collections.openAmount")}
                  </th>
                </tr>
              </thead>
              <tbody>
                {c.items.map((i) => (
                  <tr key={i.entry_number + i.due} className="border-b border-line">
                    <th scope="row" className="p-2 text-left font-normal">
                      {i.label}
                      <div className="font-mono text-xs text-muted">
                        {i.entry_number} · {date(i.date)}
                      </div>
                    </th>
                    <td className="p-2">{date(i.due)}</td>
                    <td
                      className={`p-2 text-right tabular-nums ${i.late_days > 90 ? "font-medium text-danger-text" : ""}`}
                    >
                      {i.late_days || "—"}
                    </td>
                    <td className="p-2 text-right tabular-nums">{money(i.open)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </section>

        {c.promises.length > 0 && (
          <section className="card" aria-labelledby="h-promises">
            <h2 id="h-promises" className="p-3 font-medium">
              {t("collections.promises")}
            </h2>
            <ul className="divide-y divide-line text-sm">
              {c.promises.map((p) => (
                <li key={p.id} className="flex flex-wrap items-center gap-3 p-3">
                  <span>{date(p.due_on)}</span>
                  <span className="font-medium tabular-nums">{money(p.amount)}</span>
                  {p.plan_ref && <span className="font-mono text-xs text-muted">{p.plan_ref}</span>}
                  <Badge tone={PROMISE_TONE[p.state]}>{t(`collections.promiseState.${p.state}`)}</Badge>
                  {p.note && <span className="text-muted">{p.note}</span>}
                  {p.state === "open" && can("manage") && (
                    <span className="ml-auto">
                      <SubmitForm action={cancelPromise} tone="secondary" label={t("collections.cancelPromise")}>
                        <input type="hidden" name="id" value={p.id} />
                      </SubmitForm>
                    </span>
                  )}
                </li>
              ))}
            </ul>
          </section>
        )}

        {c.disputes.length > 0 && (
          <section className="card" aria-labelledby="h-disputes">
            <h2 id="h-disputes" className="p-3 font-medium">
              {t("collections.disputes")}
            </h2>
            <ul className="divide-y divide-line text-sm">
              {c.disputes.map((d) => (
                <li key={d.id} className="flex flex-wrap items-center gap-3 p-3">
                  <span className="font-medium tabular-nums">{money(d.amount)}</span>
                  <span>{d.reason}</span>
                  <Badge tone={d.state === "open" ? "brand" : "success"}>
                    {t(`collections.disputeState.${d.state}`)}
                  </Badge>
                  {d.resolution && <span className="text-muted">{d.resolution}</span>}
                  {d.state === "open" && can("manage") && (
                    <span className="ml-auto">
                      <SubmitForm action={resolveDispute} label={t("collections.resolve")}>
                        <input type="hidden" name="id" value={d.id} />
                        <Field name="resolution" label={t("collections.resolution")} required />
                      </SubmitForm>
                    </span>
                  )}
                </li>
              ))}
            </ul>
          </section>
        )}

        <section className="card" aria-labelledby="h-reminders">
          <h2 id="h-reminders" className="p-3 font-medium">
            {t("collections.tabs.reminders")}
          </h2>
          {c.reminders.length === 0 ? (
            <p className="px-3 pb-3 text-sm text-muted">{t("collections.noReminderYet")}</p>
          ) : (
            <ul className="divide-y divide-line text-sm">
              {c.reminders.map((r) => (
                <li key={r.id} className="flex flex-col gap-1 p-3">
                  <div className="flex flex-wrap items-center gap-3">
                    <span className="font-medium">{t("collections.levelN", { level: r.level })}</span>
                    <span>{t(`collections.channel.${r.channel}`)}</span>
                    <span className="text-muted">{date(r.date)}</span>
                    <Badge tone={r.state === "to_send" ? "warning" : r.state === "sent" ? "success" : "neutral"}>
                      {t(`collections.reminderState.${r.state}`)}
                    </Badge>
                    {r.state === "to_send" && can("manage") && (
                      <span className="ml-auto flex gap-1">
                        <SubmitForm
                          action={reminderAction}
                          label={t(r.channel === "email" ? "collections.sendEmail" : "collections.markSent")}
                          confirm={false}
                        >
                          <input type="hidden" name="id" value={r.id} />
                          <input type="hidden" name="action" value="send" />
                        </SubmitForm>
                        <SubmitForm action={reminderAction} tone="secondary" label={t("collections.cancelReminder")}>
                          <input type="hidden" name="id" value={r.id} />
                          <input type="hidden" name="action" value="cancel" />
                        </SubmitForm>
                      </span>
                    )}
                  </div>
                  {(r.sent_to || r.error) && (
                    <p className={r.error ? "text-danger" : "text-muted"}>
                      {r.error
                        ? t("collections.sendError", { error: r.error })
                        : t("collections.sentTo", { to: r.sent_to })}
                    </p>
                  )}
                  <details>
                    <summary className="cursor-pointer text-brand">{r.subject}</summary>
                    <p className="mt-2 whitespace-pre-line text-muted">{r.body}</p>
                  </details>
                </li>
              ))}
            </ul>
          )}
        </section>
      </div>
    </>
  );
}
