import Link from "next/link";
import { Suspense } from "react";

import { FavoriteFilters } from "./favorite-filters";
import { redirect } from "next/navigation";
import {
  Check,
  ChevronLeft,
  ChevronRight,
  ChevronRight as Sep,
  CircleAlert,
  Inbox,
  type LucideIcon,
} from "lucide-react";

import { getT } from "@/i18n/server";
import { request, type Me } from "@/lib/api";
import { ApiForbiddenError, ApiUnauthorizedError } from "@/lib/outlet";

export { Badge } from "./badge";

/** Control panel: breadcrumb, primary action, search and pager (design.md §7). */
export function ControlPanel({
  crumbs,
  actions,
  children,
  favorites,
}: {
  crumbs: { label: string; href?: string }[];
  actions?: React.ReactNode;
  children?: React.ReactNode;
  /** List page: offer saved searches (favorites). */
  favorites?: boolean;
}) {
  return (
    <div data-control-panel className="flex flex-wrap items-center gap-3 border-b border-line bg-surface px-4 py-3">
      <nav aria-label="Breadcrumb" className="me-auto">
        <ol className="flex items-center gap-1 text-base">
          {crumbs.map((c, i) => (
            <li key={c.label} className="flex items-center gap-1">
              {i > 0 && <Sep className="size-3.5 text-muted rtl:rotate-180" aria-hidden />}
              {c.href ? (
                <Link href={c.href} className="text-brand hover:underline">
                  {c.label}
                </Link>
              ) : (
                <span aria-current="page" className="font-medium">
                  {c.label}
                </span>
              )}
            </li>
          ))}
        </ol>
      </nav>
      {children}
      {favorites && (
        <Suspense>
          <FavoriteFilters />
        </Suspense>
      )}
      {actions}
    </div>
  );
}

export async function Pager({
  page,
  pages,
  total,
  perPage,
  href,
}: {
  page: number;
  pages: number;
  total: number;
  perPage: number;
  href: (p: number) => string;
}) {
  const { t } = await getT();
  const from = total === 0 ? 0 : (page - 1) * perPage + 1;
  const to = Math.min(page * perPage, total);
  return (
    <div className="flex items-center gap-1 text-sm text-muted">
      <span className="tabular-nums">
        {from}–{to} / {total}
      </span>
      <PagerLink href={page > 1 ? href(page - 1) : undefined} label={t("common.previous")}>
        <ChevronLeft className="size-4 rtl:rotate-180" />
      </PagerLink>
      <PagerLink href={page < pages ? href(page + 1) : undefined} label={t("common.next")}>
        <ChevronRight className="size-4 rtl:rotate-180" />
      </PagerLink>
    </div>
  );
}

function PagerLink({ href, label, children }: { href?: string; label: string; children: React.ReactNode }) {
  if (!href)
    return (
      <span aria-disabled className="btn-secondary px-1.5 opacity-50" aria-label={label}>
        {children}
      </span>
    );
  return (
    <Link href={href} className="btn-secondary px-1.5" aria-label={label}>
      {children}
    </Link>
  );
}

/** Icon, one sentence, an optional hint on what to do, one primary action (design.md §6). */
export function EmptyState({ title, hint, action }: { title: string; hint?: string; action?: React.ReactNode }) {
  return (
    <div className="flex flex-col items-center gap-3 py-16 text-center">
      <Inbox className="size-10 text-gray-400" aria-hidden strokeWidth={1.5} />
      <p className="font-medium">{title}</p>
      {hint && <p className="max-w-md text-sm text-muted">{hint}</p>}
      {action}
    </div>
  );
}

/** Predefined filters shown at once (design.md §6.1); the rest go into a "More" menu. */
const MAX_FILTERS = 8;

/**
 * Row of predefined filters (chips). The active filter always stays visible; beyond
 * MAX_FILTERS, the others are listed in a "More" menu so the row stays readable (Hick).
 */
export function FilterChips({
  label,
  items,
  moreLabel,
}: {
  label: string;
  items: { key: string; label: string; href: string; on: boolean }[];
  moreLabel: string;
}) {
  let visible = items.slice(0, MAX_FILTERS);
  const active = items.find((i) => i.on);
  if (active && !visible.includes(active)) visible = [...visible.slice(0, MAX_FILTERS - 1), active];
  const rest = items.filter((i) => !visible.includes(i));
  const chip = (i: (typeof items)[number], inMenu = false) => (
    <Link
      key={i.key}
      href={i.href}
      aria-current={i.on ? "page" : undefined}
      className={`rounded-md px-3 py-1.5 text-sm font-medium whitespace-nowrap ${inMenu ? "block hover:bg-gray-100 dark:hover:bg-gray-800" : ""} ${i.on ? "bg-brand-subtle text-brand" : "text-muted hover:text-fg"}`}
    >
      {i.label}
    </Link>
  );
  return (
    <nav aria-label={label} className="flex w-fit flex-wrap gap-1 rounded-lg border border-line bg-surface p-0.5">
      {visible.map((i) => chip(i))}
      {rest.length > 0 && (
        <details className="relative">
          <summary className="cursor-pointer list-none rounded-md px-3 py-1.5 text-sm font-medium text-muted hover:text-fg">
            {moreLabel} ({rest.length})
          </summary>
          <div className="absolute start-0 z-20 mt-1 flex min-w-44 flex-col gap-0.5 rounded-md border border-line bg-surface p-1 shadow-md">
            {rest.map((i) => chip(i, true))}
          </div>
        </details>
      )}
    </nav>
  );
}

