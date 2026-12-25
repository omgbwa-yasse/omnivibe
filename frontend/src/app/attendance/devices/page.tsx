import type { Metadata } from "next";
import { Fingerprint } from "lucide-react";
import { Picker } from "@/components/picker";

import { AddonButton } from "@/components/addon-button";
import { Badge } from "@/components/badge";
import { ApiErrorState, ControlPanel } from "@/components/ui";
import { API_URL, request } from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";

import { ImportForm } from "./import-form";

export const metadata: Metadata = { title: "Pointeuses" };

type Device = {
  id: number;
  name: string;
  brand: "zkteco" | "hikvision" | "file";
  serial: string;
  location: string;
  active: boolean;
  last_seen: string | null;
  push: string | null;
};
type Log = {
  id: number;
  device: string;
  pin: string;
  at: string;
  status: string;
  status_label: string;
  employee: string;
  detail: string;
};
type Data = {
  provider: string;
  admin: boolean;
  devices: Device[];
  badges: { pin: string; employee: string; name: string }[];
  employees: { id: string; name: string; number: string }[];
  unknown: string[];
  logs: Log[];
};

const PAGE = "/attendance/devices";
const BRAND = { zkteco: "ZKTeco (ADMS)", hikvision: "Hikvision (ISAPI)", file: "Fichier exporté" };
const TONE: Record<string, "success" | "neutral" | "warning" | "danger"> = {
  ok: "success",
  duplicate: "neutral",
  unknown: "warning",
  refused: "danger",
  error: "danger",
};

