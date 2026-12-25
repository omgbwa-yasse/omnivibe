import type { Metadata } from "next";
import Link from "next/link";

import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { currentEntity } from "@/lib/entity";
import { formatDate } from "@/lib/labels";
import { ACTION_TONE, actions, me } from "@/lib/ohs";

import { OhsTabs } from "../tabs";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("ohs.tabs.actions") };
}

/** F08 — corrective and preventive actions; each one is a task of module 12, its status follows the task. */
export default async function ActionsPage({ searchParams }: { searchParams: Promise<{ status?: string }> }) {
  const { status = "open" } = await searchParams;
  const { t, intl } = await getT();
  const entity = await currentEntity().catch(() => null);
  if (!entity) return <EmptyState title={t("errors.noEntity")} />;
  let rows, mine;
  try {
    [rows, mine] = await Promise.all([actions(entity.id, status === "all" ? undefined : status), me(entity.id)]);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  return (
    <>
      <ControlPanel crumbs={[{ label: t("ohs.title"), href: "/ohs" }, { label: t("ohs.tabs.actions") }]} />
      <OhsTabs current="/ohs/actions" rights={mine.rights} />
      <div className="space-y-3 p-4">
        <p className="text-sm text-muted">{t("ohs.actionsHint")}</p>
        <nav className="flex gap-2 text-sm">
          {["open", "done", "cancelled", "all"].map((x) => (
            <a
              key={x}
              href={`?status=${x}`}
              className={`rounded px-2 py-0.5 ${status === x ? "bg-brand-subtle text-brand" : "text-muted"}`}
            >
              {x === "all" ? t("ohs.all") : t(`ohs.actionStatus.${x}`)}
            </a>
          ))}
        </nav>
        <section className="card overflow-x-auto p-2">
          {rows.length === 0 ? (
            <p className="p-3 text-sm text-muted">{t("ohs.none")}</p>
          ) : (
            <table className="w-full text-sm">
              <thead className="text-left text-muted">
                <tr>
                  <th className="p-1.5">{t("ohs.action")}</th>
                  <th className="p-1.5">{t("ohs.origin")}</th>
                  <th className="p-1.5">{t("ohs.owner")}</th>
                  <th className="p-1.5">{t("ohs.dueOn")}</th>
                  <th className="p-1.5">{t("ohs.statusLabel")}</th>
                  <th className="p-1.5" />
                </tr>
              </thead>
              <tbody className="divide-y divide-line">
                {rows.map((a) => (
                  <tr key={a.id}>
                    <td className="p-1.5">
                      <span className="font-medium">{a.title}</span>{" "}
                      <span className="text-xs text-muted">{t(`ohs.actionKind.${a.kind}`)}</span>
                    </td>
                    <td className="p-1.5">
                      {t(`ohs.origins.${a.origin}`)} {a.origin_label}
                    </td>
                    <td className="p-1.5">{a.owner || "—"}</td>
                    <td className={`p-1.5 ${a.overdue ? "text-danger-text" : ""}`}>{formatDate(a.due_on, intl)}</td>
                    <td className="p-1.5">
                      <Badge tone={ACTION_TONE[a.status] ?? "neutral"}>{t(`ohs.actionStatus.${a.status}`)}</Badge>
                    </td>
                    <td className="p-1.5">
                      {a.task_id && (
                        <Link href={`/tasks/${a.task_id}`} className="text-brand underline">
                          {t("ohs.openTask")}
                        </Link>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </section>
      </div>
    </>
  );
}
