import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { Check } from "lucide-react";

import { Field, Select } from "@/components/form";
import { ActionButtons } from "@/components/action-buttons";
import { SubmitForm } from "@/components/submit-form";
import { ApiErrorState, Badge, ControlPanel, StatusBar } from "@/components/ui";
import { flowSteps } from "@/lib/flows";
import { getT } from "@/i18n/server";
import { Unit, allRows, type UnitRow } from "@/lib/api";
import { ApiNotFoundError } from "@/lib/outlet";
import { orgTree } from "@/lib/core";
import { currentEntity } from "@/lib/entity";
import { employeeOverview, getEmployee, references } from "@/lib/hr";
import { formatDate } from "@/lib/labels";

import { Assignments, Career, CurrentContract, Documents, Family } from "./panels";
import { checkItem, contractAction, createContract, linkAccount, startExit } from "../actions";
import { usersList } from "@/lib/core";
import { ConfirmButton } from "@/components/confirm-button";

export async function generateMetadata({ params }: { params: Promise<{ id: string }> }): Promise<Metadata> {
  const { id } = await params;
  const e = await getEmployee(id).catch(() => null);
  return { title: e?.full_name ?? (await getT()).t("hr.title") };
}

const TABS = ["contracts", "file", "career", "checklists"] as const;

