/**
 * Business modules built on omni/sector.py, grouped by sector for the /apps hub.
 * Shared by server and client code (no secrets): names, numbers and labels only.
 */
import { ADDON_NAMES } from "./addon-names";

/** Add-ons whose records open in the generic screens. */
const SCREEN_ADDONS = new Set([
  "associations_forum",
  "associations_portal",
  "associations_projects",
  "associations_tasks",
  "website_cinema",
  "website_payments",
  "website_restaurant",
  "website_shop",
]);

export type AppGroup =
  | "base"
  | "collaboration"
  | "education"
  | "commerce"
  | "services"
  | "immobilier"
  | "transport"
  | "finance"
  | "culture"
  | "agriculture"
  | "sante";

export type AppModule = {
  module: string; // API prefix = module name (modules/<module>)
  number: number;
  fr: string;
  en: string;
  group: AppGroup;
  icon: string; // lucide icon name, see components/app-icon.tsx
};

export const APP_GROUPS: { id: AppGroup; fr: string; en: string }[] = [
  { id: "base", fr: "Gestion commerciale", en: "Commercial management" },
  { id: "collaboration", fr: "Collaboration", en: "Collaboration" },
  { id: "education", fr: "Éducation", en: "Education" },
  { id: "commerce", fr: "Commerce et restauration", en: "Retail and food" },
  { id: "services", fr: "Hébergement, loisirs et services", en: "Hospitality, leisure and services" },
  { id: "immobilier", fr: "Immobilier, construction et industrie", en: "Real estate, construction and industry" },
  { id: "transport", fr: "Transport et logistique", en: "Transport and logistics" },
  { id: "finance", fr: "Finance et services professionnels", en: "Finance and professional services" },
  { id: "culture", fr: "Culture", en: "Culture" },
  { id: "agriculture", fr: "Agriculture, pêche et mines", en: "Agriculture, fishing and mining" },
  { id: "sante", fr: "Santé", en: "Health" },
];

