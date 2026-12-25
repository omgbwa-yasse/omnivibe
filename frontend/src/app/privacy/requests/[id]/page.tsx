import type { Metadata } from "next";
import Link from "next/link";

import { Field, Select, TextArea } from "@/components/form";
import { ApiErrorState, Badge, ControlPanel, EmptyState, StatusBar } from "@/components/ui";
import { flowSteps } from "@/lib/flows";
import { getT } from "@/i18n/server";
import { entityMembers, type Member } from "@/lib/api";
import { formatDate, formatDateTime } from "@/lib/labels";
import { findData, privacyRefs, subjectRequest, type Found, type PrivacyRefs, type RequestDetail } from "@/lib/privacy";

import { PrivacyForm } from "../../forms";
import { PrivacyTabs } from "../../tabs";
import { ConfirmButton } from "@/components/confirm-button";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("privacy.request") };
}

type Search = { email?: string; phone?: string; name?: string };

/** F05–F08 — one request: identity, deadline, where the person's data is (F07), answer, notes. */
export default async function RequestPage({
  params,
  searchParams,
}: {
  params: Promise<{ id: string }>;
  searchParams: Promise<Search>;
}) {
  const { id } = await params;
  const sp = await searchParams;
  const { t, intl } = await getT();
  let r: RequestDetail;
  let refs: PrivacyRefs;
  let members: Member[] = [];
  let found: Found[] | null = null;
  try {
    r = await subjectRequest(id);
    refs = await privacyRefs(r.entity_id);
    if (r.allowed_actions.includes("assign")) members = await entityMembers(r.entity_id).catch(() => []);
    if (r.allowed_actions.includes("find") && (sp.email || sp.phone || sp.name))
      found = await findData(id, { email: sp.email ?? "", phone: sp.phone ?? "", name: sp.name ?? "" });
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const can = (a: string) => r.allowed_actions.includes(a);
  const email = r.requester_contact.includes("@") ? r.requester_contact : "";
  return (
    <>
      <ControlPanel
        crumbs={[
          { label: t("privacy.title"), href: "/privacy" },
          { label: t("privacy.tabs.requests"), href: "/privacy/requests" },
          { label: r.number },
        ]}
      />
      <div className="overflow-x-auto border-b border-line bg-surface px-4 py-2">
        <StatusBar
          label={t("common.statusBar")}
          current={String(r.status)}
          steps={flowSteps("privacyRequest", String(r.status), (v) => t(`privacy.requestStatus.${v}`))}
        />
      </div>
      <PrivacyTabs current="requests" handle manage={refs.rights.manage} />
      <div className="grid gap-4 p-4 lg:grid-cols-[1fr_22rem]">
        <section className="flex flex-col gap-4">
          <div className="card flex flex-col gap-3 p-4">
            <div className="flex flex-wrap items-center gap-2">
              <h1 className="flex-1 text-lg font-semibold">
                {r.number} · {t(`privacy.kind.${r.kind}`)}
              </h1>
              <Badge tone={r.overdue ? "danger" : "neutral"}>
                {t("privacy.dueOn", { date: formatDate(r.due_on, intl) })}
              </Badge>
            </div>
            <dl className="grid gap-x-6 gap-y-2 text-sm sm:grid-cols-2">
              <div>
                <dt className="text-muted">{t("privacy.form.requester")}</dt>
                <dd>
                  {r.purged ? t("privacy.purged") : [r.requester_name, r.requester_contact].filter(Boolean).join(" · ")}
                </dd>
              </div>
              <div>
                <dt className="text-muted">{t("privacy.form.receivedOn")}</dt>
                <dd>
                  {formatDate(r.received_on, intl)}
                  {r.channel && ` · ${r.channel}`}
                </dd>
              </div>
              <div>
                <dt className="text-muted">{t("privacy.handler")}</dt>
                <dd>{r.handler ?? "—"}</dd>
              </div>
              <div>
                <dt className="text-muted">{t("privacy.identity")}</dt>
                <dd>
                  {r.identity_verified_at
                    ? `${formatDateTime(r.identity_verified_at, intl)} · ${r.identity_method}`
                    : r.identity_required
                      ? t("privacy.identityPending")
                      : t("privacy.identityNotNeeded")}
                </dd>
              </div>
              {r.description && (
                <div className="sm:col-span-2">
                  <dt className="text-muted">{t("privacy.form.description")}</dt>
                  <dd className="whitespace-pre-line">{r.description}</dd>
                </div>
              )}
              {r.extended_on && (
                <div className="sm:col-span-2">
                  <dt className="text-muted">{t("privacy.extended")}</dt>
                  <dd>{r.extension_reason}</dd>
                </div>
              )}
              {r.response && (
                <div className="sm:col-span-2">
                  <dt className="text-muted">{t("privacy.response")}</dt>
                  <dd className="whitespace-pre-line">{r.response}</dd>
                </div>
              )}
              {r.rejection_reason && (
                <div className="sm:col-span-2">
                  <dt className="text-muted">{t("privacy.rejection")}</dt>
                  <dd>{r.rejection_reason}</dd>
                </div>
              )}
            </dl>
          </div>

          {can("find") && (
            <div className="card flex flex-col gap-3 p-4">
              <h2 className="font-semibold">{t("privacy.find.title")}</h2>
              <form className="flex flex-wrap items-end gap-2" method="get">
                <Field
                  id="f-email"
                  name="email"
                  type="email"
                  defaultValue={sp.email ?? email}
                  label={t("privacy.find.email")}
                />
                <Field id="f-phone" name="phone" defaultValue={sp.phone} label={t("privacy.find.phone")} />
                <Field
                  id="f-name"
                  name="name"
                  defaultValue={sp.name ?? r.requester_name}
                  label={t("privacy.find.name")}
                />
                <ConfirmButton className="btn-secondary h-9 text-sm">{t("privacy.find.search")}</ConfirmButton>
              </form>
              {found &&
                (found.length === 0 ? (
                  <EmptyState title={t("privacy.find.none")} />
                ) : (
                  <ul className="divide-y divide-line text-sm">
                    {found.map((f) => (
                      <li key={`${f.module}-${f.id}`} className="flex flex-wrap gap-2 py-2">
                        <Badge tone="info">{f.module}</Badge>
                        {f.link ? (
                          <Link href={f.link} className="text-brand hover:underline">
                            {f.label}
                          </Link>
                        ) : (
                          <span>{f.label}</span>
                        )}
                        <span className="text-muted">{f.kind}</span>
                      </li>
                    ))}
                  </ul>
                ))}
            </div>
          )}

          <div className="card flex flex-col gap-3 p-4">
            <h2 className="font-semibold">{t("privacy.notes")}</h2>
            {r.notes.length === 0 ? (
              <p className="text-sm text-muted">{t("privacy.noNote")}</p>
            ) : (
              <ul className="flex flex-col gap-2 text-sm">
                {r.notes.map((n) => (
                  <li key={n.id} className={n.automatic ? "text-muted" : ""}>
                    <span className="text-muted">
                      {formatDateTime(n.at, intl)} · {n.author ?? "—"} —{" "}
                    </span>
                    {n.text}
                  </li>
                ))}
              </ul>
            )}
            {can("note") && (
              <PrivacyForm path={`requests/${r.id}/notes`} label={t("privacy.addNote")} inline>
                <input
                  name="text"
                  aria-label={t("privacy.note")}
                  placeholder={t("privacy.note")}
                  className="input h-9 min-w-64 flex-1"
                />
              </PrivacyForm>
            )}
          </div>
        </section>

        <aside className="flex flex-col gap-4">
          {can("assign") && (
            <div className="card p-4">
              <PrivacyForm path={`requests/${r.id}/assign`} label={t("privacy.assign")}>
                <Select
                  picker
                  id="as-h"
                  name="handler_id"
                  required
                  defaultValue={r.handler_id ?? undefined}
                  label={t("privacy.handler")}
                  placeholder="—"
                  options={members.map((m) => ({ value: m.id, label: m.name }))}
                />
              </PrivacyForm>
            </div>
          )}
          {can("verify") && r.identity_required && !r.identity_verified_at && (
            <div className="card p-4">
              <PrivacyForm path={`requests/${r.id}/verify`} label={t("privacy.verify")}>
                <Field id="v-m" name="method" required label={t("privacy.form.method")} />
              </PrivacyForm>
            </div>
          )}
          {can("answer") && (
            <div className="card p-4">
              <PrivacyForm path={`requests/${r.id}/answer`} label={t("privacy.answer")} primary>
                <TextArea id="an-r" name="response" required rows={4} label={t("privacy.response")} />
              </PrivacyForm>
            </div>
          )}
          {can("extend") && !r.extended_on && (
            <div className="card p-4">
              <PrivacyForm path={`requests/${r.id}/extend`} label={t("privacy.extend")}>
                <Field
                  id="ex-d"
                  name="days"
                  type="number"
                  min={1}
                  max={refs.extension_days}
                  required
                  label={t("privacy.form.days")}
                />
                <Field id="ex-r" name="reason" required label={t("privacy.form.reason")} />
              </PrivacyForm>
            </div>
          )}
          {can("reject") && (
            <div className="card p-4">
              <PrivacyForm path={`requests/${r.id}/reject`} label={t("privacy.reject")} confirm={t("privacy.confirm")}>
                <Field id="rj-r" name="reason" required label={t("privacy.form.reason")} />
              </PrivacyForm>
            </div>
          )}
          {can("close") && (
            <div className="card p-4">
              <PrivacyForm path={`requests/${r.id}/close`} label={t("privacy.close")} />
            </div>
          )}
        </aside>
      </div>
    </>
  );
}
