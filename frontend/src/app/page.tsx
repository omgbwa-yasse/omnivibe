import { AppGrid } from "@/components/nav-links";
import { APPS, APP_GROUPS } from "@/lib/apps-catalog";
import { MODULE_HREF } from "@/lib/module-routes";
import { ApiErrorState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { listModules, modulesFor, type ModuleRow } from "@/lib/api";
import { currentEntity } from "@/lib/entity";

/** Interface label of a module (manifest labels are technical, in English). */
const APP_LABELS: Record<string, string> = {
  correspondence: "nav.mail",
  contacts: "nav.contacts",
  tasks: "nav.tasks",
  projects: "nav.projects",
  archives: "nav.archives",
  calendar: "nav.calendar",
};

/** Home: the app switcher of the current entity. */
export default async function Home() {
  const { t, intl } = await getT();
  let modules: ModuleRow[];
  try {
    const entity = await currentEntity();
    // Per entity: an app switched off in the Marketplace leaves the home page (its records are kept).
    modules = entity ? await modulesFor(entity.id) : await listModules();
  } catch (error) {
    return <ApiErrorState error={error} />;
  }

  // Modules 139 and 140 are managed inside the « Intelligence artificielle » app (module 8): no tile of their own.
  const apps = modules.filter(
    (m) =>
      (m.kind === "module" || m.name === "ai_assistant") &&
      m.name !== "ai_shell" &&
      m.name !== "ai_gateway" &&
      m.enabled !== false,
  );
  const catalog = new Set(APPS.map((a) => a.module));
  const catalogLabel = (name: string) => {
    const app = APPS.find((a) => a.module === name);
    return app && (intl.startsWith("fr") ? app.fr : app.en);
  };
  // A catalog group named like a manifest category (e.g. collaboration) joins that category instead of
  // showing a second block with the same title.
  const categories = new Set(apps.map((m) => m.category));
  const sector = new Set(APPS.filter((a) => !categories.has(a.group)).map((a) => a.module));
  const installed = new Set(modules.filter((m) => m.enabled !== false).map((m) => m.name));
  const groups = Object.groupBy(
    apps.filter((m) => !sector.has(m.name)),
    (m) => m.category || "other",
  );

  return (
    <div className="px-4 py-8">
      <AppGrid
        title={t("home.applications")}
        groups={[
          ...Object.entries(groups).map(([category, items]) => ({
            key: category,
            title: t(`home.categories.${category}`, { defaultValue: category }),
            apps: [
              ...items!.map((m) => ({
                name: m.name,
                label: APP_LABELS[m.name] ? t(APP_LABELS[m.name]) : (catalogLabel(m.name) ?? m.label),
                href:
                  m.enabled === false
                    ? null
                    : (MODULE_HREF[m.name] ?? (catalog.has(m.name) ? `/apps/${m.name}` : null)),
              })),
              // Statistics app: filters and exports of every module that has a dashboard (sits next to Dashboards).
              ...(items!.some((m) => m.name === "dashboards")
                ? [{ name: "statistics", label: t("nav.statistics"), href: "/statistics" }]
                : []),
            ],
          })),
          ...APP_GROUPS.filter((g) => !categories.has(g.id))
            .map((g) => ({
              key: `sector-${g.id}`,
              title: intl.startsWith("fr") ? g.fr : g.en,
              apps: APPS.filter((a) => a.group === g.id && installed.has(a.module)).map((a) => ({
                name: a.module,
                label: intl.startsWith("fr") ? a.fr : a.en,
                href: installed.has(a.module) ? `/apps/${a.module}` : null,
              })),
            }))
            .filter((g) => g.apps.length),
        ]}
      />{" "}
    </div>
  );
}
