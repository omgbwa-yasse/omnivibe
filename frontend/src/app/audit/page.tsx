import type { Metadata } from "next";
import Link from "next/link";
import { Download } from "lucide-react";

import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { auditLogins, auditLogs, type AuditLine, type LoginLine } from "@/lib/core";
import { currentEntity } from "@/lib/entity";
import { ConfirmButton } from "@/components/confirm-button";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("audit.title") };
}

type SP = { tab?: string; action?: string; q?: string; from?: string; to?: string; offset?: string; outcome?: string };

const OUTCOME_TONE: Record<string, "success" | "danger" | "info" | "warning"> = {
  success: "success",
  failure: "danger",
  "2fa_required": "info",
  "2fa_failure": "warning",
};

/** Module 6 — action journal (F01) and sign-in journal (F02) of the current entity. */
export default async function AuditPage({ searchParams }: { searchParams: Promise<SP> }) {
  const sp = await searchParams;
  const tab = sp.tab === "logins" ? "logins" : "actions";
  const { t, intl } = await getT();
  const entity = await currentEntity().catch(() => null);
  if (!entity) return <EmptyState title={t("org.noEntity")} />;
  const params = new URLSearchParams({ entity: String(entity.id), limit: "50", offset: sp.offset ?? "0" });
  for (const k of ["action", "q", "from", "to", "outcome"] as const) if (sp[k]) params.set(k, sp[k] as string);
  let rows: AuditLine[] | LoginLine[];
  let total: number;
  try {
    const page = tab === "logins" ? await auditLogins(params) : await auditLogs(params);
    rows = page.data;
    total = page.total;
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const when = new Intl.DateTimeFormat(intl, { dateStyle: "short", timeStyle: "medium" });
  const offset = Number(sp.offset ?? 0) || 0;
  const pageLink = (o: number) => {
    const q = new URLSearchParams(Object.entries(sp).filter(([, v]) => v) as [string, string][]);
    q.set("offset", String(o));
    return `/audit?${q}`;
  };
  const exportParams = new URLSearchParams(params);
  exportParams.delete("limit");
  exportParams.delete("offset");

  return (
    <>
      <ControlPanel
        crumbs={[{ label: t("audit.title") }]}
        actions={
          tab === "actions" ? (
            <a href={`/audit/export?${exportParams}`} className="btn-secondary">
              <Download className="size-4" aria-hidden /> {t("audit.export")}
            </a>
          ) : undefined
        }
      >
        <nav className="flex gap-3 text-sm" aria-label={t("audit.journals")}>
          <Link
            href="/audit"
            aria-current={tab === "actions" ? "page" : undefined}
            className="text-brand hover:underline"
          >
            {t("audit.actions")}
          </Link>
          <Link
            href="/audit?tab=logins"
            aria-current={tab === "logins" ? "page" : undefined}
            className="text-brand hover:underline"
          >
            {t("audit.logins")}
          </Link>
        </nav>
      </ControlPanel>
      <div className="p-4">
        <form className="mb-4 flex flex-wrap items-end gap-3 text-sm">
          {tab === "logins" && <input type="hidden" name="tab" value="logins" />}
          {tab === "actions" ? (
            <>
              <label className="flex flex-col gap-1">
                {t("audit.action")}
                <input name="action" defaultValue={sp.action} className="input" placeholder="org." />
              </label>
              <label className="flex flex-col gap-1">
                {t("common.search")}
                <input name="q" defaultValue={sp.q} className="input" />
              </label>
            </>
          ) : (
            <label className="flex flex-col gap-1">
              {t("audit.outcome")}
              <select name="outcome" defaultValue={sp.outcome ?? ""} className="input">
                <option value="">{t("common.all")}</option>
                {Object.keys(OUTCOME_TONE).map((o) => (
                  <option key={o} value={o}>
                    {t(`audit.outcomes.${o}`)}
                  </option>
                ))}
              </select>
            </label>
          )}
          <label className="flex flex-col gap-1">
            {t("audit.from")}
            <input type="date" name="from" defaultValue={sp.from} className="input" />
          </label>
          <label className="flex flex-col gap-1">
            {t("audit.to")}
            <input type="date" name="to" defaultValue={sp.to} className="input" />
          </label>
          <ConfirmButton className="btn-secondary">{t("audit.filter")}</ConfirmButton>
        </form>

        {rows.length === 0 ? (
          <EmptyState title={t("audit.empty")} />
        ) : (
          <table className="w-full rounded border border-line bg-surface text-sm">
            <thead className="text-muted">
              {tab === "actions" ? (
                <tr>
                  <th className="p-2 text-start">{t("audit.at")}</th>
                  <th className="p-2 text-start">{t("audit.actor")}</th>
                  <th className="p-2 text-start">{t("audit.action")}</th>
                  <th className="p-2 text-start">{t("audit.object")}</th>
                  <th className="p-2 text-start">{t("audit.details")}</th>
                </tr>
              ) : (
                <tr>
                  <th className="p-2 text-start">{t("audit.at")}</th>
                  <th className="p-2 text-start">{t("users.username")}</th>
                  <th className="p-2 text-start">{t("audit.outcome")}</th>
                  <th className="p-2 text-start">IP</th>
                  <th className="p-2 text-start">{t("audit.browser")}</th>
                </tr>
              )}
            </thead>
            <tbody className="divide-y divide-line">
              {tab === "actions"
                ? (rows as AuditLine[]).map((r) => (
                    <tr key={r.id} className="align-top">
                      <td className="p-2 whitespace-nowrap tabular-nums">{when.format(new Date(r.at))}</td>
                      <td className="p-2">{r.actor?.name ?? t("audit.system")}</td>
                      <td className="p-2 font-mono">{r.action}</td>
                      <td className="p-2 font-mono text-muted">
                        {r.object_type}:{r.object_id}
                      </td>
                      <td className="p-2">
                        {Object.keys(r.data).length > 0 && (
                          <code
                            className="block max-w-[420px] truncate font-mono text-xs"
                            title={JSON.stringify(r.data)}
                          >
                            {JSON.stringify(r.data)}
                          </code>
                        )}
                      </td>
                    </tr>
                  ))
                : (rows as LoginLine[]).map((r) => (
                    <tr key={r.id}>
                      <td className="p-2 whitespace-nowrap tabular-nums">{when.format(new Date(r.at))}</td>
                      <td className="p-2 font-mono">{r.username}</td>
                      <td className="p-2">
                        <Badge tone={OUTCOME_TONE[r.outcome] ?? "neutral"}>{t(`audit.outcomes.${r.outcome}`)}</Badge>
                      </td>
                      <td className="p-2 font-mono">{r.ip ?? "—"}</td>
                      <td className="max-w-[320px] truncate p-2 text-muted" title={r.user_agent}>
                        {r.user_agent}
                      </td>
                    </tr>
                  ))}
            </tbody>
          </table>
        )}
        <nav className="mt-3 flex items-center gap-3 text-sm" aria-label={t("audit.pages")}>
          <span className="text-muted">{t("audit.count", { count: total })}</span>
          {offset > 0 && (
            <Link href={pageLink(Math.max(0, offset - 50))} className="text-brand hover:underline">
              {t("common.previous")}
            </Link>
          )}
          {offset + 50 < total && (
            <Link href={pageLink(offset + 50)} className="text-brand hover:underline">
              {t("common.next")}
            </Link>
          )}
        </nav>
      </div>
    </>
  );
}
