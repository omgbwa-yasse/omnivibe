import type { Metadata } from "next";

import { ApiErrorState, Badge, ControlPanel, StatusBar } from "@/components/ui";
import { flowSteps } from "@/lib/flows";
import { getT } from "@/i18n/server";
import { PRIORITY_TONE, fieldRefs, intervention, type FieldRefs, type InterventionDetail } from "@/lib/field";
import { formatDate, formatDateTime } from "@/lib/labels";

import { OfflineBar } from "../offline";
import { ActionPanel } from "../panel";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("field.title") };
}

/** Sheet of an intervention: site, schedule, report, proof, visits, and the allowed actions. */
export default async function InterventionPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const { t, intl } = await getT();
  let i: InterventionDetail;
  let refs: FieldRefs;
  try {
    i = await intervention(id);
    refs = await fieldRefs(i.entity_id);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const dt = (v: string | null) => (v ? formatDateTime(v, intl) : "—");
  const map =
    i.site.latitude && i.site.longitude
      ? `https://www.openstreetmap.org/?mlat=${i.site.latitude}&mlon=${i.site.longitude}#map=17/${i.site.latitude}/${i.site.longitude}`
      : null;
  const row = (label: string, value: React.ReactNode) => (
    <div className="grid gap-y-0.5 sm:grid-cols-[10rem_1fr] gap-2 py-1 text-sm">
      <dt className="text-muted">{label}</dt>
      <dd>{value}</dd>
    </div>
  );
  return (
    <>
      <ControlPanel crumbs={[{ label: t("field.title"), href: "/field" }, { label: i.number }]} />
      <div className="overflow-x-auto border-b border-line bg-surface px-4 py-2">
        <StatusBar
          label={t("common.statusBar")}
          current={String(i.status)}
          steps={flowSteps("field", String(i.status), (v) => t(`field.status.${v}`))}
        />
      </div>
      <div className="grid gap-4 p-4 lg:grid-cols-[1fr_24rem]">
        <div className="flex flex-col gap-4">
          <section className="card p-4">
            <div className="flex flex-wrap items-start gap-2">
              <h1 className="flex-1 text-lg font-semibold">
                <span className="font-mono">{i.number}</span> · {i.title}
              </h1>
              <Badge tone={PRIORITY_TONE[i.priority]}>{t(`field.priority.${i.priority}`)}</Badge>
            </div>
            {i.description && <p className="mt-2 whitespace-pre-line text-sm">{i.description}</p>}
            <dl className="mt-3">
              {row(t("field.form.customer"), i.customer_name)}
              {i.invoice_ref && row(t("field.invoiced"), i.invoice_ref)}
              {row(t("field.form.type"), i.type_label)}
              {row(t("field.requester"), i.requester_name ?? "—")}
              {i.wanted_by && row(t("field.form.wantedBy"), formatDate(i.wanted_by, intl))}
              {row(t("field.form.technician"), i.technician_name ?? "—")}
              {i.scheduled_start && row(t("field.slot"), `${dt(i.scheduled_start)} → ${dt(i.scheduled_end)}`)}
              {i.attempts > 0 && row(t("field.attemptsLabel"), i.attempts)}
              {i.cancel_reason && row(t("field.form.cancelReason"), i.cancel_reason)}
            </dl>
          </section>
          <section className="card p-4">
            <h2 className="mb-2 font-medium">{t("field.site.title")}</h2>
            <dl>
              {row(t("field.site.name"), i.site.name)}
              {row(t("field.site.city"), i.site.city || "—")}
              {i.site.masked ? (
                <p className="text-sm text-muted">{t("field.site.masked")}</p>
              ) : (
                <>
                  {row(t("field.site.address"), i.site.address || "—")}
                  {row(
                    t("field.site.phone"),
                    i.site.phone || i.site.customer_phone ? (
                      <a className="text-brand hover:underline" href={`tel:${i.site.phone || i.site.customer_phone}`}>
                        {i.site.phone || i.site.customer_phone}
                      </a>
                    ) : (
                      "—"
                    ),
                  )}
                  {i.site.access_notes && row(t("field.site.access"), i.site.access_notes)}
                  {map &&
                    row(
                      t("field.site.map"),
                      <a className="text-brand hover:underline" href={map} target="_blank" rel="noreferrer">
                        {t("field.site.openMap")}
                      </a>,
                    )}
                </>
              )}
            </dl>
          </section>
          {(i.arrived_at || i.finished_at) && (
            <section className="card p-4">
              <h2 className="mb-2 font-medium">{t("field.execution")}</h2>
              <dl>
                {row(t("field.departure"), dt(i.travel_started_at))}
                {row(
                  t("field.arrival"),
                  <>
                    {dt(i.arrived_at)} {i.arrived_far && <Badge tone="warning">{t("field.far")}</Badge>}
                  </>,
                )}
                {row(t("field.end"), dt(i.finished_at))}
                {i.times.travel_minutes !== null && row(t("field.travelTime"), `${i.times.travel_minutes} min`)}
                {i.times.work_minutes !== null && row(t("field.workTime"), `${i.times.work_minutes} min`)}
              </dl>
              {i.report && (
                <>
                  <h3 className="mt-3 text-sm font-medium">{t("field.form.report")}</h3>
                  <p className="whitespace-pre-line text-sm">{i.report}</p>
                </>
              )}
              {i.finished_at && i.checklist.length > 0 && (
                <ul className="mt-3 text-sm">
                  {i.checklist.map((p) => (
                    <li key={p.key}>
                      {p.label} :{" "}
                      <strong>
                        {p.answer === true ? t("field.yes") : p.answer === false ? t("field.no") : (p.answer ?? "—")}
                      </strong>
                    </li>
                  ))}
                </ul>
              )}
              {i.parts.length > 0 && (
                <table className="mt-3 w-full text-sm">
                  <caption className="text-left font-medium">{t("field.parts")}</caption>
                  <tbody>
                    {i.parts.map((p) => (
                      <tr key={p.id} className="border-t border-line">
                        <td className="py-1">{p.label}</td>
                        <td className="text-right tabular-nums">{p.quantity}</td>
                        <td className="text-right tabular-nums">{p.unit_cost ?? "—"}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}
              {i.finished_at && (
                <div className="mt-3 text-sm">
                  {i.signed_at ? (
                    <>
                      <p>{t("field.signedBy", { name: i.signed_by, date: dt(i.signed_at) })}</p>
                      {i.signature_image && (
                        // eslint-disable-next-line @next/next/no-img-element -- data URL stored with the report
                        <img
                          src={i.signature_image}
                          alt={t("field.form.signature")}
                          className="mt-1 h-24 rounded border border-line bg-white"
                        />
                      )}
                    </>
                  ) : i.customer_absent_reason ? (
                    <p>{t("field.absent", { reason: i.customer_absent_reason })}</p>
                  ) : null}
                  <p className="mt-1 break-all font-mono text-xs text-muted">SHA-256 {i.report_hash}</p>
                </div>
              )}
            </section>
          )}
          {i.visits.length > 0 && (
            <section className="card p-4">
              <h2 className="mb-2 font-medium">{t("field.visits")}</h2>
              <ul className="text-sm">
                {i.visits.map((v) => (
                  <li key={v.at} className="py-1">
                    {dt(v.at)} · {v.technician} ·{" "}
                    <Badge tone={v.outcome === "done" ? "success" : "warning"}>{t(`field.outcome.${v.outcome}`)}</Badge>{" "}
                    {v.reason} {v.comment && `— ${v.comment}`}
                  </li>
                ))}
              </ul>
            </section>
          )}
        </div>
        <aside className="flex h-fit flex-col gap-3">
          <OfflineBar />
          <div className="card p-4">
            <ActionPanel i={i} refs={refs} />
          </div>
          {i.allowed_actions.length === 0 && <p className="text-sm text-muted">{t("field.noAction")}</p>}
        </aside>
      </div>
    </>
  );
}
