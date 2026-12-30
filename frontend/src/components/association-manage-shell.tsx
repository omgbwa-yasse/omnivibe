import Link from "next/link";
import {
  ArrowLeft,
  CalendarDays,
  CreditCard,
  FileText,
  HeartHandshake,
  UserCheck,
  UsersRound,
  Vote,
  type LucideIcon,
} from "lucide-react";

import { ControlPanel } from "@/components/ui";
import { areaLabel, listedIn, type ManageSchema } from "@/lib/association-manage";

const ICONS: Record<string, LucideIcon> = {
  members: UsersRound,
  finances: CreditCard,
  governance: Vote,
  life: CalendarDays,
  solidarity: HeartHandshake,
  documents: FileText,
};

/** Frame of the management screens of one association: one entry per area the member holds, its lists as tabs. */
export function AssociationManageShell({
  schema,
  slug,
  area,
  resource,
  crumb,
  en,
  children,
}: {
  schema: ManageSchema;
  slug: string;
  /** Current area, or "delegations". */
  area: string;
  resource?: string;
  crumb?: { label: string; href?: string }[];
  en: boolean;
  children: React.ReactNode;
}) {
  const portal = `/association/${slug}`;
  const tabs = area === "delegations" ? [] : listedIn(schema, area);
  const entry = (href: string, label: string, Icon: LucideIcon, active = false) => (
    <li key={href} className="shrink-0">
      <Link
        href={href}
        aria-current={active ? "page" : undefined}
        className={`flex min-h-10 items-center gap-2.5 rounded-lg px-2.5 py-2 text-sm font-medium whitespace-nowrap ${
          active ? "bg-brand/10 text-brand" : "hover:bg-muted/10"
        }`}
      >
        <Icon className="size-4 shrink-0" aria-hidden />
        {label}
      </Link>
    </li>
  );
  return (
    <>
      <ControlPanel
        crumbs={[
          { label: schema.association.name, href: portal },
          { label: en ? "Management" : "Gestion", href: crumb?.length ? `${portal}/manage` : undefined },
          ...(crumb ?? []),
        ]}
      />
      <main className="flex flex-col gap-4 p-4 lg:flex-row lg:items-start">
        <nav
          aria-label={en ? "Association management" : "Gestion de l’association"}
          className="card w-full shrink-0 p-3 lg:sticky lg:top-20 lg:w-64"
        >
          <ul className="flex gap-1 overflow-x-auto lg:flex-col">
            {schema.areas.map((a) =>
              entry(
                `${portal}/manage/${(listedIn(schema, a)[0] ?? schema.resources.find((r) => r.area === a))!.slug}`,
                areaLabel(a, en),
                ICONS[a] ?? FileText,
                a === area,
              ),
            )}
            {schema.can_delegate &&
              entry(
                `${portal}/manage/delegations`,
                en ? "Delegations" : "Délégations",
                UserCheck,
                area === "delegations",
              )}
          </ul>
          <ul className="mt-3 border-t border-line pt-3">
            {entry(portal, en ? "Back to my space" : "Retour à mon espace", ArrowLeft)}
          </ul>
        </nav>
        <div className="flex min-w-0 flex-1 flex-col gap-4">
          {tabs.length > 1 && (
            <nav className="flex gap-1 overflow-x-auto border-b border-line" aria-label={areaLabel(area, en)}>
              {tabs.map((r) => (
                <Link
                  key={r.slug}
                  href={`${portal}/manage/${r.slug}`}
                  aria-current={r.slug === resource ? "page" : undefined}
                  className={`-mb-px shrink-0 border-b-2 px-3 py-2 text-sm font-medium ${
                    r.slug === resource
                      ? "border-brand text-brand"
                      : "border-transparent text-muted hover:border-line hover:text-fg"
                  }`}
                >
                  {r.label_plural}
                </Link>
              ))}
            </nav>
          )}
          {children}
        </div>
      </main>
    </>
  );
}
