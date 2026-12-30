import Link from "next/link";

const TABS = [
  { key: "posts", href: "/marketing/social", fr: "Publications", en: "Posts" },
  { key: "comments", href: "/marketing/social/comments", fr: "Commentaires", en: "Comments" },
  { key: "calendar", href: "/marketing/calendar", fr: "Calendrier", en: "Calendar" },
  { key: "accounts", href: "/marketing/social/accounts", fr: "Comptes connectés", en: "Connected accounts" },
] as const;

export const NETWORK: Record<string, string> = {
  facebook: "Facebook",
  instagram: "Instagram",
  linkedin: "LinkedIn",
};

export function SocialTabs({
  current,
  en,
  toHandle = 0,
}: {
  current: "posts" | "comments" | "accounts";
  en: boolean;
  toHandle?: number;
}) {
  return (
    <nav aria-label={en ? "Social networks" : "Réseaux sociaux"} className="border-b border-line px-4">
      <ul className="flex flex-wrap gap-1 text-sm">
        {TABS.map((t) => (
          <li key={t.key}>
            <Link
              href={t.href}
              aria-current={t.key === current ? "page" : undefined}
              className={`inline-block border-b-2 px-3 py-2 ${t.key === current ? "border-brand font-medium text-brand" : "border-transparent text-muted hover:text-fg"}`}
            >
              {en ? t.en : t.fr}
              {t.key === "comments" && toHandle > 0 && (
                <span className="ml-1.5 rounded-full bg-brand-subtle px-1.5 text-xs text-brand tabular-nums">
                  {toHandle}
                </span>
              )}
            </Link>
          </li>
        ))}
      </ul>
    </nav>
  );
}
