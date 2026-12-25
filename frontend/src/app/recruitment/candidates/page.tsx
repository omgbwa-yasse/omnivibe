import type { Metadata } from "next";
import Link from "next/link";

import { Field, Select, TextArea } from "@/components/form";
import { SubmitForm } from "@/components/submit-form";
import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { currentEntity } from "@/lib/entity";
import { formatDate, formatDateTime } from "@/lib/labels";
import { APPLICATION_TONE, candidateDetail, candidates, fileUrl, lists, me } from "@/lib/recruitment";

import { addConsent, addToPool, markSent, saveCandidate } from "../actions";
import { RecruitmentTabs } from "../tabs";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("recruitment.tabs.candidates") };
}

/** F05, F06, F16, F21 — candidate search, file, consent, talent pools, personal data export. */
export default async function CandidatesPage({
  searchParams,
}: {
  searchParams: Promise<{ q?: string; pool?: string; id?: string }>;
}) {
  const { q, pool, id } = await searchParams;
  const { t, intl } = await getT();
  const entity = await currentEntity().catch(() => null);
  if (!entity) return <EmptyState title={t("errors.noEntity")} />;
  let rows, home, l, c;
  try {
    [rows, home, l, c] = await Promise.all([
      candidates(entity.id, q, pool),
      me(entity.id),
      lists(entity.id),
      id ? candidateDetail(id) : Promise.resolve(null),
    ]);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  return (
    <>
      <ControlPanel
        favorites
        crumbs={[{ label: t("recruitment.title"), href: "/recruitment" }, { label: t("recruitment.tabs.candidates") }]}
      />
      <RecruitmentTabs current="/recruitment/candidates" rights={home.rights} />
      <div className="grid gap-4 p-4 lg:grid-cols-2">
        <section className="space-y-3" aria-label={t("recruitment.tabs.candidates")}>
          <form className="card flex flex-wrap items-end gap-3 p-3" role="search">
            <Field name="q" label={t("recruitment.search")} defaultValue={q ?? ""} hint={t("recruitment.searchHint")} />
            <Select
              name="pool"
              label={t("recruitment.pool")}
              defaultValue={pool ?? ""}
              options={l.pools.map((p) => ({ value: p.id, label: p.name }))}
              placeholder={t("recruitment.all")}
            />
            <button className="btn btn-secondary" type="submit">
              {t("recruitment.filter")}
            </button>
          </form>
          {rows.length === 0 ? (
            <EmptyState title={t("recruitment.noCandidate")} />
          ) : (
            <ul className="card divide-y divide-line">
              {rows.map((r) => (
                <li key={r.id} className={`p-2 text-sm ${r.id === id ? "bg-brand-subtle" : ""}`}>
                  <Link
                    className="font-medium text-brand underline"
                    href={`?${new URLSearchParams({ ...(q ? { q } : {}), ...(pool ? { pool } : {}), id: r.id })}`}
                  >
                    {r.name}
                  </Link>{" "}
                  <span className="text-muted">
                    {r.email || r.phone} {r.city ? `· ${r.city}` : ""}{" "}
                    {r.internal ? `· ${t("recruitment.internal")}` : ""}
                  </span>
                </li>
              ))}
            </ul>
          )}
          <div className="flex flex-wrap items-center gap-3">
            <SubmitForm
              action={saveCandidate}
              label={t("recruitment.newCandidate")}
              className="mt-3 flex flex-wrap items-end gap-3"
            >
              <input type="hidden" name="entity_id" value={entity.id} />
              <Field name="last_name" label={t("recruitment.lastName")} required />
              <Field name="first_names" label={t("recruitment.firstNames")} />
              <Field name="email" type="email" label={t("recruitment.email")} />
              <Field name="phone" label={t("recruitment.phone")} />
              <Field name="city" label={t("recruitment.city")} />
              <Field name="confirm_not_duplicate" label={t("recruitment.confirmDuplicate")} />
            </SubmitForm>
            <p className="text-xs text-muted">{t("recruitment.n3Hint")}</p>
          </div>
        </section>

        {c && (
          <section className="card space-y-3 p-4" aria-labelledby="cdetail">
            <div className="flex flex-wrap items-center gap-3">
              <h2 id="cdetail" className="text-lg font-semibold">
                {c.name}
              </h2>
              <a
                className="ml-auto text-sm text-brand underline"
                href={fileUrl(`recruitment/candidates/${c.id}/export`)}
              >
                {t("recruitment.exportData")}
              </a>
            </div>
            <SubmitForm action={saveCandidate} label={t("recruitment.save")} tone="secondary">
              <input type="hidden" name="id" value={c.id} />
              <Field name="last_name" label={t("recruitment.lastName")} defaultValue={c.last_name} required />
              <Field name="first_names" label={t("recruitment.firstNames")} defaultValue={c.first_names} />
              <Field name="email" type="email" label={t("recruitment.email")} defaultValue={c.email} />
              <Field name="phone" label={t("recruitment.phone")} defaultValue={c.phone} />
              <Field name="city" label={t("recruitment.city")} defaultValue={c.city} />
              <TextArea name="notes" label={t("recruitment.notes")} defaultValue={c.notes ?? ""} className="w-full" />
            </SubmitForm>
            <h3 className="font-semibold">{t("recruitment.applications")}</h3>
            <ul className="text-sm">
              {(c.applications ?? []).map((a) => (
                <li key={a.id} className="flex flex-wrap gap-2">
                  <Link className="text-brand underline" href={`/recruitment/applications/${a.id}`}>
                    {a.opening_number} — {a.opening}
                  </Link>
                  <Badge tone={APPLICATION_TONE[a.status]}>{a.status_label}</Badge>
                  <span className="text-muted">{formatDate(a.created_at, intl)}</span>
                </li>
              ))}
            </ul>
            <h3 className="font-semibold">{t("recruitment.consents")}</h3>
            <ul className="text-sm">
              {(c.consents ?? []).map((x, i) => (
                <li key={i}>
                  {t(`recruitment.consentScopes.${x.scope}`)} · {formatDate(x.given_on, intl)} · {x.months}{" "}
                  {t("recruitment.months")} · {x.origin}
                </li>
              ))}
            </ul>
            <div className="flex flex-wrap items-end gap-3">
              <SubmitForm action={addConsent} label={t("recruitment.recordConsent")} tone="secondary">
                <input type="hidden" name="id" value={c.id} />
                <Select
                  name="scope"
                  label={t("recruitment.consentScope")}
                  options={["application", "pool"].map((sc) => ({
                    value: sc,
                    label: t(`recruitment.consentScopes.${sc}`),
                  }))}
                />
                <Field name="origin" label={t("recruitment.origin")} defaultValue="email" className="w-28" />
              </SubmitForm>
              <SubmitForm action={addToPool} label={t("recruitment.addToPool")} tone="secondary">
                <input type="hidden" name="id" value={c.id} />
                <Select
                  name="pool_id"
                  label={t("recruitment.pool")}
                  required
                  options={l.pools.map((p) => ({ value: p.id, label: p.name }))}
                />
              </SubmitForm>
            </div>
            {(c.pools ?? []).length > 0 && (
              <p className="text-sm">{t("recruitment.inPools", { pools: (c.pools ?? []).join(", ") })}</p>
            )}
            <p className="text-xs text-muted">{t("recruitment.retentionHint")}</p>
            <h3 className="font-semibold">{t("recruitment.messages")}</h3>
            <ul className="space-y-1 text-sm">
              {(c.messages ?? []).map((m) => (
                <li key={m.id} className="flex flex-wrap items-center gap-2">
                  <span className="text-xs text-muted">{formatDateTime(m.created_at, intl)}</span>
                  <span>{m.subject}</span>
                  <Badge tone={m.status === "sent" ? "success" : "warning"}>
                    {t(`recruitment.messageStatus.${m.status}`)}
                  </Badge>
                  {m.status === "queued" && (
                    <SubmitForm action={markSent} label={t("recruitment.markSent")} tone="secondary">
                      <input type="hidden" name="id" value={m.id} />
                    </SubmitForm>
                  )}
                </li>
              ))}
            </ul>
          </section>
        )}
      </div>
    </>
  );
}