/**
 * Status bar of a record (design.md §6): chevron steps, the current one in brand colour.
 * Done steps carry a check so the state is not read from colour alone.
 */
export async function StatusBar({
  steps,
  current,
  label,
}: {
  steps: { value: string; label: string }[];
  current: string;
  /** Accessible name of the bar (default: "Steps"). */
  label?: string;
}) {
  const { t } = await getT();
  const at = steps.findIndex((s) => s.value === current);
  return (
    <ol aria-label={label ?? t("common.statusBar")} className="flex flex-wrap items-stretch text-sm">
      {steps.map((s, i) => {
        const state = i < at ? "done" : i === at ? "current" : "todo";
        return (
          <li
            key={s.value}
            aria-current={state === "current" ? "step" : undefined}
            className={`-ms-px flex items-center gap-1 border border-line px-3 py-1 first:ms-0 first:rounded-s-md last:rounded-e-md ${
              state === "current"
                ? "z-10 border-brand bg-brand font-medium text-white dark:text-gray-950"
                : state === "done"
                  ? "bg-surface text-gray-700 dark:text-gray-300"
                  : "bg-surface text-muted"
            }`}
          >
            {state === "done" && <Check className="size-3.5" aria-hidden />}
            {s.label}
          </li>
        );
      })}
    </ol>
  );
}

/** Stat buttons at the top of a record: a count and a link to the related documents. */
export function StatButtons({
  items,
}: {
  items: { label: string; count: number | string; href: string; icon?: LucideIcon }[];
}) {
  if (items.length === 0) return null;
  return (
    <div className="flex flex-wrap justify-end gap-2">
      {items.map(({ label, count, href, icon: Icon }) => (
        <Link
          key={href}
          href={href}
          className="flex min-w-28 items-center gap-2 rounded-md border border-line bg-surface px-3 py-1.5 hover:bg-gray-100 dark:hover:bg-gray-800"
        >
          {Icon && <Icon className="size-5 text-muted" aria-hidden />}
          <span className="flex flex-col leading-tight">
            <span className="font-semibold tabular-nums">{count}</span>
            <span className="text-xs text-muted">{label}</span>
          </span>
        </Link>
      ))}
    </div>
  );
}

/**
 * Shown when an API call fails. An expired or revoked session goes back to the login page;
 * a plain message (string) is shown as is; anything else is "server unreachable".
 */
export async function ApiErrorState({ error }: { error: unknown }) {
  if (error instanceof ApiUnauthorizedError) redirect("/login");
  const { t } = await getT();
  if (error instanceof ApiForbiddenError) {
    // 403: a missing right, or the second factor the organisation requires (module 2).
    const me = await request<Me>("GET", "/auth/me").catch(() => null);
    return (
      <div role="alert" className="m-4 flex gap-3 rounded-lg border border-line bg-warning-subtle p-4">
        <CircleAlert className="mt-0.5 size-5 shrink-0" aria-hidden />
        <div>
          <p className="font-medium">
            {me?.two_factor_setup_required ? t("security.requiredBanner") : t("errors.forbidden")}
          </p>
          {me?.two_factor_setup_required && (
            <Link href="/account/security" className="text-sm font-medium text-brand underline">
              {t("security.setupNow")}
            </Link>
          )}
        </div>
      </div>
    );
  }
  const isText = typeof error === "string";
  return (
    <div
      role="alert"
      className="m-4 flex gap-3 rounded-lg border border-danger/30 bg-danger-subtle p-4 text-danger-text dark:bg-danger/20 dark:text-red-200"
    >
      <CircleAlert className="mt-0.5 size-5 shrink-0" aria-hidden />
      <div>
        <p className="font-medium">{isText ? error : t("errors.api")}</p>
        {!isText && (
          <p className="text-sm">
            {t("errors.apiHelp")}{" "}
            {t("errors.detail", { message: error instanceof Error ? error.message : String(error) })}
          </p>
        )}
      </div>
    </div>
  );
}
