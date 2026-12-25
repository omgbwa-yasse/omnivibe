import type { Metadata } from "next";

import { ApiErrorState, ControlPanel } from "@/components/ui";
import { getT } from "@/i18n/server";
import { request } from "@/lib/api";
import { APPS, APP_GROUPS } from "@/lib/apps-catalog";
import { NoEntity, currentEntity } from "@/lib/entity";
import { MODULE_HREF } from "@/lib/module-routes";

import { Shop, type ShopApp } from "./shop";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("nav.marketplace") };
}

type Row = {
  name: string;
  number: number | null;
  label: string;
  kind: string;
  category: string;
  version: string;
  description: string;
  installed: boolean;
  requires: string[];
};

// Names of the manifest categories (sector apps take their /apps group instead).
const CATEGORY: Record<string, [string, string]> = {
  core: ["Outils communs", "Shared tools"],
  collaboration: ["Collaboration", "Collaboration"],
  commercial: ["Commercial et clients", "Sales and customers"],
  finance: ["Finance", "Finance"],
  operations: ["Opérations", "Operations"],
  hr: ["Ressources humaines", "Human resources"],
  governance: ["Gouvernance et conformité", "Governance and compliance"],
  health: ["Santé", "Health"],
  education: ["Éducation", "Education"],
  culture: ["Culture", "Culture"],
  agriculture: ["Agriculture, pêche et mines", "Agriculture, fishing and mining"],
  commerce: ["Commerce et restauration", "Retail and food"],
  services: ["Hébergement, loisirs et services", "Hospitality, leisure and services"],
  real_estate: ["Immobilier et construction", "Real estate and construction"],
  transport: ["Transport et logistique", "Transport and logistics"],
};

