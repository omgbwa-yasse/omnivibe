import type { Metadata } from "next";
import { Microscope } from "lucide-react";

import { AddonButton } from "@/components/addon-button";
import { Badge } from "@/components/badge";
import { ApiErrorState, ControlPanel } from "@/components/ui";
import { API_URL, request } from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";

export const metadata: Metadata = { title: "Automates de laboratoire" };

type Analyzer = {
  id: number;
  name: string;
  protocol: "hl7" | "astm";
  active: boolean;
  codes: string;
  last_seen: string | null;
  inbox: string | null;
  token: string | null;
};
type Msg = {
  id: number;
  analyzer: string;
  channel: string;
  status: "ok" | "partial" | "error";
  status_label: string;
  samples: string[];
  filled: number;
  problems: string[];
  received_at: string;
};
type Data = {
  provider: string;
  manager: boolean;
  analyzers: Analyzer[];
  messages: Msg[];
  waiting: { id: number; number: string; patient: string; missing: number; tests: number }[];
};

const PAGE = "/laboratory/analyzers";
const TONE = { ok: "success", partial: "warning", error: "danger" } as const;
const CHANNEL: Record<string, string> = { http: "HTTP", mllp: "MLLP", screen: "écran", demo: "démonstration" };

/** Add-on laboratory_analyzers: analysers, their code mapping and the messages they sent. */
export default async function AnalyzersPage() {
  let data: Data;
  let entity: number;
  try {
    const e = await currentEntity();
    if (!e) throw new NoEntity();
    entity = e.id;
    data = await request("GET", `/laboratory_analyzers/overview?entity=${entity}`);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const when = new Intl.DateTimeFormat("fr-FR", { dateStyle: "short", timeStyle: "short" });
  const demo = data.provider === "demo";
  return (
    <>
      <ControlPanel
        crumbs={[
          { label: "Applications", href: "/" },
          { label: "Laboratoire", href: "/apps/laboratory" },
          { label: "Automates" },
        ]}
      />
      <div className="mx-auto flex w-full max-w-5xl flex-col gap-4 p-4">
        <h1 className="flex items-center gap-2 text-xl font-semibold">
          <Microscope size={20} aria-hidden /> Automates de laboratoire
        </h1>
        <p className="text-sm text-muted">
          Les résultats des automates (HL7 ou ASTM) remplissent les demandes dont le numéro est celui de
          l&apos;échantillon. Le technicien passe ensuite la demande en « Résultats saisis » et le biologiste valide
          comme d&apos;habitude.
        </p>

        <section className="flex flex-col gap-2">
          <h2 className="font-medium">Automates</h2>
          {data.analyzers.length === 0 && <p className="text-sm text-muted">Aucun automate déclaré.</p>}
          {data.analyzers.map((a) => (
            <div key={a.id} className="card flex flex-col gap-2 p-3">
              <div className="flex flex-wrap items-center gap-2">
                <span className="font-medium">{a.name}</span>
                <span className="text-sm text-muted">
                  {a.protocol === "hl7" ? "HL7 v2" : "ASTM"} ·{" "}
                  {a.last_seen ? `dernier message le ${when.format(new Date(a.last_seen))}` : "aucun message reçu"}
                </span>
                <span className="flex-1" />
                <Badge tone={a.active ? "success" : "neutral"}>{a.active ? "Actif" : "Désactivé"}</Badge>
              </div>
              {a.inbox && (
                <p className="break-all text-xs text-muted">
                  Adresse HTTP pour le middleware : <code>{`${API_URL}${a.inbox.replace("/api/v1", "")}`}</code> ·
                  en-tête <code>Authorization: Bearer {a.token}</code>
                  {a.protocol === "hl7" && (
                    <>
                      {" "}
                      · MLLP : <code>python manage.py lab_mllp_listen --analyzer {a.id} --port 2575</code>
                    </>
                  )}
                </p>
              )}
              {data.manager && (
                <AddonButton
                  path="/laboratory_analyzers/analyzers"
                  page={PAGE}
                  fields={{ entity, id: a.id }}
                  label="Enregistrer"
                  ok="Automate enregistré."
                >
                  <label className="flex flex-col gap-1 text-sm">
                    Codes de l&apos;automate (code automate = code du catalogue, un par ligne)
                    <textarea name="codes" defaultValue={a.codes} rows={3} className="input w-72 font-mono text-xs" />
                  </label>
                </AddonButton>
              )}
              <div className="flex flex-wrap gap-2">
                {demo && (
                  <AddonButton
                    path={`/laboratory_analyzers/analyzers/${a.id}/demo`}
                    page={PAGE}
                    fields={{ entity }}
                    label="Simuler un passage sur l'automate"
                    ok="Résultats reçus."
                    primary
                  />
                )}
                {data.manager && (
                  <AddonButton
                    path={`/laboratory_analyzers/analyzers/${a.id}/token`}
                    page={PAGE}
                    fields={{ entity }}
                    label="Changer le jeton"
                    ok="Nouveau jeton créé : reportez-le dans le middleware."
                  />
                )}
              </div>
              <AddonButton
                path={`/laboratory_analyzers/analyzers/${a.id}/paste`}
                page={PAGE}
                fields={{ entity }}
                label="Traiter ce message"
                ok="Message traité."
              >
                <label className="flex flex-col gap-1 text-sm">
                  Coller un message reçu de l&apos;automate
                  <textarea name="message" rows={2} required className="input w-96 font-mono text-xs" />
                </label>
              </AddonButton>
            </div>
          ))}
          {data.manager && (
            <AddonButton
              path="/laboratory_analyzers/analyzers"
              page={PAGE}
              fields={{ entity }}
              label="Ajouter l'automate"
              ok="Automate ajouté."
            >
              <label className="flex items-center gap-1 text-sm">
                Nom
                <input name="name" required className="input" placeholder="Mindray BC-5150" />
              </label>
              <label className="flex items-center gap-1 text-sm">
                Protocole
                <select name="protocol" className="input">
                  <option value="hl7">HL7 v2</option>
                  <option value="astm">ASTM</option>
                </select>
              </label>
            </AddonButton>
          )}
        </section>

        <section className="flex flex-col gap-2">
          <h2 className="font-medium">Demandes prélevées en attente de résultats</h2>
          {data.waiting.length === 0 && <p className="text-sm text-muted">Aucune.</p>}
          <ul className="flex flex-wrap gap-2">
            {data.waiting.map((r) => (
              <li key={r.id} className="card px-3 py-2 text-sm">
                <a href={`/apps/laboratory/requests/${r.id}`} className="font-medium underline">
                  {r.number}
                </a>{" "}
                {r.patient} · {r.missing} résultat(s) manquant(s) sur {r.tests}
              </li>
            ))}
          </ul>
        </section>

        <section className="flex flex-col gap-2">
          <h2 className="font-medium">Messages reçus</h2>
          {data.messages.length === 0 && <p className="text-sm text-muted">Aucun message.</p>}
          {data.messages.map((m) => (
            <div key={m.id} className="card flex flex-col gap-1 p-3 text-sm">
              <div className="flex flex-wrap items-center gap-2">
                <span className="font-medium">{m.analyzer}</span>
                <span className="text-muted">
                  {when.format(new Date(m.received_at))} · {CHANNEL[m.channel] ?? m.channel} · échantillon(s){" "}
                  {m.samples.join(", ") || "—"} · {m.filled} résultat(s) écrit(s)
                </span>
                <span className="flex-1" />
                <Badge tone={TONE[m.status]}>{m.status_label}</Badge>
              </div>
              {m.problems.length > 0 && (
                <ul className="text-xs text-muted">
                  {m.problems.map((p, i) => (
                    <li key={i}>{p}</li>
                  ))}
                </ul>
              )}
            </div>
          ))}
        </section>
      </div>
    </>
  );
}
