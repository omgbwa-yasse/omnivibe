import type { Metadata } from "next";
import Link from "next/link";

import { Field, TextArea } from "@/components/form";
import { SubmitForm } from "@/components/submit-form";
import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { currentEntity } from "@/lib/entity";
import { formatDate, formatDateTime } from "@/lib/labels";
import { APPLICATION_TONE, internal, me, OFFER_TONE } from "@/lib/recruitment";

import { applyInternal, refer } from "./actions";
import { RecruitmentTabs } from "./tabs";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("recruitment.title") };
}

/** Home: jury work (F11, F13), offers to approve (F14), internal openings and referral (F04, F07). */
export default async function RecruitmentHome() {
  const { t, intl } = await getT();
  const entity = await currentEntity().catch(() => null);
  if (!entity) return <EmptyState title={t("errors.noEntity")} />;
  let home, inside;
  try {
    [home, inside] = await Promise.all([me(entity.id), internal(entity.id)]);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  return (
    <>
      <ControlPanel crumbs={[{ label: t("recruitment.title") }]} />
      <RecruitmentTabs current="/recruitment" rights={home.rights} />
      <div className="space-y-4 p-4">
        <section aria-labelledby="jury" className="card space-y-2 p-4">
          <h2 id="jury" className="font-semibold">
            {t("recruitment.myInterviews")}
          </h2>
          {home.interviews.length === 0 ? (
            <p className="text-sm text-muted">{t("recruitment.none")}</p>
          ) : (
            <ul className="divide-y divide-line text-sm">
              {home.interviews.map((i) => (
                <li key={i.id} className="flex flex-wrap gap-3 py-1.5">
                  <span>{formatDateTime(i.starts_at, intl)}</span>
                  <Link className="text-brand underline" href={`/recruitment/applications/${i.application_id}`}>
                    {i.candidate}
                  </Link>
                  <span className="text-muted">
                    {i.opening} · {i.place || t(`recruitment.modes.${i.mode}`)}
                  </span>
                </li>
              ))}
            </ul>
          )}
          <h3 className="pt-2 font-semibold">{t("recruitment.toEvaluate")}</h3>
          {home.to_evaluate.length === 0 ? (
            <p className="text-sm text-muted">{t("recruitment.none")}</p>
          ) : (
            <ul className="text-sm">
              {home.to_evaluate.map((a) => (
                <li key={a.id}>
                  <Link className="text-brand underline" href={`/recruitment/applications/${a.id}`}>
                    {a.candidate}
                  </Link>{" "}
                  <span className="text-muted">— {a.opening}</span>
                </li>
              ))}
            </ul>
          )}
        </section>

        {home.rights.approve_offer && (
          <section aria-labelledby="approve" className="card space-y-2 p-4">
            <h2 id="approve" className="font-semibold">
              {t("recruitment.offersToApprove")}
            </h2>
            {home.offers_to_approve.length === 0 ? (
              <p className="text-sm text-muted">{t("recruitment.none")}</p>
            ) : (
              <ul className="text-sm">
                {home.offers_to_approve.map((o) => (
                  <li key={o.id} className="flex gap-3">
                    <Link className="text-brand underline" href={`/recruitment/applications/${o.application_id}`}>
                      {o.candidate}
                    </Link>
                    <span>
                      {Number(o.salary).toLocaleString(intl)} {o.currency}
                    </span>
                    <Badge tone={OFFER_TONE[o.status]}>{o.status_label}</Badge>
                  </li>
                ))}
              </ul>
            )}
          </section>
        )}

        {inside.employee && (
          <section aria-labelledby="internal" className="card space-y-3 p-4">
            <h2 id="internal" className="font-semibold">
              {t("recruitment.internalOpenings")}
            </h2>
            {inside.openings.length === 0 ? (
              <p className="text-sm text-muted">{t("recruitment.none")}</p>
            ) : (
              <ul className="space-y-3">
                {inside.openings.map((o) => (
                  <li key={o.id} className="rounded-md border border-line p-3">
                    <div className="flex flex-wrap items-center gap-3">
                      <strong>{o.title}</strong>
                      <span className="text-sm text-muted">
                        {o.unit} · {o.location || "—"}
                        {o.deadline ? ` · ${t("recruitment.deadline")} ${formatDate(o.deadline, intl)}` : ""}
                      </span>
                      <SubmitForm action={applyInternal} label={t("recruitment.applyInternal")} tone="secondary">
                        <input type="hidden" name="id" value={o.id} />
                      </SubmitForm>
                    </div>
                    {o.description && <p className="mt-1 whitespace-pre-line text-sm">{o.description}</p>}
                  </li>
                ))}
              </ul>
            )}
            {inside.applications.length > 0 && (
              <>
                <h3 className="font-semibold">{t("recruitment.myApplications")}</h3>
                <ul className="text-sm">
                  {inside.applications.map((a) => (
                    <li key={a.id} className="flex gap-3">
                      <span>{a.opening}</span>
                      <Badge tone={APPLICATION_TONE[a.status]}>{a.status_label}</Badge>
                      <span className="text-muted">{formatDate(a.created_at, intl)}</span>
                    </li>
                  ))}
                </ul>
              </>
            )}
            {inside.referable.length > 0 && (
              <>
                <h3 className="font-semibold">{t("recruitment.referSomeone")}</h3>
                <SubmitForm action={refer} label={t("recruitment.refer")}>
                  <label className="flex flex-col text-sm">
                    {t("recruitment.opening")}
                    <select name="id" className="input" required>
                      {inside.referable.map((o) => (
                        <option key={o.id} value={o.id}>
                          {o.number} — {o.title}
                        </option>
                      ))}
                    </select>
                  </label>
                  <Field name="last_name" label={t("recruitment.lastName")} required />
                  <Field name="first_names" label={t("recruitment.firstNames")} />
                  <Field name="email" type="email" label={t("recruitment.email")} />
                  <Field name="phone" label={t("recruitment.phone")} />
                  <TextArea name="note" label={t("recruitment.note")} className="w-full" />
                </SubmitForm>
              </>
            )}
          </section>
        )}
      </div>
    </>
  );
}