/** Employee file (record template): identity, contracts, career, documents, checklists, exit. */
export default async function EmployeePage({
  params,
  searchParams,
}: {
  params: Promise<{ id: string }>;
  searchParams: Promise<{ tab?: string }>;
}) {
  const { id } = await params;
  const sp = await searchParams;
  const tab = (TABS as readonly string[]).includes(sp.tab ?? "") ? sp.tab! : "contracts";
  const { t, intl } = await getT();
  const entity = await currentEntity().catch(() => null);
  let loaded;
  try {
    const [e, o] = await Promise.all([getEmployee(id), employeeOverview(id)]);
    const refs = entity
      ? await Promise.all(
          ["contract-types", "jobs", "exit-reasons"].map((p) => references(entity.id, p).catch(() => [])),
        )
      : [[], [], []];
    loaded = { e, o, refs };
  } catch (error) {
    if (error instanceof ApiNotFoundError) notFound();
    return <ApiErrorState error={error} />;
  }
  const { e, o, refs } = loaded;
  const [ctypes, jobs, reasons] = refs.map((r) => r.map((x) => ({ value: x.id, label: x.name ?? x.code ?? "" })));
  const can = (a: string) => e.allowed_actions.includes(a);
  const d = (v: string | null) => (v ? formatDate(v, intl) : "—");
  // « Mon espace » only works once the file is linked to the person's user account.
  const userId = (e as { user_id?: number | null }).user_id ?? null;
  const users = can("update") && entity ? ((await usersList(entity.id).catch(() => null))?.data ?? []) : [];
  const account = users.find((u) => u.id === userId);
  const units = entity
    ? await allRows<UnitRow>(Unit.where("entity", "=", entity.id).orderBy("name", "asc")).catch(() => [])
    : [];

  // Acting targets: each active unit, then each of its positions ("unit:position").
  const tree = entity ? await orgTree(entity.id).catch(() => null) : null;
  const positions = (tree?.units ?? [])
    .filter((u) => u.is_active)
    .flatMap((u) => [
      { value: `${u.id}:`, label: u.name },
      ...u.positions
        .filter((p) => p.is_active)
        .map((p) => ({ value: `${u.id}:${p.id}`, label: `${u.name} — ${p.title}` })),
    ]);

  return (
    <>
      <ControlPanel crumbs={[{ label: t("hr.title"), href: "/hr" }, { label: e.full_name }]} />
      <div className="overflow-x-auto border-b border-line bg-surface px-4 py-2">
        <StatusBar
          label={t("common.statusBar")}
          current={String(e.status)}
          steps={flowSteps("employee", String(e.status), (v) => t(`hr.status.${v}`))}
        />
      </div>
      <div className="grid gap-4 p-4 lg:grid-cols-3">
        <section aria-labelledby="identity" className="card p-4 lg:col-span-1">
          <h2 id="identity" className="mb-2 text-lg font-semibold">
            {e.full_name}
          </h2>
          <p className="mb-3 flex items-center gap-2 font-mono text-sm">{e.number} </p>
          <dl className="grid grid-cols-2 gap-x-3 gap-y-1 text-sm">
            <dt className="text-muted">{t("hr.fields.type")}</dt>
            <dd>{e.employee_type_name}</dd>
            <dt className="text-muted">{t("hr.fields.job")}</dt>
            <dd>{e.job_name ?? "—"}</dd>
            <dt className="text-muted">{t("hr.fields.unit")}</dt>
            <dd>{e.unit_name ?? "—"}</dd>
            <dt className="text-muted">{t("hr.fields.birthDate")}</dt>
            <dd>{d(e.birth_date)}</dd>
            <dt className="text-muted">{t("hr.fields.hiredOn")}</dt>
            <dd>{d(e.hired_on)}</dd>
            {e.left_on && (
              <>
                <dt className="text-muted">{t("hr.fields.leftOn")}</dt>
                <dd>{d(e.left_on)}</dd>
              </>
            )}
            <dt className="text-muted">{t("hr.fields.phone")}</dt>
            <dd>{e.phone || "—"}</dd>
            {e.social_security_number !== undefined && (
              <>
                <dt className="text-muted">{t("hr.fields.ssn")}</dt>
                <dd>{e.social_security_number || "—"}</dd>
              </>
            )}
          </dl>
        </section>

        <div className="flex flex-col gap-4 lg:col-span-2">
          <div className="flex flex-wrap items-center gap-3 text-sm">
            <span className="font-semibold">{t("hr.fields.account", { defaultValue: "Compte utilisateur" })} :</span>
            <span className={userId ? "" : "text-muted"}>
              {userId
                ? account
                  ? `${[account.first_name, account.last_name].filter(Boolean).join(" ") || account.username} (${account.username})`
                  : `#${userId}`
                : t("hr.noAccount", { defaultValue: "aucun — « Mon espace » reste vide pour ce salarié" })}
            </span>
            {can("update") && users.length > 0 && (
              <SubmitForm
                action={linkAccount}
                tone="secondary"
                label={t("hr.linkAccount", { defaultValue: "Modifier" })}
              >
                <input type="hidden" name="employee_id" value={e.id} />
                <Select
                  name="user_id"
                  label={t("hr.fields.account", { defaultValue: "Compte utilisateur" })}
                  defaultValue={userId ?? ""}
                  placeholder="—"
                  options={users.map((u) => ({
                    value: u.id,
                    label: `${[u.first_name, u.last_name].filter(Boolean).join(" ") || u.username} (${u.username})`,
                  }))}
                />
              </SubmitForm>
            )}
          </div>
          <nav
            aria-label={t("hr.tabs.file")}
            className="flex w-fit flex-wrap gap-1 rounded-lg border border-line bg-surface p-0.5"
          >
            {TABS.map((k) => (
              <Link
                key={k}
                href={`/hr/${e.id}?tab=${k}`}
                aria-current={tab === k ? "page" : undefined}
                className={`rounded-md px-3 py-1.5 text-sm font-medium ${tab === k ? "bg-brand-subtle text-brand" : "text-muted hover:text-fg"}`}
              >
                {t(`hr.fileTabs.${k}`)}
                {k === "checklists" && o.checklists.length > 0 ? ` (${o.checklists.length})` : ""}
              </Link>
            ))}
          </nav>
          {tab === "contracts" && (
            <>
              <section aria-labelledby="contracts" className="card p-4">
                <h2 id="contracts" className="mb-2 text-lg font-semibold">
                  {t("hr.contracts")}
                </h2>
                {o.contracts.length === 0 && <p className="text-sm text-muted">{t("hr.noContract")}</p>}
                <ul className="divide-y divide-line">
                  {o.contracts.map((c) => (
                    <li key={c.id} className="flex flex-wrap items-center gap-3 py-2 text-sm">
                      <span className="font-mono">{c.number}</span>
                      <span>
                        {c.contract_type_name} — {c.job_name} — {c.unit_name}
                      </span>
                      <span className="text-muted">
                        {d(c.starts_on)} → {d(c.ends_on)}
                      </span>
                      {c.base_salary !== undefined && (
                        <span className="tabular-nums">
                          {new Intl.NumberFormat(intl, { style: "currency", currency: c.currency }).format(
                            Number(c.base_salary),
                          )}
                        </span>
                      )}
                      <Badge tone={c.status === "active" ? "success" : "neutral"}>
                        {t(`hr.contractStatus.${c.status}`)}
                      </Badge>
                      {(c.status === "draft" || (c.status === "active" && c.probation_status === "running")) && (
                        <ActionButtons
                          action={contractAction}
                          hidden={{ id: String(c.id) }}
                          choices={[
                            ...(c.status === "draft" ? ["sign", "hire"] : []),
                            ...(c.probation_status === "running" ? ["confirm-probation"] : []),
                            ...(c.status === "draft" ? ["cancel"] : []),
                          ].map((a) => ({
                            value: a,
                            label: t(`hr.actions.${a === "confirm-probation" ? "confirmProbation" : a}`),
                          }))}
                        />
                      )}
                    </li>
                  ))}
                </ul>
                {can("add_contract") && (
                  <div className="mt-3">
                    <SubmitForm
                      tone="secondary"
                      action={createContract}
                      label={t("hr.newContract")}
                      className="mt-2 grid gap-3 sm:grid-cols-3"
                    >
                      <input type="hidden" name="employee_id" value={e.id} />
                      <Select name="contract_type_id" label={t("hr.fields.contractType")} required options={ctypes} />
                      <Select name="job_id" label={t("hr.fields.job")} required options={jobs} />
                      <Select
                        name="unit_id"
                        label={t("hr.fields.unit")}
                        required
                        options={units.map((u) => ({ value: u.id, label: u.name }))}
                      />
                      <Field name="starts_on" type="date" label={t("hr.fields.startsOn")} required />
                      <Field name="ends_on" type="date" label={t("hr.fields.endsOn")} />
                      <Field name="base_salary" type="number" step="0.01" label={t("hr.fields.salary")} required />
                      <Field
                        name="weekly_hours"
                        type="number"
                        step="0.5"
                        defaultValue="40"
                        label={t("hr.fields.hours")}
                        required
                      />
                    </SubmitForm>
                  </div>
                )}
              </section>

              {entity && <CurrentContract e={e} o={o} entityId={entity.id} />}
            </>
          )}
          {tab === "file" && (
            <>
              {entity && <Documents e={e} o={o} entityId={entity.id} />}
              <Family e={e} o={o} />
            </>
          )}
          {tab === "career" && (
            <>
              <section aria-labelledby="career" className="card p-4">
                <h2 id="career" className="mb-2 text-lg font-semibold">
                  {t("hr.career")}
                </h2>
                <Career e={e} o={o} units={units.map((u) => ({ value: u.id, label: u.name }))} jobs={jobs} />
                {can("start_exit") && e.status !== "left" && (
                  <div className="mt-3">
                    <SubmitForm
                      tone="secondary"
                      action={startExit}
                      label={t("hr.startExit")}
                      className="mt-2 grid gap-3 sm:grid-cols-3"
                    >
                      <input type="hidden" name="employee_id" value={e.id} />
                      <Select name="reason_id" label={t("hr.fields.exitReason")} required options={reasons} />
                      <Field name="effective_on" type="date" label={t("hr.fields.effectiveOn")} />
                      <Field name="motive" label={t("hr.fields.motive")} />
                    </SubmitForm>
                  </div>
                )}
              </section>
              <Assignments e={e} o={o} positions={positions} />
            </>
          )}
          {tab === "checklists" && (
            <>
              {o.checklists.map((run) => (
                <section key={run.id} aria-label={run.template_name} className="card p-4">
                  <h2 className="mb-2 text-lg font-semibold">{run.template_name}</h2>
                  <ul className="text-sm">
                    {run.items.map((it) => (
                      <li key={it.id} className="flex items-center gap-2 py-0.5">
                        {it.done_on ? (
                          <Check className="size-4 text-success-text" aria-label={t("hr.done")} />
                        ) : (
                          <form action={checkItem}>
                            <input type="hidden" name="id" value={it.id} />
                            <ConfirmButton className="btn-secondary h-8">{t("hr.check")}</ConfirmButton>
                          </form>
                        )}
                        {it.label} <span className="text-muted">{d(it.due_on)}</span>
                      </li>
                    ))}
                  </ul>
                </section>
              ))}

              {o.checklists.length === 0 && <p className="card p-4 text-sm text-muted">{t("common.nothingYet")}</p>}
            </>
          )}
        </div>
      </div>
    </>
  );
}
