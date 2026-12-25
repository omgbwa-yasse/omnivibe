import type { Metadata } from "next";
import Link from "next/link";

import { ApiErrorState, ControlPanel } from "@/components/ui";
import { request } from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";

export const metadata: Metadata = { title: "Calendrier de contenu" };

type Item = {
  kind: "content" | "campaign";
  id: number;
  title: string;
  channel: string;
  date: string;
  time: string | null;
  status: string;
};
type Calendar = { start: string; days: number; items: Item[]; can_edit: boolean };

const CHANNEL: Record<string, string> = {
  facebook: "Facebook",
  instagram: "Instagram",
  linkedin: "LinkedIn",
  x: "X",
  tiktok: "TikTok",
  youtube: "YouTube",
  blog: "Blog",
  email: "Email",
  sms: "SMS",
  whatsapp: "WhatsApp",
  press: "Presse",
  print: "Imprimé",
  radio: "Radio",
  event: "Événement",
};
const STATUS: Record<string, string> = {
  idea: "Idée",
  draft: "Brouillon",
  in_review: "En relecture",
  approved: "Validé",
  published: "Publié",
  cancelled: "Annulé",
  to_approve: "À valider",
  scheduled: "Programmée",
  sent: "Envoyée",
};
const DAYS = ["lun.", "mar.", "mer.", "jeu.", "ven.", "sam.", "dim."];

const iso = (d: Date) =>
  `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;

/** F12 — month view of the content calendar: publications (all channels) and campaign sendings. */
export default async function ContentCalendar({ searchParams }: { searchParams: Promise<{ month?: string }> }) {
  const { month } = await searchParams;
  const now = new Date();
  const [y, m] = (month ?? `${now.getFullYear()}-${now.getMonth() + 1}`).split("-").map(Number);
  const first = new Date(y, m - 1, 1);
  const gridStart = new Date(first);
  gridStart.setDate(1 - ((first.getDay() + 6) % 7));
  let cal: Calendar;
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    cal = await request<Calendar>("GET", `/marketing/calendar?entity=${entity.id}&start=${iso(gridStart)}&days=42`);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const byDay = new Map<string, Item[]>();
  for (const it of cal.items) byDay.set(it.date, [...(byDay.get(it.date) ?? []), it]);
  const prev = new Date(y, m - 2, 1);
  const next = new Date(y, m, 1);
  const label = first.toLocaleDateString("fr-FR", { month: "long", year: "numeric" });
  const today = iso(now);
  return (
    <>
      <ControlPanel
        crumbs={[
          { label: "Applications", href: "/" },
          { label: "Marketing", href: "/apps/marketing" },
          { label: "Calendrier de contenu" },
        ]}
      />
      <div className="flex flex-col gap-3 p-4">
        <div className="flex flex-wrap items-center gap-2">
          <h1 className="mr-2 text-xl font-semibold first-letter:uppercase">{label}</h1>
          <Link
            className="btn-secondary"
            href={`/marketing/calendar?month=${prev.getFullYear()}-${prev.getMonth() + 1}`}
          >
            ← Mois précédent
          </Link>
          <Link
            className="btn-secondary"
            href={`/marketing/calendar?month=${next.getFullYear()}-${next.getMonth() + 1}`}
          >
            Mois suivant →
          </Link>
          {cal.can_edit && (
            <Link className="btn-primary ml-auto" href="/apps/marketing/contents">
              Publications
            </Link>
          )}
          <Link className="btn-secondary" href="/apps/marketing/campaigns">
            Campagnes
          </Link>
        </div>
        <div className="grid grid-cols-7 gap-px overflow-hidden rounded-lg border border-line bg-line text-sm">
          {DAYS.map((d) => (
            <div key={d} className="bg-surface px-2 py-1 text-xs font-medium text-muted uppercase">
              {d}
            </div>
          ))}
          {Array.from({ length: 42 }, (_, i) => {
            const d = new Date(gridStart);
            d.setDate(gridStart.getDate() + i);
            const key = iso(d);
            const items = byDay.get(key) ?? [];
            return (
              <div
                key={key}
                className={`min-h-24 bg-surface p-1 ${d.getMonth() !== m - 1 ? "opacity-50" : ""} ${key === today ? "ring-2 ring-brand ring-inset" : ""}`}
              >
                <div className="text-xs text-muted">{d.getDate()}</div>
                <ul className="flex flex-col gap-1">
                  {items.map((it) => (
                    <li key={`${it.kind}-${it.id}`}>
                      <Link
                        href={`/apps/marketing/${it.kind === "content" ? "contents" : "campaigns"}/${it.id}`}
                        title={`${CHANNEL[it.channel] ?? it.channel} · ${STATUS[it.status] ?? it.status}`}
                        className={`block truncate rounded px-1 py-0.5 text-xs ${it.kind === "campaign" ? "bg-brand text-white" : it.status === "published" ? "bg-success-subtle text-success-text" : "bg-brand-subtle text-brand"}`}
                      >
                        {it.time ? `${it.time.slice(0, 5)} ` : ""}
                        {CHANNEL[it.channel] ?? it.channel} · {it.title}
                      </Link>
                    </li>
                  ))}
                </ul>
              </div>
            );
          })}
        </div>
        <p className="text-xs text-muted">
          En couleur pleine : envois de campagnes. En clair : publications du calendrier (en vert une fois publiées).
        </p>
      </div>
    </>
  );
}
