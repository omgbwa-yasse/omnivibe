import type { Metadata } from "next";

import { ApiErrorState, Badge, ControlPanel, StatusBar } from "@/components/ui";
import { flowSteps } from "@/lib/flows";
import { getT } from "@/i18n/server";
import { entityMembers, type Member } from "@/lib/api";
import { formatDate } from "@/lib/labels";
import { review as getReview, type ReviewDetail } from "@/lib/quality";

import { ReviewSteps } from "../../forms";

export async function generateMetadata({ params }: { params: Promise<{ id: string }> }): Promise<Metadata> {
  const { id } = await params;
  const r = await getReview(id).catch(() => null);
  return { title: r?.title ?? (await getT()).t("quality.tabs.reviews") };
}

/** F09 — inputs (§9.3.2, frozen once held), conclusions and decisions (§9.3.3). */
export default async function ReviewPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const { t, intl } = await getT();
  let r: ReviewDetail;
  let members: Member[] = [];
  try {
    r = await getReview(id);
    if (r.can_review) members = await entityMembers(r.entity_id).catch(() => []);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const i = r.inputs;
  const figures: [string, string | number][] = [
    [t("quality.review.in.ncCreated"), i.nonconformities.created],
    [t("quality.review.in.ncOpen"), i.nonconformities.open],
    [t("quality.review.in.ncClosure"), i.nonconformities.avg_closure_days ?? "—"],
    [t("quality.review.in.cost"), i.nonconformities.cost],
    [t("quality.review.in.complaints"), i.complaints.received],
    [t("quality.review.in.overdue"), i.actions.overdue],
    [t("quality.review.in.effectiveness"), i.actions.effectiveness === null ? "—" : `${i.actions.effectiveness} %`],
  ];
  const period = t("quality.review.period", {
    start: formatDate(r.period_start, intl),
    end: formatDate(r.period_end, intl),
  });
  return (
    <>
      <ControlPanel crumbs={[{ label: t("quality.tabs.reviews"), href: "/quality/reviews" }, { label: r.title }]} />
      <div className="overflow-x-auto border-b border-line bg-surface px-4 py-2">
        <StatusBar
          label={t("common.statusBar")}
          current={String(r.status)}
          steps={flowSteps("review", String(r.status), (v) => t(`quality.review.status.${v}`))}
        />
      </div>
      <div className="grid gap-4 p-4 lg:grid-cols-[1fr_22rem]">
        <div className="flex flex-col gap-4">
          <section className="card p-4">
            <div className="flex flex-wrap items-start justify-between gap-2">
              <h1 className="text-lg font-semibold">{r.title}</h1>
            </div>
            <p className="text-sm text-muted">
              {formatDate(r.held_on, intl)} · {period}
            </p>
            {r.participants && <p className="mt-2 text-sm whitespace-pre-line">{r.participants}</p>}
          </section>
          <section className="card p-4" aria-labelledby="inputs">
            <h2 id="inputs" className="mb-1 font-medium">
              {t("quality.review.inputs")}
            </h2>
            <p className="mb-3 text-xs text-muted">
              {t(r.status === "held" ? "quality.review.frozen" : "quality.review.live")}
            </p>
            <dl className="grid grid-cols-2 gap-3 md:grid-cols-4">
              {figures.map(([k, v]) => (
                <div key={k}>
                  <dt className="text-sm text-muted">{k}</dt>
                  <dd className="text-xl font-semibold tabular-nums">{v}</dd>
                </div>
              ))}
            </dl>
            {i.objectives.length > 0 && (
              <table className="mt-4 w-full text-sm">
                <caption className="mb-1 text-left font-medium">{t("quality.review.in.objectives")}</caption>
                <tbody className="divide-y divide-line">
                  {i.objectives.map((o) => (
                    <tr key={`${o.process}-${o.objective}`}>
                      <th scope="row" className="py-1 pr-3 text-left font-normal">
                        {o.process} · {o.objective}
                      </th>
                      <td className="py-1 pr-3 tabular-nums">
                        {o.value === null ? "—" : Number(o.value)} / {Number(o.target)} {o.unit}
                      </td>
                      <td className="py-1">
                        {o.achieved !== null && (
                          <Badge tone={o.achieved ? "success" : "danger"}>
                            {t(o.achieved ? "quality.achieved" : "quality.missed")}
                          </Badge>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </section>
          {r.conclusions && (
            <section className="card p-4">
              <h2 className="mb-1 font-medium">{t("quality.form.conclusions")}</h2>
              <p className="text-sm whitespace-pre-line">{r.conclusions}</p>
            </section>
          )}
          <section className="card p-4" aria-labelledby="decisions">
            <h2 id="decisions" className="mb-2 font-medium">
              {t("quality.review.decisionsTitle")}
            </h2>
            {r.decisions.length === 0 ? (
              <p className="text-sm text-muted">{t("quality.review.noDecision")}</p>
            ) : (
              <ul className="flex flex-col gap-2 text-sm">
                {r.decisions.map((d) => (
                  <li key={d.id} className="flex flex-wrap items-center justify-between gap-2">
                    <span>{d.text}</span>
                    {d.action_number && (
                      <Badge tone="info">
                        {d.action_number} · {t(`quality.actionStatus.${d.action_status}`)}
                      </Badge>
                    )}
                  </li>
                ))}
              </ul>
            )}
          </section>
        </div>
        {r.can_review && (
          <aside className="card h-fit p-4">
            <ReviewSteps
              id={r.id}
              draft={r.status === "draft"}
              participants={r.participants}
              members={members.map((m) => ({ value: m.id, label: m.name }))}
            />
          </aside>
        )}
      </div>
    </>
  );
}
