import {
  Activity, AlarmClock, Archive, ArrowLeftRight, Award, Baby, Banknote, Barcode, BedDouble, Bell, BookMarked,
  BookOpen, Boxes, Briefcase, Building2, Bus, Calculator, Calendar, CalendarClock, Car, ClipboardCheck,
  ClipboardList, Coins, Contact, CreditCard, Dumbbell, Factory, File, FileCheck, FileSignature, FileText,
  Fish, Flag, FlaskConical, Folder, Fuel, Gavel, GitBranch, Globe, GraduationCap, Hammer, HandCoins,
  HardHat, HeartPulse, History, Home, Hotel, IdCard, Inbox, KeyRound, Landmark, Layers, Leaf, LibraryBig,
  ListChecks, ListOrdered, MapPin, Megaphone, MessageSquare, Microscope, Package, PackageCheck, PawPrint,
  PenLine, Percent, Pill, Plane, Receipt, RefreshCw, Repeat, Ruler, Scale, ScrollText, Settings2, Shapes,
  Shield, ShieldAlert, ShieldCheck, ShoppingCart, Sprout, Star, Stethoscope, Store, Tag, Target, Ticket,
  Timer, Tractor, Truck, Trophy, UserCheck, UserCog, UserPlus, Users, Utensils, Wallet, Warehouse,
  Wrench, CircleHelp, ListTodo, Tags, Clapperboard, Scissors, Shirt, Glasses, Syringe, Bone,
  Mail, LayoutGrid, PieChart, HandHelping, HardDrive, Workflow, Sparkles, Lock, Database, Plug, Webhook,
  ChartNoAxesCombined, BarChart3, BadgeCheck, Headset, Hourglass, Users2, Upload,
  type LucideIcon,
} from "lucide-react";

/**
 * Icon of a kind of record on the generic /apps screens. A module may name one (VResource.icon /
 * Model.omni_icon); otherwise it is guessed from the slug and the label, so a new module needs nothing.
 * Rules are tried in order: the more specific words first.
 */
