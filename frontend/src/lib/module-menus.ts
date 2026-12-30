/**
 * Quick sections shown in the top bar while a module is open (comme dans les ERP courants), max 10 per module.
 * Plain data shared by server and client code. Business modules on /apps get theirs from their schema.
 */
/** `slug`/`icon`/`short`: set for business modules (/apps), so the top bar shows an icon and a short label. */
export type MenuItem = {
  href: string;
  fr: string;
  en: string;
  slug?: string;
  icon?: string;
  short?: string;
  /**  -style top menu: a section whose entries open in a dropdown. */
  children?: MenuItem[];
  /** Side menu: the module's one highlighted « New … » button (else guessed from `/new` or « Nouveau … »). */
  create?: boolean;
  /** Side menu counter: API list query whose `total` is shown (work queues only, never reference lists). */
  count?: string;
  /** Screen of an add-on: shown only when this add-on is enabled for the current entity. */
  addon?: string;
};
export type ModuleMenu = { prefix: string; fr: string; en: string; items: MenuItem[] };

const i = (href: string, fr: string, en: string, count?: string): MenuItem => ({ href, fr, en, count });

export const MAX_MENU = 10;

export const MODULE_MENUS: ModuleMenu[] = [
  {
    prefix: "/mail",
    fr: "Courrier",
    en: "Mail",
    items: [
      i("/mail", "À traiter", "To process", "/correspondence/mails?view=open"),
      i("/mail?view=overdue", "En retard", "Overdue", "/correspondence/mails?view=overdue"),
      i("/mail?direction=in&view=all", "Entrants", "Incoming"),
      i("/mail?direction=out&view=all", "Sortants", "Outgoing"),
      i("/mail?view=all", "Tous", "All"),
      i("/mail/new", "Enregistrer", "Register"),
    ],
  },
  {
    prefix: "/tasks",
    fr: "Tâches",
    en: "Tasks",
    items: [
      i("/tasks", "Mes tâches", "My tasks", "/tasks?scope=mine&state=open"),
      i("/tasks?scope=unit", "Mon unité", "My unit"),
      i("/tasks?view=board", "Tableau", "Board"),
      i("/tasks?state=closed", "Terminées", "Done"),
      i("/tasks/new", "Nouvelle tâche", "New task"),
    ],
  },
  {
    prefix: "/calendar",
    fr: "Agenda",
    en: "Calendar",
    items: [
      i("/calendar", "Agenda", "Calendar"),
      i("/calendar/new", "Nouvel événement", "New event"),
      i("/calendar/calendars", "Calendriers", "Calendars"),
      i("/calendar/reports", "Rapports", "Reports"),
    ],
  },
  {
    prefix: "/contacts",
    fr: "Contacts",
    en: "Contacts",
    items: [i("/contacts", "Contacts", "Contacts"), i("/contacts/new", "Nouveau contact", "New contact")],
  },
  {
    prefix: "/archives",
    fr: "Archives",
    en: "Archives",
    items: [
      i("/archives", "Fonds", "Records"),
      i("/archives/new", "Nouvelle notice", "New record"),
      i("/archives/folders", "Dossiers", "Folders"),
      i("/archives/plan", "Plan de classement", "File plan"),
      i("/archives/metadata", "Métadonnées", "Metadata"),
      i("/archives/storage", "Magasins", "Storage"),
    ],
  },
  {
    prefix: "/projects",
    fr: "Projets",
    en: "Projects",
    items: [
      i("/projects", "Projets", "Projects"),
      i("/projects/portfolio", "Portefeuille", "Portfolio"),
      i("/projects/requests", "Demandes de projet", "Project requests"),
      i("/projects/new", "Nouveau projet", "New project"),
    ],
  },
  {
    prefix: "/dashboards",
    fr: "Tableaux de bord",
    en: "Dashboards",
    items: [i("/dashboards", "Tableaux de bord", "Dashboards"), i("/dashboards/alerts", "Alertes", "Alerts")],
  },
  {
    prefix: "/hr",
    fr: "Dossiers RH",
    en: "HR files",
    items: [
      i("/hr", "Employés", "Employees"),
      i("/hr/new", "Nouvel employé", "New employee"),
      i("/hr/approvals", "Validations", "Approvals"),
      i("/hr/reports", "Rapports", "Reports"),
      i("/hr/config", "Configuration", "Configuration"),
    ],
  },
  {
    prefix: "/attendance",
    fr: "Temps et congés",
    en: "Time and leave",
    items: [
      i("/attendance", "Mon temps", "My time"),
      i("/attendance/sheet", "Feuille de présence", "Attendance sheet"),
      i("/attendance/team", "Mon équipe", "My team"),
      i("/attendance/approvals", "Validations", "Approvals"),
      i("/attendance/periods", "Périodes", "Periods"),
      i("/attendance/reports", "Rapports", "Reports"),
      i("/attendance/config", "Configuration", "Configuration"),
    ],
  },
  {
    prefix: "/shifts",
    fr: "Planning",
    en: "Shift planning",
    items: [
      i("/shifts", "Mon planning", "My schedule"),
      i("/shifts/planning", "Planification", "Planning"),
      i("/shifts/approvals", "Validations", "Approvals"),
      i("/shifts/reports", "Rapports", "Reports"),
      i("/shifts/config", "Configuration", "Configuration"),
    ],
  },
  {
    prefix: "/payroll",
    fr: "Paie",
    en: "Payroll",
    items: [
      i("/payroll", "Bulletins", "Payslips"),
      i("/payroll/period", "Période", "Period"),
      i("/payroll/recalls", "Rappels", "Recalls"),
      i("/payroll/reports", "Rapports", "Reports"),
      i("/payroll/config", "Configuration", "Configuration"),
    ],
  },
  {
    prefix: "/training",
    fr: "Formation",
    en: "Training",
    items: [
      i("/training", "Accueil", "Home"),
      i("/training/catalog", "Catalogue", "Catalogue"),
      i("/training/sessions", "Sessions", "Sessions"),
      i("/training/plan", "Plan", "Plan"),
      i("/training/skills", "Compétences", "Skills"),
      i("/training/qualifications", "Habilitations", "Qualifications"),
      i("/training/reports", "Rapports", "Reports"),
      i("/training/config", "Configuration", "Configuration"),
    ],
  },
  {
    prefix: "/recruitment",
    fr: "Recrutement",
    en: "Recruitment",
    items: [
      i("/recruitment", "Accueil", "Home"),
      i("/recruitment/requisitions", "Demandes", "Requisitions"),
      i("/recruitment/openings", "Offres", "Openings"),
      i("/recruitment/candidates", "Candidats", "Candidates"),
      i("/recruitment/reports", "Rapports", "Reports"),
      i("/recruitment/config", "Configuration", "Configuration"),
    ],
  },
  {
    prefix: "/ohs",
    fr: "Santé et sécurité",
    en: "Health and safety",
    items: [
      i("/ohs", "Accueil", "Home"),
      i("/ohs/incidents", "Incidents", "Incidents"),
      i("/ohs/risks", "Document unique", "Risk register"),
      i("/ohs/actions", "Actions", "Actions"),
      i("/ohs/ppe", "EPI", "PPE"),
      i("/ohs/inspections", "Inspections", "Inspections"),
      i("/ohs/permits", "Permis de travail", "Work permits"),
      i("/ohs/config", "Configuration", "Configuration"),
    ],
  },
  {
    prefix: "/maintenance",
    fr: "Maintenance",
    en: "Maintenance",
    items: [
      i("/maintenance", "Bons de travail", "Work orders"),
      i("/maintenance/work-orders/new", "Nouveau bon", "New order"),
      i("/maintenance/requests", "Demandes", "Requests"),
      i("/maintenance/equipment", "Équipements", "Equipment"),
      i("/maintenance/settings", "Configuration", "Configuration"),
    ],
  },
  {
    prefix: "/office",
    fr: "Bureau",
    en: "Office",
    items: [
      i("/office", "Mes documents", "My documents"),
      i("/office?view=notes", "Notes et rappels", "Notes and reminders"),
      i("/office?view=recent", "Récents", "Recent"),
      i("/office?view=shared", "Partagés", "Shared"),
      i("/office?view=starred", "Favoris", "Favourites"),
      i("/office?view=trash", "Corbeille", "Trash"),
      i("/apps/office/templates", "Modèles", "Templates"),
      i("/settings/office", "Configuration", "Configuration"),
    ],
  },
  {
    prefix: "/helpdesk",
    fr: "Helpdesk",
    en: "Helpdesk",
    items: [
      i("/helpdesk", "Tickets", "Tickets"),
      i("/helpdesk/assets", "Matériel", "Assets"),
      i("/helpdesk/licenses", "Licences", "Licences"),
      i("/helpdesk/settings", "Configuration", "Configuration"),
    ],
  },
  {
    prefix: "/quality",
    fr: "Qualité",
    en: "Quality",
    items: [
      i("/quality", "Non-conformités", "Nonconformities"),
      i("/quality/actions", "Actions", "Actions"),
      i("/quality/processes", "Processus", "Processes"),
      i("/quality/reviews", "Revues", "Reviews"),
    ],
  },
  {
    prefix: "/field",
    fr: "Interventions",
    en: "Field service",
    items: [
      i("/field", "Planning", "Schedule"),
      i("/field/list", "Interventions", "Jobs"),
      i("/field/my", "Mes interventions", "My jobs"),
      i("/field/sites", "Sites", "Sites"),
      i("/field/technicians", "Techniciens", "Technicians"),
    ],
  },
  {
    prefix: "/legal",
    fr: "Juridique",
    en: "Legal",
    items: [
      i("/legal", "Dossiers", "Matters"),
      i("/legal/agenda", "Échéances", "Deadlines"),
      i("/legal/settings", "Paramètres", "Settings"),
    ],
  },
  {
    prefix: "/internal-audit",
    fr: "Audit interne",
    en: "Internal audit",
    items: [
      i("/internal-audit", "Missions", "Engagements"),
      i("/internal-audit/plan", "Plan d'audit", "Audit plan"),
      i("/internal-audit/follow-up", "Suivi des recommandations", "Follow-up"),
      i("/internal-audit/settings", "Paramètres", "Settings"),
    ],
  },
  {
    prefix: "/privacy",
    fr: "Données personnelles",
    en: "Data protection",
    items: [
      i("/privacy", "Registre", "Register"),
      i("/privacy/requests", "Demandes", "Requests"),
      i("/privacy/breaches", "Violations", "Breaches"),
      i("/privacy/settings", "Paramètres", "Settings"),
    ],
  },
  {
    prefix: "/fleet",
    fr: "Flotte",
    en: "Fleet",
    items: [
      i("/fleet", "Livraisons", "Deliveries"),
      i("/fleet/rounds", "Tournées", "Rounds"),
      i("/fleet/my", "Ma tournée", "My round"),
      i("/fleet/vehicles", "Véhicules", "Vehicles"),
      i("/fleet/settings", "Rapports et paramètres", "Reports and settings"),
    ],
  },
  {
    prefix: "/products",
    fr: "Produits",
    en: "Products",
    items: [
      i("/products", "Produits", "Products"),
      i("/products/new", "Nouveau produit", "New product"),
      i("/products/settings", "Paramètres", "Settings"),
    ],
  },
  {
    prefix: "/accounting",
    fr: "Comptabilité",
    en: "Accounting",
    items: [
      i("/accounting", "Écritures", "Entries"),
      i("/accounting/new", "Nouvelle écriture", "New entry"),
      i("/accounting/balance", "Balance", "Trial balance"),
      { ...i("/accounting/statements", "États financiers", "Financial statements"), short: "États financiers" },
      i("/accounting/taxes", "TVA", "VAT"),
      { ...i("/accounting/accounts", "Plan de comptes", "Chart of accounts"), short: "Plan de comptes" },
      {
        ...i("/accounting/postings", "Écritures liées", "Linked entries"),
        children: [
          {
            ...i("/accounting/postings", "Ventes et achats", "Sales and purchases"),
            addon: "accounting_sales_purchases",
          },
          { ...i("/accounting/payroll", "Paie", "Payroll"), addon: "accounting_payroll" },
          { ...i("/accounting/stock", "Stock", "Stock"), addon: "stock_valuation_accounting" },
        ],
      },
      {
        ...i("/accounting/dsf", "Compléments", "Extras"),
        children: [
          { ...i("/accounting/dsf", "États SYSCOHADA et DSF", "SYSCOHADA and DSF"), addon: "accounting_dsf_cm" },
          {
            ...i("/apps/accounting_consolidation", "Consolidation", "Consolidation"),
            addon: "accounting_consolidation",
          },
          { ...i("/apps/accounting_ifrs_ledger", "Retraitement IFRS", "IFRS ledger"), addon: "accounting_ifrs_ledger" },
          {
            ...i("/apps/accounting_einvoice_archive", "Archive des factures", "Invoice archive"),
            addon: "accounting_einvoice_archive",
          },
        ],
      },
      {
        ...i("/accounting/settings", "Exercices et clôtures", "Fiscal years and closing"),
        short: "Exercices et clôtures",
      },
    ],
  },
  {
    prefix: "/analytic",
    fr: "Analytique",
    en: "Analytic",
    items: [
      i("/analytic", "Résultat par section", "Result by section"),
      i("/analytic/lines?view=todo", "À ventiler", "To allocate"),
      i("/analytic/lines", "Lignes analytiques", "Analytic lines"),
      i("/analytic/settings", "Axes et règles", "Axes and rules"),
    ],
  },
  {
    prefix: "/budgets",
    fr: "Budgets",
    en: "Budgets",
    items: [i("/budgets", "Budgets et exécution", "Budgets and execution")],
  },
  {
    prefix: "/fixed-assets",
    fr: "Immobilisations",
    en: "Fixed assets",
    items: [
      i("/fixed-assets", "Biens", "Assets"),
      i("/fixed-assets/register", "Registre et dotations", "Register and depreciation"),
      i("/fixed-assets/inventories", "Inventaires", "Inventories"),
      i("/fixed-assets/categories", "Catégories", "Categories"),
    ],
  },
  {
    prefix: "/payments",
    fr: "Paiements",
    en: "Payments",
    items: [
      i("/payments", "À confirmer", "To confirm"),
      i("/payments?view=in", "Encaissements", "Receipts"),
      i("/payments?view=out", "Décaissements", "Disbursements"),
      i("/payments/batches", "Lots de paiements", "Payment batches"),
      i("/apps/payments", "Moyens et indicateurs", "Methods and indicators"),
    ],
  },
  {
    prefix: "/collections",
    fr: "Recouvrement",
    en: "Collections",
    items: [
      i("/collections", "Balance âgée", "Aged balance"),
      i("/collections/cases", "Dossiers", "Cases"),
      i("/collections/reminders", "Relances à envoyer", "Reminders to send"),
      i("/collections/scenarios", "Scénarios de relance", "Reminder scenarios"),
    ],
  },
  {
    prefix: "/assistant",
    fr: "Assistant",
    en: "Assistant",
    items: [i("/assistant", "Conversation", "Chat"), i("/assistant/settings", "Paramètres", "Settings")],
  },
  {
    prefix: "/users",
    fr: "Utilisateurs",
    en: "Users",
    items: [
      i("/users", "Utilisateurs", "Users"),
      i("/users/profiles", "Profils et droits", "Profiles and rights"),
      i("/users/rights", "Droits individuels", "Individual rights"),
    ],
  },
  {
    prefix: "/entities",
    fr: "Entités",
    en: "Entities",
    items: [i("/entities", "Entités", "Entities"), i("/entities/new", "Nouvelle entité", "New entity")],
  },
  {
    prefix: "/settings",
    fr: "Paramètres",
    en: "Settings",
    items: [i("/settings", "Général", "General"), i("/settings/webhooks", "Webhooks", "Webhooks")],
  },
  {
    prefix: "/billing",
    fr: "Abonnement",
    en: "Billing",
    items: [i("/billing", "Mon abonnement", "My plan"), i("/billing/admin", "Administration", "Administration")],
  },
];

/** Menu of the module open at `pathname`, if it has one. */
export const menuOf = (pathname: string) =>
  MODULE_MENUS.find((m) => pathname === m.prefix || pathname.startsWith(`${m.prefix}/`));

/** Does this menu hold add-on screens (whose activation must be asked)? */
export const hasAddons = (items: MenuItem[]): boolean =>
  items.some((m) => !!m.addon || (!!m.children && hasAddons(m.children)));

/** Menu without the screens of the add-ons that are off; a section left empty disappears. */
export function withAddons(items: MenuItem[], enabled: string[]): MenuItem[] {
  return items.flatMap((m) => {
    if (m.addon && !enabled.includes(m.addon)) return [];
    if (!m.children) return [m];
    const children = withAddons(m.children, enabled);
    return children.length ? [{ ...m, href: children[0].href, children }] : [];
  });
}