export const APPS: AppModule[] = [
  { module: "sales", number: 17, fr: "Ventes", en: "Sales", group: "base", icon: "receipt" },
  { module: "public_tenders", number: 148, fr: "Marchés publics", en: "Public tenders", group: "base", icon: "gavel" },
  { module: "crm", number: 142, fr: "CRM", en: "CRM", group: "base", icon: "target" },
  { module: "marketing", number: 24, fr: "Marketing", en: "Marketing", group: "base", icon: "megaphone" },
  { module: "communication", number: 73, fr: "Communication", en: "Communication", group: "base", icon: "inbox" },
  { module: "website", number: 130, fr: "Site web", en: "Website", group: "base", icon: "globe" },
  { module: "forms", number: 143, fr: "Formulaires", en: "Forms", group: "base", icon: "clipboard-list" },
  { module: "purchases", number: 18, fr: "Achats", en: "Purchases", group: "base", icon: "shopping-cart" },
  { module: "stock", number: 19, fr: "Stock", en: "Inventory", group: "base", icon: "boxes" },
  { module: "pos", number: 20, fr: "Point de vente", en: "Point of sale", group: "base", icon: "calculator" },
  { module: "payments", number: 28, fr: "Paiements", en: "Payments", group: "base", icon: "credit-card" },
  { module: "appointments", number: 11, fr: "Rendez-vous", en: "Appointments", group: "base", icon: "calendar-clock" },
  { module: "subscriptions", number: 75, fr: "Abonnements", en: "Subscriptions", group: "base", icon: "repeat" },
  { module: "contracts", number: 76, fr: "Contrats", en: "Contracts", group: "base", icon: "file-signature" },
  {
    module: "ai_assistant",
    number: 8,
    fr: "Intelligence artificielle",
    en: "Artificial intelligence",
    group: "collaboration",
    icon: "terminal",
  },
  {
    module: "visitors",
    number: 135,
    fr: "Accueil des visiteurs",
    en: "Visitors",
    group: "collaboration",
    icon: "id-card",
  },
  { module: "office", number: 147, fr: "Bureau", en: "Office", group: "collaboration", icon: "briefcase" },
  { module: "chat", number: 15, fr: "Messagerie interne", en: "Chat", group: "collaboration", icon: "message-square" },
  { module: "workflows", number: 16, fr: "Workflows", en: "Workflows", group: "collaboration", icon: "git-branch" },
  {
    module: "workplaces",
    number: 137,
    fr: "Espaces de travail",
    en: "Workplaces",
    group: "collaboration",
    icon: "users",
  },
  {
    module: "webmail",
    number: 138,
    fr: "Messagerie électronique",
    en: "Webmail",
    group: "collaboration",
    icon: "mail",
  },
  {
    module: "memberships",
    number: 79,
    fr: "Adhésions et cotisations",
    en: "Memberships",
    group: "base",
    icon: "id-card",
  },

  { module: "school", number: 42, fr: "École", en: "School", group: "education", icon: "school" },
  { module: "elearning", number: 43, fr: "E-learning", en: "E-learning", group: "education", icon: "monitor-play" },
  {
    module: "training_center",
    number: 53,
    fr: "Centre de formation",
    en: "Training center",
    group: "education",
    icon: "presentation",
  },
  { module: "university", number: 106, fr: "Université", en: "University", group: "education", icon: "graduation-cap" },

  { module: "shop", number: 44, fr: "Boutique", en: "Shop", group: "commerce", icon: "store" },
  { module: "restaurant", number: 45, fr: "Restaurant", en: "Restaurant", group: "commerce", icon: "utensils" },
  {
    module: "bakery",
    number: 54,
    fr: "Boulangerie / production",
    en: "Bakery / food production",
    group: "commerce",
    icon: "croissant",
  },
  { module: "fuel_station", number: 55, fr: "Station-service", en: "Fuel station", group: "commerce", icon: "fuel" },
  {
    module: "hardware_store",
    number: 56,
    fr: "Quincaillerie / matériaux",
    en: "Hardware store",
    group: "commerce",
    icon: "hammer",
  },
  {
    module: "wholesale",
    number: 90,
    fr: "Grossiste / distribution",
    en: "Wholesale",
    group: "commerce",
    icon: "truck",
  },
  {
    module: "car_dealer",
    number: 91,
    fr: "Concessionnaire auto",
    en: "Car dealership",
    group: "commerce",
    icon: "car",
  },
  { module: "catering", number: 94, fr: "Traiteur", en: "Catering", group: "commerce", icon: "chef-hat" },

  { module: "hotel", number: 46, fr: "Hôtel", en: "Hotel", group: "services", icon: "bed-double" },
  {
    module: "beauty_salon",
    number: 57,
    fr: "Salon de beauté / spa",
    en: "Beauty salon / spa",
    group: "services",
    icon: "scissors",
  },
  { module: "gym", number: 58, fr: "Salle de sport", en: "Gym", group: "services", icon: "dumbbell" },
  { module: "events", number: 59, fr: "Événementiel", en: "Events", group: "services", icon: "ticket" },
  {
    module: "travel_agency",
    number: 60,
    fr: "Agence de voyage",
    en: "Travel agency",
    group: "services",
    icon: "plane",
  },
  {
    module: "sports_club",
    number: 110,
    fr: "Club sportif / fédération",
    en: "Sports club",
    group: "services",
    icon: "trophy",
  },
  {
    module: "cinema",
    number: 111,
    fr: "Cinéma / spectacle",
    en: "Cinema / theatre",
    group: "services",
    icon: "clapperboard",
  },
  {
    module: "leisure_park",
    number: 112,
    fr: "Parc de loisirs",
    en: "Leisure park",
    group: "services",
    icon: "ferris-wheel",
  },
  { module: "laundry", number: 113, fr: "Pressing / blanchisserie", en: "Laundry", group: "services", icon: "shirt" },
  { module: "funeral", number: 114, fr: "Pompes funèbres", en: "Funeral services", group: "services", icon: "flower" },
  { module: "church", number: 145, fr: "Église", en: "Church", group: "services", icon: "church" },
  {
    module: "associations",
    number: 146,
    fr: "Associations",
    en: "Associations",
    group: "services",
    icon: "heart-handshake",
  },
  {
    module: "repair_shop",
    number: 115,
    fr: "Atelier de réparation",
    en: "Repair workshop",
    group: "services",
    icon: "wrench",
  },

  {
    module: "property_rental",
    number: 48,
    fr: "Gestion locative",
    en: "Property rental",
    group: "immobilier",
    icon: "key-round",
  },
  {
    module: "real_estate_agency",
    number: 61,
    fr: "Agence immobilière",
    en: "Real estate agency",
    group: "immobilier",
    icon: "building-2",
  },
  {
    module: "construction",
    number: 62,
    fr: "BTP / construction",
    en: "Construction",
    group: "immobilier",
    icon: "hard-hat",
  },
  {
    module: "manufacturing",
    number: 144,
    fr: "Fabrication",
    en: "Manufacturing",
    group: "immobilier",
    icon: "factory",
  },
  {
    module: "condominium",
    number: 100,
    fr: "Syndic de copropriété",
    en: "Condominium management",
    group: "immobilier",
    icon: "building",
  },

  { module: "garage", number: 49, fr: "Garage", en: "Garage", group: "transport", icon: "wrench" },
  {
    module: "vehicle_rental",
    number: 63,
    fr: "Location de véhicules",
    en: "Vehicle rental",
    group: "transport",
    icon: "car-front",
  },
  {
    module: "passenger_transport",
    number: 64,
    fr: "Transport de voyageurs",
    en: "Passenger transport",
    group: "transport",
    icon: "bus",
  },
  {
    module: "freight_forwarding",
    number: 65,
    fr: "Transit / logistique",
    en: "Freight forwarding",
    group: "transport",
    icon: "ship",
  },
  {
    module: "warehousing",
    number: 92,
    fr: "Entrepôt pour tiers (WMS)",
    en: "Warehousing (WMS)",
    group: "transport",
    icon: "warehouse",
  },
  {
    module: "courier",
    number: 93,
    fr: "Coursier / livraison à la demande",
    en: "Courier / on-demand delivery",
    group: "transport",
    icon: "bike",
  },

  { module: "microfinance", number: 66, fr: "Microfinance", en: "Microfinance", group: "finance", icon: "hand-coins" },
  {
    module: "insurance_brokerage",
    number: 67,
    fr: "Courtage en assurance",
    en: "Insurance brokerage",
    group: "finance",
    icon: "shield",
  },
  {
    module: "professional_firm",
    number: 68,
    fr: "Cabinet juridique / comptable",
    en: "Law and accounting firm",
    group: "finance",
    icon: "briefcase",
  },
  {
    module: "money_transfer",
    number: 98,
    fr: "Transfert d'argent et change",
    en: "Money transfer and exchange",
    group: "finance",
    icon: "arrow-left-right",
  },
  {
    module: "tontines",
    number: 99,
    fr: "Tontines",
    en: "Rotating savings (tontines)",
    group: "finance",
    icon: "users",
  },

  {
    module: "compliance_aml",
    number: 0,
    fr: "Conformité LBC/FT (pack)",
    en: "AML / CFT compliance (pack)",
    group: "finance",
    icon: "shield-alert",
  },
  {
    module: "compliance_finance",
    number: 0,
    fr: "Règles prudentielles (pack)",
    en: "Prudential rules (pack)",
    group: "finance",
    icon: "scale",
  },

  { module: "library", number: 71, fr: "Bibliothèque", en: "Library", group: "culture", icon: "library" },
  { module: "museum", number: 72, fr: "Musée", en: "Museum", group: "culture", icon: "landmark" },
  {
    module: "historical_archives",
    number: 136,
    fr: "Archives historiques",
    en: "Historical archives",
    group: "culture",
    icon: "archive",
  },
  {
    module: "historical_archives_portal",
    number: 136,
    fr: "Portail des archives",
    en: "Archives portal",
    group: "culture",
    icon: "archive",
  },

  {
    module: "farming",
    number: 82,
    fr: "Exploitation agricole",
    en: "Farming",
    group: "agriculture",
    icon: "sprout",
  },
  { module: "livestock", number: 83, fr: "Élevage", en: "Livestock", group: "agriculture", icon: "beef" },
  {
    module: "fishery",
    number: 84,
    fr: "Pêche et aquaculture",
    en: "Fishing and aquaculture",
    group: "agriculture",
    icon: "fish",
  },
  {
    module: "mining",
    number: 85,
    fr: "Mines et carrières",
    en: "Mines and quarries",
    group: "agriculture",
    icon: "pickaxe",
  },
  {
    module: "hospital",
    number: 39,
    fr: "Hôpital / clinique",
    en: "Hospital / clinic",
    group: "sante",
    icon: "hospital",
  },
  { module: "laboratory", number: 40, fr: "Laboratoire", en: "Laboratory", group: "sante", icon: "flask-conical" },
  { module: "pharmacy", number: 41, fr: "Pharmacie", en: "Pharmacy", group: "sante", icon: "pill" },
  { module: "dental", number: 51, fr: "Cabinet dentaire", en: "Dental practice", group: "sante", icon: "smile" },
  {
    module: "veterinary",
    number: 52,
    fr: "Clinique vétérinaire",
    en: "Veterinary clinic",
    group: "sante",
    icon: "paw-print",
  },
  {
    module: "nursing_home",
    number: 107,
    fr: "Maison de retraite",
    en: "Nursing home",
    group: "sante",
    icon: "heart-handshake",
  },
  { module: "optician", number: 108, fr: "Opticien", en: "Optician", group: "sante", icon: "glasses" },
  {
    module: "paramedical",
    number: 109,
    fr: "Cabinet paramédical",
    en: "Paramedical practice",
    group: "sante",
    icon: "stethoscope",
  },
];

export const appOf = (module: string) => {
  const app = APPS.find((item) => item.module === module);
  if (app) return app;
  const names = SCREEN_ADDONS.has(module) ? ADDON_NAMES[module] : undefined;
  return names
    ? {
        module,
        number: 0,
        fr: names[0],
        en: names[1],
        group: "collaboration" as const,
        icon: "puzzle",
      }
    : undefined;
};