const RULES: [RegExp, LucideIcon][] = [
  [/statisti/, BarChart3],
  [/releve|statement|extrait/, ScrollText],
  [/corridor|itineraire|route/, MapPin],
  [/correspondant/, Briefcase],
  [/quiz|question|qcm|examen|exam/, CircleHelp],
  [/reponse|answer|option|choix|choice/, ListChecks],
  [/tentative|attempt|score|note|grade|resultat|result/, Award],
  [/devoir|assignment|copie|submission|homework|correction/, PenLine],
  [/lecon|lesson|chapitre|chapter|module_cours|syllabus/, BookOpen],
  [/progress|suivi|achevement|completion/, Activity],
  [/cours|course|formation|training|classe|class|programme|curriculum/, GraduationCap],
  [/inscription|enrol|enroll|registration|adhesion|admission|subscri|abonn/, UserPlus],
  [/(^|_)eleve|etudiant|student|apprenant|learner|stagiaire|trainee/, GraduationCap],
  [/enseignant|teacher|formateur|trainer|professeur|instructor/, UserCheck],
  [/presence|attendance|pointage|check_in|checkin/, UserCheck],
  [/patient|malade/, HeartPulse],
  [/consultation|soin|care|treatment|traitement|visite_med/, Stethoscope],
  [/ordonnance|prescription|medicament|drug|pharma|pill/, Pill],
  [/vaccin|injection/, Syringe],
  [/labo|laborat|analyse|sample|echantillon|prelevement/, FlaskConical],
  [/microscop|examen_bio/, Microscope],
  [/lit|bed|chambre|room|hebergement|sejour|stay/, BedDouble],
  [/hotel|reservation_ch/, Hotel],
  [/animal|pet|veterin|chien|chat_|betail|livestock|elevage/, PawPrint],
  [/os_|bone|radio/, Bone],
  [/lunette|optic|glass|monture/, Glasses],
  [/vehicule|vehicle|voiture|car_|auto|flotte|fleet/, Car],
  [/bus|trajet|trip|ligne_trans|passenger|voyage/, Bus],
  [/vol|flight|avion|billet_av/, Plane],
  [/livraison|delivery|expedition|shipment|transport|tournee|round|colis|parcel|courier|fret|freight/, Truck],
  [/carburant|fuel|pompe|cuve|tank/, Fuel],
  [/reparation|repair|intervention|work_order|ordre_de_travail|maintenance|panne|garage/, Wrench],
  [/piece|part|spare|composant/, Settings2],
  [/chantier|construction|site|ouvrage/, HardHat],
  [/outil|tool|equipement|equipment|materiel|machine/, Hammer],
  [/usine|production|fabrication|manufactur/, Factory],
  [/mine|extraction|gisement/, HardHat],
  [/parcelle|plot|champ|field|culture|crop|recolte|harvest|semis/, Sprout],
  [/tracteur|agri|farm|ferme|exploitation/, Tractor],
  [/peche|fish|poisson|capture|catch/, Fish],
  [/plante|leaf|intrant/, Leaf],
  [/stock|inventaire|inventory|mouvement/, Boxes],
  [/entrepot|warehouse|magasin_st|depot|emplacement|location|bin/, Warehouse],
  [/reception|receipt_goods|bon_de_reception|arrivage/, PackageCheck],
  [/produit|product|article|item|sku/, Package],
  [/code_barre|barcode|lot|serial|serie/, Barcode],
  [/categor|famille|family|type|kind|nature/, Tags],
  [/etiquette|tag|label/, Tag],
  [/commande|order|bon_de_commande|purchase/, ShoppingCart],
  [/vente|sale|caisse|ticket_caisse|pos/, Store],
  [/devis|quote|proforma|estimate/, FileSignature],
  [/facture|invoice|avoir|credit_note/, Receipt],
  [/paiement|payment|reglement|encaissement|versement|deposit|depot_/, CreditCard],
  [/remboursement|refund|echeance|installment|instalment/, Repeat],
  [/pret|loan|credit|microfin/, HandCoins],
  [/epargne|saving|tontine|cotisation|contribution|part_soc/, Coins],
  [/transfert|transfer|change|exchange|remise/, ArrowLeftRight],
  [/compte|account|wallet|portefeuille|caisse_/, Wallet],
  [/banque|bank|tresor|treasury/, Landmark],
  [/budget|depense|expense|cout|cost|charge/, Calculator],
  [/taxe|tax|tva|impot|retenue/, Percent],
  [/salaire|paie|payslip|payroll|prime|bonus/, Banknote],
  [/ecriture|entry|journal|ledger|grand_livre|immobilis|asset/, BookMarked],
  [/tarif|prix|price|rate|bareme|fee|frais/, Tag],
  [/loyer|rent|bail|lease|quittance/, KeyRound],
  [/logement|property|bien|lot_imm|appartement|immeuble|copro|condo|local/, Building2],
  [/maison|home|residence|foyer|household/, Home],
  [/contrat|contract|convention|accord|agreement/, FileSignature],
  [/sinistre|claim|police_ass|insurance|assurance|garantie|warranty/, Shield],
  [/risque|risk|incident|alerte|alert|non_conform|nonconform|reclamation|complaint|plainte/, ShieldAlert],
  [/audit|controle|control|inspection|verification|check|conformite|compliance|kyc/, ShieldCheck],
  [/dossier_jur|affaire|matter|litige|case|proces|audience|hearing/, Gavel],
  [/loi|regle|rule|policy|politique|procedure|reglement/, Scale],
  [/client|customer|patient_|beneficiaire|beneficiary|membre|member|adherent|abonne/, Contact],
  [/fournisseur|supplier|vendor|prestataire|transporteur|carrier|compagnie|company|partenaire|partner/, Briefcase],
  [/employe|employee|agent|staff|personnel|collaborat/, Users],
  [/candidat|applicant|recrutement|recruit|offre_emploi|job/, UserCog],
  [/contact|personne|person|people|famille_|parent/, Users],
  [/enfant|child|bebe|baby/, Baby],
  [/identite|identity|piece_id|passport|carte_id|badge/, IdCard],
  [/sport|gym|seance_sp|abonnement_sp|coach|fitness/, Dumbbell],
  [/competition|match|tournoi|tournament|trophee/, Trophy],
  [/evenement|event|manifestation|spectacle|show|seance|session|projection/, Clapperboard],
  [/billet|ticket|entree|admission_/, Ticket],
  [/rendez|appointment|reservation|booking|agenda|planning|schedule|creneau|slot/, CalendarClock],
  [/horaire|shift|equipe_|garde|rota/, Timer],
  [/calendrier|calendar|date|periode|period|annee|year|exercice/, Calendar],
  [/rappel|reminder|relance|notification/, Bell],
  [/delai|deadline|retard|overdue|sla/, AlarmClock],
  [/repas|menu|plat|recette|recipe|cuisine|restaurant|table|catering|traiteur/, Utensils],
  [/coiffure|salon|beaute|beauty|soin_esth/, Scissors],
  [/linge|laundry|pressing|vetement|garment/, Shirt],
  [/projet|project|jalon|milestone|phase|lot_trav/, Target],
  [/tache|task|action|todo|activite|activity/, ListTodo],
  [/etape|step|stage|workflow|circuit|transition|declencheur|trigger|execution|run/, GitBranch],
  [/historique|history|log|trace|journal_ev|version|modification|change_log/, History],
  [/archive|versement|transfer_arch|fonds|serie_arch|producteur/, Archive],
  [/document|piece_jointe|attachment|fichier|file|scan|numerisation/, FileText],
  [/dossier|folder|classeur|boite|box/, Folder],
  [/registre|register|inventaire_arch|catalogue|catalog|bibliotheque|library|ouvrage_|livre|book/, LibraryBig],
  [/certificat|certificate|attestation|diplome|diploma|acte|deed/, FileCheck],
  [/rapport|report|bilan|compte_rendu|minutes|pv/, ScrollText],
  [/message|chat|conversation|commentaire|comment|note_|avis|review/, MessageSquare],
  [/annonce|announcement|campagne|campaign|communication/, Megaphone],
  [/courrier|mail|correspondance|inbox|reception_/, Inbox],
  [/adresse|address|lieu|place|zone|region|localisation|site_|agence|branch|point_de/, MapPin],
  [/pays|country|langue|language|devise|currency/, Globe],
  [/objectif|goal|indicateur|kpi|evaluation|appraisal/, Target],
  [/qualite|quality|satisfaction|enquete|survey|feedback/, Star],
  [/mesure|measure|unite|unit|dimension|taille/, Ruler],
  [/ligne|line|detail|poste_|entry_line/, ListOrdered],
  [/niveau|level|grade_|couche|layer/, Layers],
  [/drapeau|flag|statut|status|etat/, Flag],
  [/renouvel|renewal|recurr|periodic/, RefreshCw],
  [/formulaire|form|questionnaire|checklist|liste_de_contr/, ClipboardCheck],
  [/demande|request|requete|requisition|besoin/, ClipboardList],
];

