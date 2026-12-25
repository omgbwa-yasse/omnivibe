import type { Metadata } from "next";
import Link from "next/link";
import { ArrowDownLeft, ArrowUpRight, Lock, Plus, Search, TriangleAlert } from "lucide-react";

import { ApiErrorState, Badge, ControlPanel, EmptyState, Pager } from "@/components/ui";
import { getT } from "@/i18n/server";
import { Mail, paginate, type MailRow, type Page } from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";
import { MAIL_STATUS_TONE, formatDate } from "@/lib/labels";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("mail.title") };
}

type Search = { q?: string; page?: string; direction?: "in" | "out"; view?: "open" | "overdue" | "all" };

/** A11 — Mail register: the mail desk's daily screen (list page template). */
export default async function MailPage({ searchParams }: { searchParams: Promise<Search> }) {
  const sp = await searchParams;
  const { t, intl } = await getT();
  const view = sp.view ?? "open";
  const page = Math.max(1, Number.parseInt(sp.page ?? "1", 10) || 1);

  let result: Page<MailRow>;
  let entityName = "";
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    entityName = entity.name;
    // Serialized by outlet-orm's "django" strategy: ?entity=1&view=open&direction=in&q=…
    let query = Mail.where("entity", "=", entity.id);
    if (view !== "all") query = query.where("view", "=", view);
    if (sp.direction) query = query.where("direction", "=", sp.direction);
    if (sp.q) query = query.where("q", "=", sp.q);
    result = await paginate<MailRow>(query.orderBy("date", "desc").orderBy("number", "desc"), page);
  } catch (error) {
    return <ApiErrorState error={error instanceof NoEntity ? t("errors.noEntity") : error} />;
  }

  const href = (over: Partial<Search>) => {
    const p = new URLSearchParams();
    for (const [k, v] of Object.entries({ ...sp, ...over })) if (v) p.set(k, String(v));
    return `/mail?${p}`;
  };
  const status = (m: MailRow) => <Badge tone={MAIL_STATUS_TONE[m.status]}>{t(`mail.status.${m.status}`)}</Badge>;
  const dir = (m: MailRow) =>
    m.direction === "in" ? (
      <ArrowDownLeft className="size-3.5 text-muted" aria-label={t("mail.direction.in")} />
    ) : (
      <ArrowUpRight className="size-3.5 text-muted" aria-label={t("mail.direction.out")} />
    );
  const subject = (m: MailRow) => (
    <span className={`flex items-center gap-1.5 ${m.masked ? "text-muted italic" : ""}`}>
      {m.priority === "urgent" && <Badge tone="danger">{t("mail.priority.urgent")}</Badge>}
      {m.confidential && <Lock className="size-3.5 shrink-0 text-muted" aria-label={t("mail.confidential")} />}
      {m.subject}
    </span>
  );

  return (
    <>
      <ControlPanel
        favorites
        crumbs={[{ label: t("mail.title") }]}
        actions={
          <>
            <Link href="/mail/types" className="btn-secondary">
              {t("mail.circuit.types", { defaultValue: "Types de courrier" })}
            </Link>
            <Link href="/mail/new" className="btn-primary">
              <Plus className="size-4" aria-hidden /> {t("mail.register")}
            </Link>
          </>
        }
      >
        <form role="search" className="relative w-60">
          {view !== "open" && <input type="hidden" name="view" value={view} />}
          {sp.direction && <input type="hidden" name="direction" value={sp.direction} />}
          <label htmlFor="q" className="sr-only">
            {t("mail.searchLabel")}
          </label>
          <Search className="pointer-events-none absolute start-2 top-2 size-4 text-muted" aria-hidden />
          <input
            id="q"
            name="q"
            defaultValue={sp.q}
            type="search"
            placeholder={t("mail.searchPlaceholder")}
            className="input ps-8"
          />
        </form>
        <Pager {...result} href={(p) => href({ page: String(p) })} />
      </ControlPanel>

      <div className="flex flex-wrap items-center gap-2 px-4 pt-4">
        <nav aria-label={t("mail.views.label")} className="flex gap-1 rounded-lg border border-line bg-surface p-0.5">
          {(["open", "overdue", "all"] as const).map((v) => (
            <Link
              key={v}
              href={href({ view: v, page: undefined })}
              aria-current={view === v ? "page" : undefined}
              className={`rounded-md px-3 py-1 text-sm font-medium ${view === v ? "bg-brand text-white dark:text-gray-950" : "text-muted hover:text-fg"}`}
            >
              {t(`mail.views.${v}`)}
            </Link>
          ))}
        </nav>
        <nav
          aria-label={t("mail.directionLabel")}
          className="flex gap-1 rounded-lg border border-line bg-surface p-0.5"
        >
          {([undefined, "in", "out"] as const).map((d) => (
            <Link
              key={d ?? "both"}
              href={href({ direction: d, page: undefined })}
              aria-current={sp.direction === d ? "page" : undefined}
              className={`rounded-md px-3 py-1 text-sm font-medium ${sp.direction === d ? "bg-brand-subtle text-brand" : "text-muted hover:text-fg"}`}
            >
              {d ? t(`mail.direction.${d}`) : t("common.both")}
            </Link>
          ))}
        </nav>
        <span className="ms-auto text-sm text-muted">{entityName}</span>
      </div>

      <div className="p-4">
        {result.rows.length === 0 ? (
          <div className="card">
            <EmptyState
              title={view === "open" && !sp.q ? t("mail.empty.open") : t("mail.empty.filtered")}
              action={
                <Link href="/mail/new" className="btn-primary">
                  <Plus className="size-4" aria-hidden /> {t("mail.register")}
                </Link>
              }
            />
          </div>
        ) : (
          <>
            {/* Phones: one card per mail */}
            <ul className="card divide-y divide-line sm:hidden">
              {result.rows.map((m) => (
                <li key={m.id}>
                  <Link href={`/mail/${m.id}`} className="block px-4 py-3 hover:bg-gray-100 dark:hover:bg-gray-800">
                    <span className="mb-1 flex items-center gap-2 text-sm">
                      {dir(m)}
                      <span className="font-mono font-medium text-brand">{m.number}</span>
                      <span className="ms-auto">{status(m)}</span>
                    </span>
                    <span className="font-medium">{subject(m)}</span>
                    <span className="mt-0.5 flex flex-wrap gap-x-3 text-sm text-muted">
                      <span>{m.correspondent_name}</span>
                      <span className="tabular-nums">{formatDate(m.date, intl)}</span>
                      {m.due_on && (
                        <span className={m.overdue ? "font-medium text-danger-text dark:text-red-300" : ""}>
                          {t("mail.dueOn", { date: formatDate(m.due_on, intl) })}
                          {m.overdue && ` (${t("mail.overdueTag")})`}
                        </span>
                      )}
                    </span>
                  </Link>
                </li>
              ))}
            </ul>

            <div className="card hidden overflow-x-auto sm:block">
              <table className="w-full">
                <thead className="bg-gray-50 text-xs text-muted dark:bg-gray-900">
                  <tr>
                    {(["number", "date", "correspondent", "subject", "assignedTo", "due", "status"] as const).map(
                      (c) => (
                        <th key={c} scope="col" className="px-3 py-2 text-start font-medium">
                          {t(`mail.col.${c}`)}
                        </th>
                      ),
                    )}
                  </tr>
                </thead>
                <tbody>
                  {result.rows.map((m) => (
                    <tr key={m.id} className="border-t border-line hover:bg-gray-100 dark:hover:bg-gray-800">
                      <td className="px-3 py-2 whitespace-nowrap">
                        <Link
                          href={`/mail/${m.id}`}
                          className="inline-flex items-center gap-1.5 font-mono text-sm font-medium text-brand hover:underline"
                        >
                          {dir(m)} {m.number}
                        </Link>
                      </td>
                      <td className="px-3 py-2 text-sm whitespace-nowrap tabular-nums">{formatDate(m.date, intl)}</td>
                      <td className="px-3 py-2 text-sm">{m.correspondent_name}</td>
                      <td className="px-3 py-2">{subject(m)}</td>
                      <td className="px-3 py-2 text-sm text-muted">{m.assigned_unit_name ?? "—"}</td>
                      <td className="px-3 py-2 text-sm whitespace-nowrap tabular-nums">
                        {m.overdue ? (
                          <span className="inline-flex items-center gap-1 font-medium text-danger-text dark:text-red-300">
                            <TriangleAlert className="size-3.5" aria-hidden /> {formatDate(m.due_on, intl)}
                            <span className="sr-only">({t("mail.overdueTag")})</span>
                          </span>
                        ) : (
                          formatDate(m.due_on, intl)
                        )}
                      </td>
                      <td className="px-3 py-2">{status(m)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </>
        )}
      </div>
    </>
  );
}
