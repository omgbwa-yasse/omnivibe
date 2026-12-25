import type { Metadata } from "next";
import Link from "next/link";

import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { currentEntity } from "@/lib/entity";
import { formatDateTime } from "@/lib/labels";
import { INCIDENT_TONE, incidents, KINDS, KIND_TONE, me } from "@/lib/ohs";

import { OhsTabs } from "../tabs";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("ohs.tabs.incidents") };
}

const STATUSES = ["open", "reported", "investigating", "actions", "closed", "dismissed"];

/** F04–F07 — incident register (registre des accidents), filters by status and kind. */
export default async function IncidentsPage({
  searchParams,
}: {
  searchParams: Promise<{ status?: string; kind?: string }>;
}) {
  const sp = await searchParams;
  const status = sp.status ?? "open";
  const { t, intl } = await getT();
  const entity = await currentEntity().catch(() => null);
  if (!entity) return <EmptyState title={t("errors.noEntity")} />;
  let rows, mine;
  try {
    [rows, mine] = await Promise.all([
      incidents(entity.id, { status: status === "all" ? undefined : status, kind: sp.kind }),
      me(entity.id),
    ]);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const link = (p: Record<string, string | undefined>) => {
    const q = new URLSearchParams();
    const merged = { status, kind: sp.kind, ...p };
    for (const [key, v] of Object.entries(merged)) if (v) q.set(key, v);
    return `?${q}`;
  };
  return (
    <>
      <ControlPanel
        crumbs={[{ label: t("ohs.title"), href: "/ohs" }, { label: t("ohs.tabs.incidents") }]}
        actions={
          mine.rights.declare ? (
            <Link href="/ohs#declare" className="btn btn-primary">
              {t("ohs.report.title")}
            </Link>
          ) : undefined
        }
      />
      <OhsTabs current="/ohs/incidents" rights={mine.rights} />
      <div className="space-y-3 p-4">
        <nav className="flex flex-wrap gap-2 text-sm" aria-label={t("ohs.statusLabel")}>
          {[...STATUSES, "all"].map((x) => (
            <a
              key={x}
              href={link({ status: x })}
              className={`rounded px-2 py-0.5 ${status === x ? "bg-brand-subtle text-brand" : "text-muted"}`}
            >
              {x === "all" ? t("ohs.all") : x === "open" ? t("ohs.openOnes") : t(`ohs.status.${x}`)}
            </a>
          ))}
          <span className="mx-2 text-line">|</span>
          {[undefined, ...KINDS].map((x) => (
            <a
              key={x ?? "any"}
              href={link({ kind: x ?? "" })}
              className={`rounded px-2 py-0.5 ${(sp.kind ?? "") === (x ?? "") ? "bg-brand-subtle text-brand" : "text-muted"}`}
            >
              {x ? t(`ohs.kinds.${x}`) : t("ohs.allKinds")}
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
                  <th className="p-1.5">{t("ohs.number")}</th>
                  <th className="p-1.5">{t("ohs.occurredAt")}</th>
                  <th className="p-1.5">{t("ohs.kind")}</th>
                  <th className="p-1.5">{t("ohs.titleField")}</th>
                  <th className="p-1.5">{t("ohs.site")}</th>
                  <th className="p-1.5">{t("ohs.statusLabel")}</th>
                  <th className="p-1.5">{t("ohs.declaration")}</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-line">
                {rows.map((i) => (
                  <tr key={i.id}>
                    <td className="p-1.5">
                      <Link href={`/ohs/incidents/${i.id}`} className="font-mono text-brand underline">
                        {i.number}
                      </Link>
                    </td>
                    <td className="p-1.5">{formatDateTime(i.occurred_at, intl)}</td>
                    <td className="p-1.5">
                      <Badge tone={KIND_TONE[i.kind] ?? "neutral"}>{t(`ohs.kinds.${i.kind}`)}</Badge>
                    </td>
                    <td className="p-1.5">{i.title}</td>
                    <td className="p-1.5">{[i.site, i.zone].filter(Boolean).join(" / ")}</td>
                    <td className="p-1.5">
                      <Badge tone={INCIDENT_TONE[i.status] ?? "neutral"}>{t(`ohs.status.${i.status}`)}</Badge>
                    </td>
                    <td className="p-1.5">
                      {!i.declarable ? (
                        <span className="text-muted">—</span>
                      ) : i.declared_on ? (
                        <Badge tone="success">{t("ohs.declared")}</Badge>
                      ) : (
                        <Badge tone={i.declaration_late ? "danger" : "warning"}>
                          {i.declaration_late ? t("ohs.declarationLate") : t("ohs.toDeclare")}{" "}
                          {i.declaration_due && formatDateTime(i.declaration_due, intl)}
                        </Badge>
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
