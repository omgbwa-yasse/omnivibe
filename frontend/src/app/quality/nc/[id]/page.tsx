import type { Metadata } from "next";

import { ApiErrorState, ControlPanel, StatusBar } from "@/components/ui";
import { flowSteps } from "@/lib/flows";
import { getT } from "@/i18n/server";
import { entityMembers, type Member } from "@/lib/api";
import { formatDate } from "@/lib/labels";
import { nc as getNc, type NcDetail } from "@/lib/quality";

import { ActionList } from "../../action-list";
import { NcPanel } from "../../forms";

export async function generateMetadata({ params }: { params: Promise<{ id: string }> }): Promise<Metadata> {
  const { id } = await params;
  const n = await getNc(id).catch(() => null);
  return { title: n ? `${n.number} · ${n.title}` : (await getT()).t("quality.title") };
}

/** NC sheet (F04–F08): facts, analysis, actions, panel of what the reader may do. */
export default async function NcPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const { t, intl } = await getT();
  let n: NcDetail;
  let members: Member[] = [];
  try {
    n = await getNc(id);
    if (n.allowed_actions.includes("add_action")) members = await entityMembers(n.entity_id).catch(() => []);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const facts: [string, React.ReactNode][] = [
    [t("quality.form.source"), t(`quality.source.${n.source}`)],
    [t("quality.form.severity"), t(`quality.severity.${n.severity}`)],
    [t("quality.form.category"), n.category_label ?? "—"],
    [t("quality.form.process"), n.process_label ?? "—"],
    [t("quality.detectedOn"), formatDate(n.detected_on, intl)],
    [t("quality.reporter"), n.reporter_name],
    [t("quality.form.owner"), n.owner_name ?? "—"],
  ];
  if (n.customer) facts.push([t("quality.form.customer"), n.customer]);
  const analysis = (
    [
      [t("quality.form.correction"), n.correction],
      [t("quality.form.disposition"), n.disposition ? t(`quality.disposition.${n.disposition}`) : ""],
      [t("quality.form.method"), n.analysis_method ? t(`quality.method.${n.analysis_method}`) : ""],
      [t("quality.form.causes"), n.causes_5m.map((c) => t(`quality.cause.${c}`)).join(", ")],
      [t("quality.form.rootCause"), n.root_cause],
      [t("quality.form.customerResponse"), n.customer_response],
    ] as [string, string][]
  ).filter(([, v]) => v);
  return (
    <>
      <ControlPanel crumbs={[{ label: t("quality.title"), href: "/quality" }, { label: n.number }]} />
      <div className="overflow-x-auto border-b border-line bg-surface px-4 py-2">
        <StatusBar
          label={t("common.statusBar")}
          current={String(n.status)}
          steps={flowSteps("nonConformity", String(n.status), (v) => t(`quality.status.${v}`))}
        />
      </div>
      <div className="grid gap-4 p-4 lg:grid-cols-[1fr_22rem]">
        <div className="flex flex-col gap-4">
          <section className="card p-4">
            <div className="flex flex-wrap items-start justify-between gap-2">
              <h1 className="text-lg font-semibold">
                <span className="font-mono">{n.number}</span> · {n.title}
              </h1>
            </div>
            <dl className="mt-3 grid grid-cols-2 gap-x-4 gap-y-2 text-sm md:grid-cols-4">
              {facts.map(([k, v]) => (
                <div key={k}>
                  <dt className="text-muted">{k}</dt>
                  <dd>{v}</dd>
                </div>
              ))}
            </dl>
            {n.description && <p className="mt-3 text-sm whitespace-pre-line">{n.description}</p>}
            {n.cancel_reason && <p className="mt-3 text-sm text-muted">{n.cancel_reason}</p>}
          </section>
          {analysis.length > 0 && (
            <section className="card p-4" aria-labelledby="analysis">
              <h2 id="analysis" className="mb-2 font-medium">
                {t("quality.analysis")}
              </h2>
              <dl className="flex flex-col gap-2 text-sm">
                {analysis.map(([k, v]) => (
                  <div key={k}>
                    <dt className="text-muted">{k}</dt>
                    <dd className="whitespace-pre-line">{v}</dd>
                  </div>
                ))}
              </dl>
            </section>
          )}
          <section className="card px-4 pt-4" aria-labelledby="acts">
            <h2 id="acts" className="font-medium">
              {t("quality.tabs.actions")}
            </h2>
            {n.actions.length === 0 ? (
              <p className="py-3 text-sm text-muted">{t("quality.noActions")}</p>
            ) : (
              <ActionList rows={n.actions} t={t} intl={intl} />
            )}
          </section>
        </div>
        <aside className="card h-fit p-4">
          <NcPanel nc={n} members={members.map((m) => ({ value: m.id, label: m.name }))} />
        </aside>
      </div>
    </>
  );
}