// French and English names of the add-ons (their manifests carry an English label only).
const ADDON_NAMES: Record<string, [string, string]> = {
  viewer: ["Lecteur intégré (PDF, images, vidéos)", "Integrated file viewer"],
  chat_workplaces: ["Espaces de travail dans la messagerie", "Workplaces in chat"],
  notifications_sms_whatsapp: ["Notifications par SMS et WhatsApp", "SMS and WhatsApp notifications"],
  sales_stock: ["Sorties de stock des ventes", "Stock issues from sales"],
  purchases_stock: ["Réassort par les achats", "Restocking from purchases"],
  accounting_sales_purchases: ["Écritures des ventes et achats", "Sales and purchases entries"],
  payroll_bank_transfer: ["Virements des salaires", "Salary transfers"],
  collections_sms: ["Relances SMS et WhatsApp", "SMS and WhatsApp reminders"],
  appointments_sms: ["Rappels SMS des rendez-vous", "Appointment SMS reminders"],
  microfinance_mobile_money: ["Remboursement par paiement mobile", "Mobile money repayments"],
  helpdesk_email_whatsapp: ["Tickets par e-mail et WhatsApp", "Tickets from email and WhatsApp"],
  payments_links: ["Envoi des liens de paiement", "Payment links by SMS and email"],
  projects_gantt: ["Gantt et dépendances", "Gantt chart and dependencies"],
  stock_barcode: ["Codes-barres et scan", "Barcodes and scanning"],
  payroll_cm_declarations: ["Déclarations CNPS et DIPE", "Cameroon payroll declarations"],
  accounting_dsf_cm: ["États SYSCOHADA et DSF", "SYSCOHADA statements and DSF"],
  archives_fulltext: ["Recherche plein texte", "Full-text search"],
  hospital_appointments: ["Accueil des rendez-vous", "Hospital reception"],
  hospital_insurance_billing: ["Bordereaux des assureurs", "Insurer claim forms"],
  accounting_payroll: ["Écritures de paie", "Payroll entries"],
  budgets_purchases: ["Engagement budgétaire des achats", "Purchase budget commitments"],
  contracts_billing: ["Facturation des contrats", "Contract billing"],
  subscriptions_dunning: ["Relances d'abonnements impayés", "Subscription dunning"],
  projects_timesheet_billing: ["Temps passés facturés", "Timesheet billing"],
  tasks_recurring: ["Tâches récurrentes", "Recurring tasks"],
  payroll_payslip_email: ["Bulletins par email", "Payslips by email"],
  stock_valuation_accounting: ["Valorisation comptable du stock", "Stock valuation"],
  sales_pricelists: ["Listes de prix", "Price lists"],
  purchases_tender: ["Appels d'offres fournisseurs", "Supplier tenders"],
  maintenance_stock: ["Pièces détachées en stock", "Spare parts from stock"],
  fleet_maintenance: ["Entretien des véhicules en maintenance", "Vehicle servicing in maintenance"],
  analytic_projects: ["Projets en analytique", "Projects in analytic accounting"],
  tasks_calendar: ["Échéances des tâches dans l'agenda", "Task due dates in the calendar"],
  hr_org_chart: ["Organigramme visuel", "Visual organisation chart"],
  ai_agents: ["Agents IA programmés", "Scheduled AI agents"],
  projects_raid: ["Risques et problèmes des projets", "Project risks and issues"],
  projects_portfolio: ["Portefeuille de projets (PMO)", "Project portfolio (PMO)"],
  projects_intake: ["Demandes de projet", "Project requests"],
  ai_skills: ["Compétences de rédaction de l'IA", "AI writing skills"],
  hr_self_service: ["Espace salarié", "Employee self-service"],
  communication_meta: ["Connecteur WhatsApp Business et Meta", "WhatsApp Business and Meta connector"],
  portal: ["Espace client en ligne", "Customer portal"],
  passenger_online_tickets: ["Billets de car en ligne", "Online bus tickets"],
  appointments_booking_page: ["Prise de rendez-vous en ligne", "Online booking page"],
  events_online_tickets: ["Billetterie en ligne", "Online ticketing"],
  rental_tenant_portal: ["Espace locataires", "Tenant portal"],
  school_parent_portal: ["Espace parents (école)", "School parent portal"],
  documents_sign: ["Signature électronique", "Electronic signature"],
  offline: ["Mode hors ligne", "Offline mode"],
  pos_offline: ["Caisse hors ligne", "Offline point of sale"],
  fleet_driver_app: ["Application chauffeur hors ligne", "Offline driver app"],
  microfinance_agent_app: ["Application agent de collecte", "Field collection agent app"],
  connectors: ["Connecteurs", "External connectors"],
  documents_sign_qualified: ["Signature qualifiée et horodatage", "Qualified signature and timestamping"],
  aml_sanctions_feed: ["Listes de sanctions ONU, UE, OFAC", "Sanctions lists feed"],
  hotel_channel_manager: ["Booking.com et Expedia", "Hotel channel manager"],
  laboratory_analyzers: ["Automates de laboratoire", "Laboratory analyzers"],
  travel_gds: ["Vols (Amadeus)", "Travel GDS (Amadeus)"],
  real_estate_portals: ["Portails immobiliers", "Real estate portals"],
  recruitment_job_boards: ["Page carrières et sites d'emploi", "Recruitment job boards"],
  attendance_biometric: ["Pointeuses", "Attendance terminals"],
  historical_archives_viewer: ["Visionneuse des archives", "Historical archives viewer"],
  historical_archives_ead: ["Normes d’échange (EAD, EAC, OAI-PMH)", "Archival standards (EAD, EAC, OAI-PMH)"],
  contracts_sign: ["Signature électronique des contrats", "Electronic signature of contracts"],
  correspondence_sign: ["Signature électronique des réponses", "Electronic signature of replies"],
  workflows_sign: ["Signature électronique des circuits", "Electronic signature in workflows"],
  fixed_assets_maintenance: ["Immobilisations et maintenance", "Fixed assets and maintenance"],
  ohs_maintenance: ["Dangers et maintenance", "Hazards and maintenance"],
  helpdesk_knowledge_base: ["Base de connaissances", "Knowledge base"],
  statistics_schedule: ["Envoi programmé des statistiques", "Scheduled statistics by email"],
  dashboards_share: ["Lien de partage des tableaux de bord", "Dashboard sharing link"],
  freight_customs_edi: ["Douane en ligne (Sydonia, GUCE)", "Customs EDI (Sydonia / GUCE)"],
  calendar_sync: ["Synchronisation Google Agenda et Outlook", "Calendar sync (Google, Outlook)"],
  treasury_bank_feeds: ["Relevés bancaires automatiques", "Bank feeds"],
  payments_card: ["Paiement par carte", "Card payments"],
  workflows_connectors: ["Connecteurs des circuits", "Workflow connectors"],
  payments_mobile_money: ["Paiement mobile (MoMo, Orange Money, Wave)", "Mobile money payments"],
  archives_antivirus_clamav: ["Antivirus ClamAV des archives", "ClamAV antivirus"],
  archives_storage_box: ["Stockage Box", "Box storage"],
  archives_storage_dropbox: ["Stockage Dropbox", "Dropbox storage"],
  archives_storage_gdrive: ["Stockage Google Drive", "Google Drive storage"],
  archives_storage_onedrive: ["Stockage OneDrive / SharePoint", "OneDrive / SharePoint storage"],
  archives_storage_s3: ["Stockage Amazon S3", "Amazon S3 storage"],
  archives_storage_webdav: ["Stockage WebDAV (Nextcloud, NAS…)", "WebDAV storage (Nextcloud, NAS…)"],
  archives_storage_smb: ["NAS / partage réseau (SMB)", "NAS / network share (SMB)"],
  correspondence_documents: ["Courrier : documents numériques", "Mail: digital documents"],
  correspondence_tasks: ["Courrier : tâches de traitement", "Mail: processing tasks"],
  historical_archives_portal: ["Portail des archives historiques", "Historical archives portal"],
  historical_archives_transfer: ["Versements vers les archives historiques", "Transfers to historical archives"],
  payroll_cm: ["Paie Cameroun", "Cameroon payroll"],
  treasury_accounting_link: ["Trésorerie : lien comptable", "Treasury: accounting link"],
  webmail_mail_registry: ["Webmail vers le registre du courrier", "E-mail to mail registry"],
  workplaces_archives: ["Classement des documents d'espace", "Filing of workspace documents"],
};

