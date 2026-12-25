import type { Metadata } from "next";
import Link from "next/link";
import { Bot } from "lucide-react";

import { AiTabs, aiTitle } from "@/components/ai-tabs";
import { Field, Select, TextArea } from "@/components/form";
import { SubmitForm } from "@/components/submit-form";
import { ApiErrorState, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { request } from "@/lib/api";
import { currentEntity } from "@/lib/entity";

import { deleteAgent, runAgent, saveAgent } from "./actions";

type Agent = {
  id: number;
  name: string;
  instructions: string;
  frequency: string;
  frequency_label: string;
  handle: string;
  hour: number;
  weekday: number;
  weekday_label: string;
  is_active: boolean;
  next_run_at: string | null;
  last_run_at: string | null;
  last: { status: string; status_label: string; answer: string; conversation_id: number | null } | null;
};

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).locale === "en" ? "Scheduled agents" : "Agents programmés" };
}

const FREQ = [
  { value: "hourly", label: "Toutes les heures" },
  { value: "daily", label: "Chaque jour" },
  { value: "weekly", label: "Chaque semaine" },
  { value: "monthly", label: "Chaque mois (le 1er)" },
  { value: "manual", label: "Sur demande (quand on le tague)" },
];
const DAYS = ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche"].map((label, value) => ({
  value,
  label,
}));
const HOURS = Array.from({ length: 24 }, (_, h) => ({ value: h, label: `${h} h` }));

function AgentFields({ a, entityId }: { a?: Agent; entityId: number }) {
  return (
    <>
      <input type="hidden" name="entity" value={entityId} />
      {a && <input type="hidden" name="id" value={a.id} />}
      <Field name="name" label="Nom de l'agent" required defaultValue={a?.name} maxLength={80} />
      <Field
        name="handle"
        label="Identifiant pour le taguer"
        defaultValue={a?.handle}
        maxLength={40}
        hint="Écrivez « @identifiant » dans l'assistant, un canal ou un espace de travail. Vide : tiré du nom."
      />
      <TextArea
        name="instructions"
        label="Consigne"
        required
        rows={5}
        defaultValue={a?.instructions}
        hint="Ex. : « Liste les tâches en retard de mon service et propose une relance pour chacune. »"
      />
      <Select name="frequency" label="Fréquence" options={FREQ} defaultValue={a?.frequency ?? "daily"} />
      <Select name="hour" label="Heure" options={HOURS} defaultValue={a?.hour ?? 8} />
      <Select name="weekday" label="Jour (hebdomadaire)" options={DAYS} defaultValue={a?.weekday ?? 0} />
      <label className="flex items-center gap-2 text-sm">
        <input type="checkbox" name="is_active" defaultChecked={a ? a.is_active : true} /> Actif
      </label>
    </>
  );
}

/** Add-on ai_agents — standing instructions run on a schedule with the owner's rights; personal to each person. */
export default async function AgentsPage() {
  const { locale, intl } = await getT();
  const entity = await currentEntity().catch(() => null);
  if (!entity) return <ApiErrorState error="No entity" />;
  let agents: Agent[];
  try {
    agents = (await request<{ data: Agent[] }>("GET", `/ai_agents/agents?entity=${entity.id}`)).data;
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const when = new Intl.DateTimeFormat(intl, { dateStyle: "medium", timeStyle: "short" });
  const tone: Record<string, string> = { done: "text-success", waiting: "text-warning-text", failed: "text-danger" };
  return (
    <>
      <ControlPanel
        crumbs={[{ label: aiTitle(locale), href: "/assistant" }, { label: "Agents programmés" }]}
        actions={
          <SubmitForm action={saveAgent} label="Nouvel agent">
            <AgentFields entityId={entity.id} />
          </SubmitForm>
        }
      />
      <AiTabs current="agents" lang={locale} />
      <div className="mx-auto max-w-[1000px] p-4">
        <p className="mb-4 text-sm text-muted">
          Un agent exécute sa consigne à intervalle régulier, avec vos droits. Son compte rendu arrive dans une
          conversation et dans vos notifications ; toute modification qu&apos;il propose attend votre confirmation. Vos
          agents ne sont visibles que par vous.
        </p>
        {agents.length === 0 ? (
          <EmptyState title="Aucun agent pour l'instant. Créez-en un avec « Nouvel agent »." />
        ) : (
          <ul className="grid gap-3 md:grid-cols-2">
            {agents.map((a) => (
              <li key={a.id} className="card flex flex-col gap-2 p-4">
                <div className="flex items-center gap-2">
                  <Bot className="size-5 text-brand" aria-hidden />
                  <h2 className="flex-1 font-semibold">
                    {a.name}{" "}
                    <span className="font-mono text-xs font-normal text-brand" title="Taguez l'agent dans le chat">
                      @{a.handle}
                    </span>
                  </h2>
                  <span className={`text-xs ${a.is_active ? "text-success" : "text-muted"}`}>
                    {a.is_active ? "Actif" : "En pause"}
                  </span>
                </div>
                <p className="line-clamp-3 whitespace-pre-wrap text-sm">{a.instructions}</p>
                <dl className="grid grid-cols-2 gap-x-3 text-sm">
                  <dt>Fréquence</dt>
                  <dd>
                    {a.frequency_label}
                    {a.frequency === "weekly" && `, ${a.weekday_label}`}
                    {a.frequency !== "hourly" && a.frequency !== "manual" && ` à ${a.hour} h`}
                  </dd>
                  <dt>Prochaine exécution</dt>
                  <dd>{a.next_run_at ? when.format(new Date(a.next_run_at)) : "—"}</dd>
                </dl>
                {a.last && (
                  <div className="rounded border border-line bg-canvas p-2 text-sm">
                    <p className={`text-xs font-semibold ${tone[a.last.status] ?? ""}`}>
                      Dernier compte rendu · {a.last.status_label}
                      {a.last_run_at && ` · ${when.format(new Date(a.last_run_at))}`}
                    </p>
                    <p className="line-clamp-4 whitespace-pre-wrap">{a.last.answer}</p>
                    {a.last.conversation_id && (
                      <Link href={`/assistant?c=${a.last.conversation_id}`} className="text-brand hover:underline">
                        Ouvrir la conversation
                      </Link>
                    )}
                  </div>
                )}
                <div className="mt-auto flex flex-wrap gap-2">
                  <SubmitForm action={runAgent} label="Exécuter maintenant" tone="secondary" inline>
                    <input type="hidden" name="id" value={a.id} />
                  </SubmitForm>
                  <SubmitForm action={saveAgent} label="Modifier" tone="secondary">
                    <AgentFields a={a} entityId={entity.id} />
                  </SubmitForm>
                  <SubmitForm
                    action={deleteAgent}
                    label="Supprimer"
                    tone="secondary"
                    inline
                    confirm="Supprimer cet agent ?"
                  >
                    <input type="hidden" name="id" value={a.id} />
                  </SubmitForm>
                </div>
              </li>
            ))}
          </ul>
        )}
      </div>
    </>
  );
}
