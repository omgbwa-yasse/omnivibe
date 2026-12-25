import type { Metadata } from "next";
import Link from "next/link";

import { ApiErrorState, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { myActivities, type ThreadActivity } from "@/lib/collab";
import { currentEntity } from "@/lib/entity";

export const metadata: Metadata = { title: "Mes activités" };

const KINDS: Record<string, [string, string]> = {
  todo: ["À faire", "To do"],
  call: ["Appel", "Call"],
  meeting: ["Réunion", "Meeting"],
  email: ["E-mail", "E-mail"],
  upload: ["Document à fournir", "Document to provide"],
};

/** The user's open activities in every application (core collaboration), late first. */
export default async function MyActivitiesPage() {
  const { locale } = await getT();
  const en = locale === "en";
  let rows: ThreadActivity[];
  try {
    const entity = await currentEntity().catch(() => null);
    rows = await myActivities(entity?.id);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const groups: [string, ThreadActivity[]][] = [
    [en ? "Late" : "En retard", rows.filter((a) => a.late)],
    [en ? "Today" : "Aujourd'hui", rows.filter((a) => a.today)],
    [en ? "Coming" : "À venir", rows.filter((a) => !a.late && !a.today)],
  ];
  const fmt = new Intl.DateTimeFormat(en ? "en-GB" : "fr-FR", { dateStyle: "medium" });
  return (
    <>
      <ControlPanel crumbs={[{ label: en ? "My activities" : "Mes activités" }]} />
      <div className="flex flex-col gap-4 p-4">
        {rows.length === 0 ? (
          <EmptyState title={en ? "Nothing planned for you." : "Aucune activité prévue pour vous."} />
        ) : (
          groups
            .filter(([, list]) => list.length)
            .map(([title, list]) => (
              <section key={title} className="card p-4" aria-label={title}>
                <h2 className="mb-2 font-semibold">
                  {title} <span className="font-normal text-muted">({list.length})</span>
                </h2>
                <ul className="divide-y divide-line text-sm">
                  {list.map((a) => (
                    <li key={a.id} className="flex flex-wrap items-center gap-2 py-2">
                      <span className="w-28 text-muted">{fmt.format(new Date(a.due_date))}</span>
                      <span className="rounded bg-brand-subtle px-1.5 text-xs text-brand">
                        {KINDS[a.kind]?.[en ? 1 : 0] ?? a.kind}
                      </span>
                      {a.endpoint ? (
                        <Link href={`/apps/${a.endpoint}/${a.res_id}`} className="text-brand hover:underline">
                          {a.summary}
                        </Link>
                      ) : (
                        <span>{a.summary}</span>
                      )}
                    </li>
                  ))}
                </ul>
              </section>
            ))
        )}
      </div>
    </>
  );
}
