import type { Metadata } from "next";
import Link from "next/link";

import { ModuleIcon } from "@/components/module-icon";
import { ApiErrorState, Badge, ControlPanel } from "@/components/ui";
import { getT } from "@/i18n/server";
import { listModules, type ModuleRow } from "@/lib/api";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("modules.title") };
}

const KIND_TONE = {
  core: "brand",
  module: "neutral",
  addon: "info",
  country_pack: "success",
  compliance_pack: "warning",
} as const;

/** Module registry (module 3): what is loaded, in load order, with its dependency chain. */
export default async function ModulesPage({ searchParams }: { searchParams: Promise<{ focus?: string }> }) {
  const { focus } = await searchParams;
  const { t } = await getT();
  let modules: ModuleRow[];
  try {
    modules = await listModules();
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const cols = [
    ["number", "text-end"],
    ["module", "text-start"],
    ["kind", "text-start"],
    ["requires", "text-start"],
    ["depth", "text-end"],
    ["version", "text-end"],
  ] as const;

  return (
    <>
      <ControlPanel crumbs={[{ label: t("modules.title") }]}>
        <span className="text-sm text-muted tabular-nums">{t("modules.loaded", { count: modules.length })}</span>
      </ControlPanel>
      <div className="p-4">
        <div className="card overflow-x-auto">
          <table className="w-full">
            <thead className="sticky top-12 bg-gray-50 text-xs text-muted dark:bg-gray-900">
              <tr>
                {cols.map(([c, align]) => (
                  <th key={c} scope="col" className={`px-3 py-2 font-medium ${align}`}>
                    {t(`modules.col.${c}`)}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {modules.map((m) => (
                <tr
                  key={m.name}
                  id={m.name}
                  className={`border-t border-line hover:bg-gray-100 dark:hover:bg-gray-800 ${m.name === focus ? "bg-brand-subtle" : ""}`}
                >
                  <td className="px-3 py-2 text-end text-muted tabular-nums">{m.number ?? "—"}</td>
                  <td className="px-3 py-2">
                    <span className="flex items-center gap-2">
                      <ModuleIcon name={m.name} className="size-4 text-muted" />
                      <Link href={`/modules/${m.name}`} className="font-medium text-brand hover:underline">
                        {m.label}
                      </Link>
                      <code className="font-mono text-xs text-muted">{m.name}</code>
                    </span>
                  </td>
                  <td className="px-3 py-2">
                    <Badge tone={KIND_TONE[m.kind]}>{t(`modules.kind.${m.kind}`)}</Badge>
                  </td>
                  <td className="px-3 py-2 text-sm text-muted">{m.requires.join(", ") || "—"}</td>
                  <td className="px-3 py-2 text-end tabular-nums">{m.depth}</td>
                  <td className="px-3 py-2 text-end font-mono text-xs tabular-nums">{m.version}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </>
  );
}
