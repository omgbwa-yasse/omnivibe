/** Add-ons of the Associations module, switched on per association (modules/associations/addons.py). */
import { ADDON_NAMES } from "./addon-names";

const PREFIX = "associations_";

export const isAssociationAddon = (module: string) => module.startsWith(PREFIX);
/** associations_crm → crm, the last part of /association/<slug>/crm. */
export const addonSlug = (module: string) => module.slice(PREFIX.length);
export const addonModule = (slug: string) => `${PREFIX}${slug}`;

export type AssociationAddon = {
  name: string;
  label: string;
  enabled: boolean;
  /** Why it cannot be switched on: off for the entity, or reserved for political parties. */
  blocked: "" | "entity" | "party";
  requires: string[];
};

const HINTS: Record<string, [string, string]> = {
  analytics: ["Suivi mensuel des effectifs, des cotisations et des dépenses", "Monthly figures: members, dues, spending"],
  commissions: ["Groupes de travail, leur mandat et leurs membres", "Working groups, their mandate and members"],
  crm: ["Appels, visites et relances des adhérents", "Calls, visits and follow-ups with members"],
  documents: ["Statuts, procès-verbaux et documents à partager", "Statutes, minutes and shared documents"],
  elections: ["Scrutins ouverts en ligne entre deux dates", "Ballots open online between two dates"],
  forum: ["Sujets de discussion entre adhérents", "Discussion topics between members"],
  funding: ["Campagnes de dons et reçus", "Donation campaigns and receipts"],
  mobile: ["Téléphones des adhérents qui utilisent l’application", "Phones of the members who use the app"],
  partners: ["Partenaires, sponsors et leurs engagements", "Partners, sponsors and their commitments"],
  party: ["Représentations locales et mandats d’un parti", "Local branches and mandates of a party"],
  party_forum: ["Discussions propres au parti", "Discussions within the party"],
  portal: ["Espace en ligne de chaque adhérent", "Online space for each member"],
  projects: ["Projets rattachés à l’association", "Projects linked to the association"],
  rules: ["Règles selon le pays et le type d’association", "Rules by country and kind of association"],
  tasks: ["Tâches rattachées à l’association", "Tasks linked to the association"],
  volunteers: ["Bénévoles, missions et disponibilités", "Volunteers, missions and availability"],
};

export function addonText(addon: { name: string; label?: string }, en: boolean) {
  const names = ADDON_NAMES[addon.name];
  const hint = HINTS[addonSlug(addon.name)];
  return {
    name: names ? names[en ? 1 : 0] : (addon.label ?? addon.name),
    hint: hint ? hint[en ? 1 : 0] : "",
  };
}
