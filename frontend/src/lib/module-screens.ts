/** Dedicated screens of a business module, shown as buttons on its home (/apps/<module>) next to the lists. */
export type ModuleScreen = { href: string; fr: string; en: string };

export const MODULE_SCREENS: Record<string, ModuleScreen[]> = {
  website: [
    { href: "/website-editor", fr: "Éditeur visuel et IA", en: "Visual and AI editor" },
    { href: "/apps/website/addons", fr: "Add-ons des sites", en: "Site add-ons" },
  ],
  crm: [
    { href: "/crm/pipeline", fr: "Pipeline (kanban)", en: "Pipeline (kanban)" },
    { href: "/crm/reports", fr: "Entonnoir et prévisions", en: "Funnel and forecast" },
  ],
  communication: [
    { href: "/communication/inbox", fr: "Boîte de réception", en: "Inbox" },
    { href: "/communication/feed", fr: "Annonces internes", en: "Announcements" },
    { href: "/communication/meta", fr: "Comptes WhatsApp et Meta", en: "WhatsApp and Meta accounts" },
  ],
  marketing: [
    { href: "/marketing/calendar", fr: "Calendrier de contenu", en: "Content calendar" },
    { href: "/marketing/social", fr: "Réseaux sociaux", en: "Social networks" },
  ],
  marketing_social_publish: [
    { href: "/marketing/social", fr: "Publications", en: "Posts" },
    { href: "/marketing/social/comments", fr: "Commentaires", en: "Comments" },
    { href: "/marketing/social/accounts", fr: "Comptes connectés", en: "Connected accounts" },
  ],
  sales: [
    { href: "/sales-stock", fr: "Sorties de stock", en: "Stock issues" },
    { href: "/sales/pricelists", fr: "Listes de prix", en: "Price lists" },
  ],
  purchases: [
    { href: "/restock", fr: "Réassort", en: "Restocking" },
    { href: "/purchases/tenders", fr: "Appels d'offres", en: "Tenders" },
  ],
  budgets: [{ href: "/budgets/purchases", fr: "Engagements des achats", en: "Purchase commitments" }],
  contracts: [{ href: "/contracts/billing", fr: "Facturation", en: "Billing schedule" }],
  subscriptions: [{ href: "/subscriptions/dunning", fr: "Impayés et relances", en: "Dunning" }],
  accounting: [
    { href: "/accounting/postings", fr: "Écritures automatiques", en: "Automatic entries" },
    { href: "/accounting/dsf", fr: "États financiers et DSF", en: "Financial statements and DSF" },
    { href: "/accounting/payroll", fr: "Écritures de paie", en: "Payroll entries" },
    { href: "/accounting/stock", fr: "Écritures de stock", en: "Stock entries" },
  ],
  payroll: [
    { href: "/payroll/transfers", fr: "Virements des salaires", en: "Salary transfers" },
    { href: "/payroll/declarations", fr: "Déclarations CNPS et DIPE", en: "Payroll declarations" },
  ],
  collections: [{ href: "/collections/sms", fr: "Relances SMS", en: "SMS reminders" }],
  appointments: [{ href: "/appointments-sms", fr: "Rappels SMS", en: "SMS reminders" }],
  microfinance: [
    { href: "/microfinance/mobile-money", fr: "Remboursements mobile money", en: "Mobile money repayments" },
  ],
  stock: [
    { href: "/stock/scan", fr: "Scanner", en: "Scan" },
    { href: "/stock/labels", fr: "Étiquettes", en: "Labels" },
  ],
  archives: [{ href: "/archives/search", fr: "Recherche dans les documents", en: "Full-text search" }],
  hospital: [
    { href: "/hospital/reception", fr: "Accueil des rendez-vous", en: "Reception" },
    { href: "/hospital/claims", fr: "Bordereaux des assureurs", en: "Insurer claims" },
  ],
  hr: [
    { href: "/hr/self-service", fr: "Demandes des salariés", en: "Employee requests" },
    { href: "/hr/org-chart", fr: "Organigramme", en: "Organisation chart" },
  ],
};
