import Link from "next/link";

import { AppLogo } from "@/components/app-logo";
import { EmptyState } from "@/components/ui";
import { APP_ICONS } from "@/lib/app-icons";
import { MODULE_HREF } from "@/lib/module-routes";

export type ActivityRow = {
  id: number;
  app: string;
  model: string;
  action: "created" | "updated" | "deleted";
  object_id: string;
  label: string;
  entity: string;
  actor: string;
  created_at: string;
};
export type ActivityFeed = { apps: { app: string; count: number }[]; data: ActivityRow[] };

const ACTION = {
  fr: { created: "Créé", updated: "Modifié", deleted: "Supprimé" },
  en: { created: "Created", updated: "Changed", deleted: "Deleted" },
};
const TONE = { created: "text-success", updated: "text-brand", deleted: "text-danger" };

/** Where a click on a line of application `app` leads: its screen, or its generic /apps page. */
export const appHref = (app: string) => MODULE_HREF[app] ?? `/apps/${app}`;

/** Activity of every application in the person's organisations, grouped by application. */
export function ActivitySection({
  feed,
  current,
  names,
  lang,
  intl,
}: {
  feed: ActivityFeed;
  current?: string;
  names: Record<string, string>;
  lang: string;
  intl: string;
}) {
  const en = lang === "en";
  const when = new Intl.DateTimeFormat(intl, { dateStyle: "medium", timeStyle: "short" });
  const name = (a: string) => names[a] ?? a;
  const chip = (active: boolean) =>
    `inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-sm ${active ? "border-brand bg-brand-subtle font-medium text-brand" : "hover:border-brand"}`;
  return (
    <section aria-labelledby="activity" className="mt-2">
      <nav aria-label={en ? "Applications" : "Applications"} className="mb-3 flex flex-wrap gap-2">
        <Link
          href="/notifications?view=activity"
          className={chip(!current)}
          aria-current={!current ? "page" : undefined}
        >
          {en ? "All applications" : "Toutes les applications"}
        </Link>
        {feed.apps.map((a) => (
          <Link
            key={a.app}
            href={`/notifications?view=activity&app=${a.app}`}
            className={chip(current === a.app)}
            aria-current={current === a.app ? "page" : undefined}
          >
            {APP_ICONS.has(a.app) && <AppLogo name={a.app} className="size-5" />}
            {name(a.app)} <span className="text-muted">{a.count}</span>
          </Link>
        ))}
      </nav>
      <h2 id="activity" className="sr-only">
        {en ? "Activity" : "Activité"}
      </h2>
      {feed.data.length === 0 ? (
        <EmptyState title={en ? "No activity yet." : "Aucune activité pour l'instant."} />
      ) : (
        <ul className="divide-y divide-line rounded border border-line bg-surface">
          {feed.data.map((r) => (
            <li key={r.id}>
              <Link
                href={appHref(r.app)}
                className="flex items-start gap-3 px-4 py-3 hover:bg-gray-50 dark:hover:bg-gray-800"
              >
                {APP_ICONS.has(r.app) ? (
                  <AppLogo name={r.app} className="size-8" />
                ) : (
                  <span className="size-8 shrink-0 rounded bg-brand-subtle" aria-hidden />
                )}
                <span className="flex-1">
                  <span className={`me-2 text-sm font-medium ${TONE[r.action]}`}>
                    {ACTION[en ? "en" : "fr"][r.action]}
                  </span>
                  {r.label}
                  <span className="block text-sm text-muted">
                    {name(r.app)} · {r.entity}
                    {r.actor && ` · ${r.actor}`}
                  </span>
                </span>
                <time dateTime={r.created_at} className="text-sm text-muted">
                  {when.format(new Date(r.created_at))}
                </time>
              </Link>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