/** Add-on attendance_biometric: terminals, badge numbers and the logs they sent. */
export default async function DevicesPage() {
  let data: Data;
  let entity: number;
  try {
    const e = await currentEntity();
    if (!e) throw new NoEntity();
    entity = e.id;
    data = await request("GET", `/attendance_biometric/overview?entity=${entity}`);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const when = new Intl.DateTimeFormat("fr-FR", { dateStyle: "short", timeStyle: "short" });
  const base = API_URL.replace(/\/api\/v1$/, "");
  const demo = data.provider === "demo";
  return (
    <>
      <ControlPanel crumbs={[{ label: "Temps et congés", href: "/attendance" }, { label: "Pointeuses" }]} />
      <div className="mx-auto flex w-full max-w-5xl flex-col gap-4 p-4">
        <h1 className="flex items-center gap-2 text-xl font-semibold">
          <Fingerprint size={20} aria-hidden /> Pointeuses
        </h1>
        <p className="text-sm text-muted">
          Chaque passage devient un pointage « Pointeuse », avec les règles habituelles : contrat en vigueur, période
          ouverte, doublons écartés. Un badge inconnu ou refusé reste dans le journal.
        </p>
        <section className="flex flex-col gap-2">
          <h2 className="font-medium">Appareils</h2>
          {data.devices.length === 0 && <p className="text-sm text-muted">Aucune pointeuse déclarée.</p>}
          {data.devices.map((d) => (
            <div key={d.id} className="card flex flex-col gap-2 p-3">
              <div className="flex flex-wrap items-center gap-2">
                <span className="font-medium">{d.name}</span>
                <span className="text-sm text-muted">
                  {BRAND[d.brand]}
                  {d.serial && ` · SN ${d.serial}`}
                  {d.location && ` · ${d.location}`} ·{" "}
                  {d.last_seen ? `dernier contact le ${when.format(new Date(d.last_seen))}` : "jamais connectée"}
                </span>
                <span className="flex-1" />
                <Badge tone={d.active ? "success" : "neutral"}>{d.active ? "Active" : "Désactivée"}</Badge>
              </div>
              {d.push && (
                <p className="break-all text-xs text-muted">
                  {d.brand === "zkteco" ? (
                    <>
                      Sur la pointeuse : serveur <code>{base.replace(/^https?:\/\//, "")}</code>, mode ADMS. Le serveur
                      web doit renvoyer <code>/iclock/</code> vers <code>/api/v1/attendance_biometric/iclock/</code>.
                    </>
                  ) : (
                    <>
                      Adresse d&apos;envoi des événements (ISAPI, HTTP listening) : <code>{base + d.push}</code>
                    </>
                  )}
                </p>
              )}
              <div className="flex flex-wrap items-center gap-2">
                {demo && data.admin && (
                  <AddonButton
                    path={`/attendance_biometric/devices/${d.id}/simulate`}
                    page={PAGE}
                    fields={{ entity }}
                    label="Simuler un passage"
                    ok="Passage reçu."
                    primary
                  >
                    <label className="flex items-center gap-1 text-sm">
                      Badge
                      <input name="pin" required className="input w-24" />
                    </label>
                  </AddonButton>
                )}
                <ImportForm device={d.id} entity={entity} />
              </div>
            </div>
          ))}
          {data.admin && (
            <AddonButton
              path="/attendance_biometric/devices"
              page={PAGE}
              fields={{ entity }}
              label="Ajouter la pointeuse"
              ok="Pointeuse ajoutée."
            >
              <label className="flex items-center gap-1 text-sm">
                Nom
                <input name="name" required className="input" placeholder="Entrée principale" />
              </label>
              <label className="flex items-center gap-1 text-sm">
                Marque
                <select name="brand" className="input">
                  <option value="zkteco">ZKTeco (ADMS)</option>
                  <option value="hikvision">Hikvision (ISAPI)</option>
                  <option value="file">Autre (fichier)</option>
                </select>
              </label>
              <label className="flex items-center gap-1 text-sm">
                N° de série (ZKTeco)
                <input name="serial" className="input w-36" />
              </label>
            </AddonButton>
          )}
        </section>
        {data.admin && (
          <section className="flex flex-col gap-2">
            <h2 className="font-medium">Badges</h2>
            <p className="text-sm text-muted">
              Sans lien, le numéro saisi dans la pointeuse doit être le matricule du salarié.
              {data.unknown.length > 0 && ` Badges inconnus reçus : ${data.unknown.join(", ")}.`}
            </p>
            <ul className="flex flex-wrap gap-2 text-sm">
              {data.badges.map((b) => (
                <li key={b.pin} className="card px-3 py-1">
                  {b.pin} → {b.name}
                </li>
              ))}
            </ul>
            <AddonButton
              path="/attendance_biometric/badges"
              page={PAGE}
              fields={{ entity }}
              label="Relier le badge"
              ok="Badge relié."
            >
              <label className="flex items-center gap-1 text-sm">
                Badge
                <input name="pin" required className="input w-24" defaultValue={data.unknown[0] ?? ""} />
              </label>
              <label className="flex items-center gap-1 text-sm">
                Salarié
                <Picker
                  name="employee"
                  options={data.employees.map((e) => ({ value: e.id, label: `${e.name} (${e.number})` }))}
                  placeholder="(retirer le lien)"
                  className=""
                />
              </label>
            </AddonButton>
          </section>
        )}
        <section className="flex flex-col gap-2">
          <h2 className="font-medium">Derniers passages</h2>
          {data.logs.length === 0 && <p className="text-sm text-muted">Aucun passage reçu.</p>}
          <ul className="flex flex-col gap-1">
            {data.logs.map((l) => (
              <li key={l.id} className="card flex flex-wrap items-center gap-2 px-3 py-2 text-sm">
                <span className="font-medium">{when.format(new Date(l.at))}</span>
                <span>
                  badge {l.pin}
                  {l.employee && ` · ${l.employee}`} · {l.device}
                </span>
                {l.detail && <span className="text-muted">{l.detail}</span>}
                <span className="flex-1" />
                <Badge tone={TONE[l.status] ?? "neutral"}>{l.status_label}</Badge>
              </li>
            ))}
          </ul>
        </section>
      </div>
    </>
  );
}