/** Icons a module may name explicitly (kebab-case, as on lucide.dev). */
const NAMED: Record<string, LucideIcon> = Object.fromEntries(
  RULES.map(([, icon]) => [kebab(icon.displayName ?? ""), icon]).filter(([k]) => k),
);

function kebab(name: string): string {
  return name.replace(/([a-z0-9])([A-Z])/g, "$1-$2").toLowerCase();
}

function norm(s: string): string {
  return s
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "_");
}

export function recordIcon(r: { slug: string; label_plural?: string; label?: string; icon?: string }): LucideIcon {
  if (r.icon && NAMED[r.icon]) return NAMED[r.icon];
  // The slug first (stable, English or French), then the label.
  for (const text of [norm(r.slug), norm(r.label_plural ?? r.label ?? "")]) {
    for (const [re, icon] of RULES) if (re.test(text)) return icon;
  }
  return File;
}

/** Short label for the top menu: no parenthesis, the first words up to ~14 characters (full one in the tooltip). */
export function shortLabel(label: string, explicit?: string, max = 14): string {
  const s = cutLabel(label, explicit, max);
  return s.charAt(0).toUpperCase() + s.slice(1);
}

function cutLabel(label: string, explicit: string | undefined, max: number): string {
  if (explicit) return explicit;
  let s = label.replace(/\s*\([^)]*\)\s*/g, " ").trim();
  if (s.length <= max) return s;
  for (const cut of [" de ", " des ", " du ", " d'", " et ", " par ", " pour ", " of ", " and ", " by ", " for ", ",", " – ", " - "]) {
    const at = s.toLowerCase().indexOf(cut);
    if (at > 2) s = s.slice(0, at).trim();
    if (s.length <= max) return s;
  }
  const words = s.split(/\s+/);
  let out = words[0];
  for (const w of words.slice(1)) {
    if ((out + " " + w).length > max) break;
    out += " " + w;
  }
  return out.length > max + 4 ? `${out.slice(0, max - 1)}…` : out;
}

/** Icons of applications that have no launcher image (home page and hub tiles). */
const MODULES: Record<string, LucideIcon> = {
  chat: MessageSquare,
  webmail: Mail,
  workflows: Workflow,
  workplaces: LayoutGrid,
  public_tenders: Gavel,
  budgets: Calculator,
  analytic: PieChart,
  collections: HandHelping,
  ohs: HardHat,
  ai_assistant: Sparkles,
  statistics: BarChart3,
  ai_shell: Sparkles,
  ai_gateway: Plug,
  privacy: Lock,
  data_import: Upload,
  api: Webhook,
  quality: BadgeCheck,
  helpdesk: Headset,
  internal_audit: ShieldCheck,
  legal: Gavel,
  historical_archives: Archive,
  attendance: UserCheck,
  shifts: Hourglass,
  recruitment: UserCog,
  training: GraduationCap,
  payroll: Banknote,
  hr: Users2,
  tax_engine: Percent,
  treasury: Landmark,
  fixed_assets: Building2,
  cloud_billing: HardDrive,
  dashboards: ChartNoAxesCombined,
  documents: Database,
};

export function moduleIcon(name: string): LucideIcon {
  if (MODULES[name]) return MODULES[name];
  const icon = recordIcon({ slug: name });
  return icon === File ? Shapes : icon;
}
