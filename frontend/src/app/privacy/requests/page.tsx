import type { Metadata } from "next";
import Link from "next/link";

import { Field, Select, TextArea } from "@/components/form";
import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { NoEntity, currentEntity } from "@/lib/entity";
import { formatDate } from "@/lib/labels";
import { KINDS, STATUS_TONE, privacyRefs, subjectRequests, type PrivacyRefs, type RequestRow } from "@/lib/privacy";

import { PrivacyForm } from "../forms";
import { PrivacyTabs } from "../tabs";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("privacy.tabs.requests") };
}

type Search = { state?: "done" | "all"; scope?: "mine" };

/** F05–F08 — data subject requests: the DPO sees all, a handler only those assigned to them (RG14). */
export default async function RequestsPage({ searchParams }: { searchParams: Promise<Search> }) {
  const sp = await searchParams;
  const { t, intl } = await getT();
  let refs: PrivacyRefs;
  let rows: RequestRow[];
  let entityId: number;
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    entityId = entity.id;
    refs = await privacyRefs(entity.id);
    rows = (await subjectRequests(entity.id, sp.state ?? "open", sp.scope)).data;
  } catch (error) {
    return <ApiErrorState error={error instanceof NoEntity ? t("errors.noEntity") : error} />;
  }
  const r = refs.rights;
  const href = (over: Partial<Search>) => {
    const p = new URLSearchParams();
    for (const [k, v] of Object.entries({ ...sp, ...over })) if (v) p.set(k, String(v));
    return `/privacy/requests?${p}`;
  };
  const chip = (on: boolean) =>
    `rounded-md px-3 py-1 text-sm font-medium ${on ? "bg-brand-subtle text-brand" : "text-muted hover:text-fg"}`;
  return (
    <>
      <ControlPanel crumbs={[{ label: t("privacy.title"), href: "/privacy" }, { label: t("privacy.tabs.requests") }]} />
      <PrivacyTabs current="requests" handle={r.handle || r.manage} manage={r.manage || r.report} />
      <div className="px-4 pt-4">
        {r.manage && (
          <div className="flex flex-wrap items-center gap-3">
            <PrivacyForm path="requests" label={t("privacy.newRequest")} redirectTo="requests" primary>
              <input type="hidden" name="entity_id" value={entityId} />
              <Select
                id="nr-kind"
                name="kind"
                required
                label={t("privacy.form.kind")}
                placeholder="—"
                options={KINDS.map((k) => ({ value: k, label: t(`privacy.kind.${k}`) }))}
              />
              <Field id="nr-name" name="requester_name" required label={t("privacy.form.requester")} />
              <Field id="nr-contact" name="requester_contact" label={t("privacy.form.contact")} />
              <Field id="nr-channel" name="channel" label={t("privacy.form.channel")} />
              <Field id="nr-on" name="received_on" type="date" label={t("privacy.form.receivedOn")} />
              <TextArea id="nr-desc" name="description" rows={3} label={t("privacy.form.description")} />
            </PrivacyForm>
          </div>
        )}
      </div>
      <div className="grid gap-4 p-4">
        <section className="flex flex-col gap-3">
          <div className="flex flex-wrap gap-2">
            <nav
              aria-label={t("privacy.stateFilter")}
              className="flex gap-1 rounded-lg border border-line bg-surface p-0.5"
            >
              {([undefined, "done", "all"] as const).map((s) => (
                <Link key={s ?? "open"} href={href({ state: s })} className={chip(sp.state === s)}>
                  {t(`privacy.state.${s ?? "open"}`)}
                </Link>
              ))}
            </nav>
            {r.manage && (
              <nav
                aria-label={t("privacy.scopeFilter")}
                className="flex gap-1 rounded-lg border border-line bg-surface p-0.5"
              >
                {([undefined, "mine"] as const).map((s) => (
                  <Link key={s ?? "all"} href={href({ scope: s })} className={chip(sp.scope === s)}>
                    {t(`privacy.scope.${s ?? "all"}`)}
                  </Link>
                ))}
              </nav>
            )}
          </div>
          {rows.length === 0 ? (
            <div className="card">
              <EmptyState title={t("privacy.noRequest")} />
            </div>
          ) : (
            <ul className="card divide-y divide-line">
              {rows.map((x) => (
                <li key={x.id} className="flex flex-wrap items-start gap-3 px-4 py-3">
                  <div className="min-w-0 flex-1">
                    <Link href={`/privacy/requests/${x.id}`} className="font-medium text-brand hover:underline">
                      {x.number} · {t(`privacy.kind.${x.kind}`)}
                    </Link>
                    <p className="text-sm text-muted">
                      {x.purged ? t("privacy.purged") : x.requester_name}
                      {x.handler && ` · ${x.handler}`}
                    </p>
                  </div>
                  <div className="flex shrink-0 flex-wrap gap-2">
                    <Badge tone={x.overdue ? "danger" : "neutral"}>
                      {t("privacy.dueOn", { date: formatDate(x.due_on, intl) })}
                    </Badge>
                    <Badge tone={STATUS_TONE[x.status]}>{t(`privacy.requestStatus.${x.status}`)}</Badge>
                  </div>
                </li>
              ))}
            </ul>
          )}
        </section>
      </div>
    </>
  );
}
