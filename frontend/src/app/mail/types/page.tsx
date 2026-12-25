import Link from "next/link";
import type { Metadata } from "next";
import { Route } from "lucide-react";

import { ApiErrorState, Badge, ControlPanel } from "@/components/ui";
import { getT } from "@/i18n/server";
import { mailCircuits, request, type MailCircuitRow } from "@/lib/api";
import { currentEntity } from "@/lib/entity";

import { CircuitDialog } from "./circuit-form";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("mail.circuit.types", { defaultValue: "Types de courrier" }) };
}

/** Add-on « Routing workflow »: each mail type follows a circuit of the Workflows module. */
export default async function MailTypesPage() {
  const { t } = await getT();
  const entity = await currentEntity().catch(() => null);
  if (!entity) return <ApiErrorState error={t("errors.noEntity")} />;
  let circuits: MailCircuitRow[] = [];
  let workflows: { id: number; name: string; steps: number }[] = [];
  try {
    [circuits, { data: workflows }] = await Promise.all([
      mailCircuits(entity.id),
      request<{ data: { id: number; name: string; steps: number }[] }>(
        "GET",
        `/correspondence/workflows?entity=${entity.id}`,
      ),
    ]);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const direction = (d: string) =>
    d === "in"
      ? t("mail.direction.in")
      : d === "out"
        ? t("mail.direction.out")
        : t("mail.circuit.both", { defaultValue: "Arrivée et départ" });
  return (
    <>
      <ControlPanel
        crumbs={[
          { label: t("mail.title"), href: "/mail" },
          { label: t("mail.circuit.types", { defaultValue: "Types de courrier" }) },
        ]}
      />
      <section className="flex flex-col gap-4 p-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h1 className="flex items-center gap-2 text-2xl font-medium">
              <Route className="size-6" aria-hidden /> {t("mail.circuit.types", { defaultValue: "Types de courrier" })}
            </h1>
            <p className="text-sm text-muted">
              {t("mail.circuit.typesHint", {
                defaultValue:
                  "Un type de courrier suit un circuit du module Workflows : ses étapes passent de bureau en bureau, chacune avec son délai d'exécution.",
              })}
            </p>
          </div>
          <CircuitDialog entityId={entity.id} workflows={workflows} />
        </div>
        {workflows.length === 0 && (
          <p className="card p-4 text-sm">
            {t("mail.circuit.noWorkflow", {
              defaultValue: "Aucun circuit publié : créez d'abord un circuit dans Workflows (étapes, bureaux, délais).",
            })}{" "}
            <Link href="/apps/workflows/definitions" className="text-brand hover:underline">
              Workflows
            </Link>
          </p>
        )}
        <div className="card overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="text-start text-muted">
              <tr>
                <th className="p-3 text-start font-medium">{t("mail.circuit.code", { defaultValue: "Code" })}</th>
                <th className="p-3 text-start font-medium">{t("mail.circuit.name", { defaultValue: "Type" })}</th>
                <th className="p-3 text-start font-medium">{t("mail.circuit.direction", { defaultValue: "Sens" })}</th>
                <th className="p-3 text-start font-medium">
                  {t("mail.circuit.workflow", { defaultValue: "Circuit" })}
                </th>
                <th className="p-3 text-start font-medium">{t("mail.circuit.state", { defaultValue: "État" })}</th>
                <th className="p-3" />
              </tr>
            </thead>
            <tbody>
              {circuits.length === 0 ? (
                <tr>
                  <td colSpan={6} className="p-6 text-center text-muted">
                    {t("mail.circuit.empty", { defaultValue: "Aucun type de courrier pour l'instant." })}
                  </td>
                </tr>
              ) : (
                circuits.map((c) => (
                  <tr key={c.id} className="border-t border-line">
                    <td className="p-3 font-mono">{c.code}</td>
                    <td className="p-3 font-medium">{c.name}</td>
                    <td className="p-3">{direction(c.direction)}</td>
                    <td className="p-3">
                      {c.workflow} <span className="text-muted">· {c.steps} étape(s)</span>
                      {c.close_mail_when_done && (
                        <span className="text-muted">
                          {" "}
                          · {t("mail.circuit.closes", { defaultValue: "clôture le courrier" })}
                        </span>
                      )}
                    </td>
                    <td className="p-3">
                      <Badge tone={c.is_active ? "success" : "neutral"}>
                        {c.is_active
                          ? t("common.active", { defaultValue: "Actif" })
                          : t("common.inactive", { defaultValue: "Inactif" })}
                      </Badge>
                    </td>
                    <td className="p-3 text-end">
                      <CircuitDialog entityId={entity.id} workflows={workflows} circuit={c} />
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </section>
    </>
  );
}