// Hidden from the shop: managed inside « Intelligence artificielle » (module 8).
const HIDDEN = new Set(["ai_shell", "ai_gateway"]);

/** Marketplace: every application, installed or not, like a shop (alphabetical, by category). */
export default async function MarketplacePage() {
  const { t, locale } = await getT();
  const en = locale.startsWith("en");
  let rows: Row[];
  let canManage = false;
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    const data = await request<{ data: Row[]; can_manage: boolean }>("GET", `/marketplace?entity=${entity.id}`);
    rows = data.data;
    canManage = data.can_manage;
  } catch (error) {
    return <ApiErrorState error={error instanceof NoEntity ? t("modules.title") : error} />;
  }

  const labelOf = (r: Row) => {
    const app = APPS.find((a) => a.module === r.name);
    if (app) return en ? app.en : app.fr;
    const named = ADDON_NAMES[r.name];
    return named ? named[en ? 1 : 0] : r.label;
  };
  const categoryOf = (r: Row): { key: string; label: string } => {
    // An add-on without a category takes the one of the app it extends (its first requirement).
    if (!r.category && r.kind === "addon") {
      const parent = rows.find((x) => x.name === r.requires[0]);
      if (parent && parent.name !== r.name) return categoryOf(parent);
    }
    const app = APPS.find((a) => a.module === r.name);
    const group = app && APP_GROUPS.find((g) => g.id === app.group);
    if (group) return { key: group.id, label: en ? group.en : group.fr };
    const key = r.category || "other";
    const same = APP_GROUPS.find((g) => g.id === key); // one name per key (e.g. finance)
    if (same) return { key, label: en ? same.en : same.fr };
    const named = CATEGORY[key];
    return { key, label: named ? named[en ? 1 : 0] : en ? "Other" : "Autres" };
  };
  const apps: ShopApp[] = rows
    .filter((r) => !HIDDEN.has(r.name))
    .map((r) => {
      const c = categoryOf(r);
      return {
        name: r.name,
        label: labelOf(r),
        number: r.number,
        kind: r.kind,
        version: r.version,
        description: r.description,
        installed: r.installed,
        category: c.key,
        categoryLabel: c.label,
        href: MODULE_HREF[r.name] ?? (APPS.some((a) => a.module === r.name) ? `/apps/${r.name}` : null),
        requires: r.requires.map((n) => labelOf(rows.find((x) => x.name === n) ?? { ...r, name: n, label: n })),
      };
    })
    .sort((a, b) => a.label.localeCompare(b.label, en ? "en" : "fr"));

  return (
    <>
      <ControlPanel crumbs={[{ label: t("nav.marketplace") }]} />
      <Shop apps={apps} canManage={canManage} en={en} />
    </>
  );
}
