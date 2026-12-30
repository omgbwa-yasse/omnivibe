/** Add-ons of the Website module, switched on per site (modules/website/addons.py). */
import { ADDON_NAMES } from "./addon-names";

const PREFIX = "website_";

export const isSiteAddon = (module: string) => module.startsWith(PREFIX);

export type SiteAddon = { name: string; label: string; enabled: boolean; blocked: "" | "entity" };

const HINTS: Record<string, [string, string]> = {
  appointments: ["Prise de rendez-vous en ligne", "Online appointment booking"],
  cinema: ["Programme, choix des places et réservation", "Programme, seat choice and booking"],
  crm: ["Les réponses aux formulaires deviennent des pistes", "Form answers become leads"],
  events: ["Agenda et inscription aux événements", "Event calendar and registration"],
  forms: ["Vos formulaires dans les pages du site", "Your forms inside the pages"],
  gym: ["Horaires des cours et inscription", "Class timetable and registration"],
  helpdesk: ["Demandes d’aide envoyées au support", "Help requests sent to the support team"],
  hotel: ["Chambres disponibles et réservation", "Available rooms and booking"],
  jobs: ["Postes ouverts et candidatures", "Open positions and applications"],
  library: ["Recherche dans le catalogue de la bibliothèque", "Search in the library catalogue"],
  marketing: ["Inscription à la newsletter", "Newsletter subscription"],
  memberships: ["Demande d’adhésion en ligne", "Online membership request"],
  payments: ["Dons et paiement des commandes par mobile money", "Donations and orders paid by mobile money"],
  portal: ["Accès des clients à leurs commandes et factures", "Customers see their orders and invoices"],
  real_estate: ["Biens à vendre ou à louer", "Properties for sale or rent"],
  rental: ["Véhicules disponibles et réservation", "Available vehicles and booking"],
  restaurant: ["Carte, commandes et réservation de table", "Menu, orders and table booking"],
  shop: ["Produits, panier et commandes", "Products, cart and orders"],
  trainings: ["Sessions de formation et inscription", "Training sessions and registration"],
  travel: ["Voyages organisés et réservation", "Travel packages and booking"],
};

/** Add-ons that receive records (orders, bookings, payments) the name of the button that opens them and their list. */
const RECORDS: Record<string, [string, string, string]> = {
  cinema: ["Réservations", "Bookings", "web-seat-bookings"],
  payments: ["Paiements", "Payments", "web-payments"],
  restaurant: ["Commandes", "Orders", "food-orders"],
  shop: ["Commandes", "Orders", "web-orders"],
};

export function siteAddonText(addon: SiteAddon, en: boolean) {
  const key = addon.name.slice(PREFIX.length);
  const i = en ? 1 : 0;
  return {
    name: ADDON_NAMES[addon.name]?.[i] ?? addon.label,
    hint: HINTS[key]?.[i] ?? "",
    records: RECORDS[key]?.[i] ?? "",
    href: RECORDS[key] ? `/apps/${addon.name}/${RECORDS[key][2]}` : "",
  };
}
