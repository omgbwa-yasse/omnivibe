import Link from "next/link";

/** « Intelligence artificielle » (modules 8, 139, 140). Day-to-day use stays in the assistant; everything that is
 *  configuration lives under Settings, with its own tabs — the assistant no longer sends people to settings. */
const USE = [
  { key: "chat", href: "/assistant", fr: "Conversations", en: "Conversations" },
  { key: "memory", href: "/assistant/memory", fr: "Ma mémoire", en: "My memory" },
  { key: "skills", href: "/assistant/skills", fr: "Skills", en: "Skills" },
  { key: "agents", href: "/assistant/agents", fr: "Agents programmés", en: "Scheduled agents" },
] as const;

const SETTINGS = [
  {
    key: "providers",
    href: "/assistant/settings",
    fr: "Fournisseurs, modèles et profils",
    en: "Providers, models and profiles",
  },
  { key: "coverage", href: "/assistant/coverage", fr: "Accès par module", en: "Access per module" },
  { key: "mentions", href: "/settings/ai_gateway", fr: "Mentions et passerelle", en: "Mentions and gateway" },
  {
    key: "memory_settings",
    href: "/settings/ai_assistant",
    fr: "Réglages assistant et mémoire",
    en: "Assistant and memory settings",
  },
  { key: "console", href: "/settings/ai_shell", fr: "Politiques et clés MCP", en: "Policies and MCP keys" },
  { key: "diagnostic", href: "/ai-shell", fr: "Diagnostic", en: "Diagnostic" },
] as const;

export type AiTab = (typeof USE)[number]["key"] | (typeof SETTINGS)[number]["key"];
export const AI_SETTINGS = SETTINGS;
/** Settings pages of the generic /settings/<module> screen that belong to the AI settings tabs. */
export const AI_SETTINGS_MODULE: Record<string, AiTab> = {
  ai_gateway: "mentions",
  ai_assistant: "memory_settings",
  ai_shell: "console",
};

export function AiTabs({ current, lang }: { current: AiTab; lang: string }) {
  const settings = SETTINGS.some((t) => t.key === current);
  const tabs = settings ? SETTINGS : USE;
  const label = settings
    ? lang === "en"
      ? "Artificial intelligence settings"
      : "Paramètres de l'intelligence artificielle"
    : lang === "en"
      ? "Artificial intelligence"
      : "Intelligence artificielle";
  return (
    <nav aria-label={label} className="border-b border-line px-4">
      <ul className="flex flex-wrap gap-1 text-sm">
        {tabs.map((tab) => (
          <li key={tab.key}>
            <Link
              href={tab.href}
              aria-current={tab.key === current ? "page" : undefined}
              className={`inline-block border-b-2 px-3 py-2 ${tab.key === current ? "border-brand font-medium text-brand" : "border-transparent text-muted hover:text-fg"}`}
            >
              {lang === "en" ? tab.en : tab.fr}
            </Link>
          </li>
        ))}
      </ul>
    </nav>
  );
}

export const aiTitle = (lang: string) => (lang === "en" ? "Artificial intelligence" : "Intelligence artificielle");

/** Breadcrumb of an AI settings page: Settings › Artificial intelligence › page. */
export const aiSettingsCrumbs = (lang: string, page: string, settingsLabel: string) => [
  { label: settingsLabel, href: "/settings" },
  { label: aiTitle(lang), href: "/assistant/settings" },
  { label: page },
];
