# Rapport : chaque application face à un concurrent

*Date : 23 décembre 2026. Base : l'inventaire du code (objets et actions de chaque module) comparé aux fonctions publiques du concurrent le plus proche.*

## Comment lire ce rapport
- **Concurrent** : le logiciel qu'un client de ce métier citerait le plus souvent. Pour les métiers où nos clients sont surtout en Afrique francophone, j'ai privilégié le concurrent présent sur ce marché.
- **Ce qui nous manque** : les fonctions du concurrent dont l'inventaire ne montre ni objet ni action chez nous. Avant de lancer un chantier, il faut vérifier chaque point dans l'écran : une fonction peut exister sous un autre nom.
- **Priorité** :
  - **P1** : un client la demandera dès la démonstration ;
  - **P2** : utile pour gagner face au concurrent ;
  - **P3** : confort.

## Ce qui revient partout
Ces manques touchent la plupart des applications. Les traiter une fois dans le noyau profite à toutes :

| Manque transversal | Concurrents qui l'ont | Où le faire chez nous | Priorité |
|---|---|---|---|
| Application mobile hors ligne (terrain, caisse, livreurs) |  , Salesforce Field Service, Zoho | noyau : PWA hors ligne | P1 |
| Paiement mobile intégré (MTN MoMo, Orange Money, Wave) | solutions locales,   par modules tiers | module Paiements : passerelles | P1 |
| Envoi SMS et WhatsApp (rappels, reçus, alertes) |  , Zoho, HubSpot | noyau Notifications : canaux | P1 |
| Portail client ou usager (suivre son dossier, payer, télécharger) |  , Zoho, Dynamics | noyau : portail générique | P1 |
| Signature électronique des documents |   Sign, DocuSign, Yousign | moteur de documents | P2 |
| Visionneuse intégrée (PDF, images, vidéos) | tous | noyau (déjà dans la file d'attente) | P1 |
| Rapports planifiés envoyés par e-mail |  , Zoho Analytics | Statistiques et tableaux de bord | P2 |
| Modèles d'e-mails et de documents modifiables par métier | tous | moteur de documents | P2 |

## Gestion commerciale et commerce

| Application | Concurrent | Ce qui nous manque | Priorité |
|---|---|---|---|
| Contacts / CRM | HubSpot CRM,   CRM | pipeline d'opportunités avec étapes et montants, activités planifiées, scoring, fusion des doublons, campagnes e-mail | P1 |
| Ventes |   Ventes, Sage 100 Gestion commerciale | listes de prix par client, remises par volume, acomptes, commandes en plusieurs livraisons, devis en ligne signés par le client | P1 |
| Achats |   Achats, Sage 100 | appels d'offres fournisseurs avec comparaison, accords-cadres, rapprochement facture fournisseur / réception / commande | P1 |
| Stock |   Inventaire, Sage X3 | codes-barres et scanner, numéros de série, valorisation FIFO / coût moyen, réassort par prévision | P1 |
| Point de vente |   PdV, Loyverse | mode hors ligne, tiroir-caisse et imprimante ticket, paiement mobile, écran client | P1 |
| Boutique | Shopify, WooCommerce | site de vente en ligne, panier, livraison, avis clients | P2 |
| Quincaillerie / matériaux | logiciels de négoce (Sage, Kerridge) | ventes au mètre ou à la coupe, devis chantier, livraison sur site, remises par corps de métier | P2 |
| Commerce de gros |  , Sage X3 | commandes par représentant sur mobile, tarifs par zone, ristournes de fin d'année | P2 |
| Contrats | Ironclad,   Sign | bibliothèque de clauses, signature électronique, alertes d'échéance par e-mail | P2 |
| Abonnements | Chargebee,   Abonnements | facturation à l'usage, relances de paiement automatiques, indicateurs MRR et churn | P2 |
| Adhésions | Wild Apricot | portail adhérent, renouvellement en ligne, annuaire des membres | P3 |
| Boulangerie | logiciels de boulangerie (Optimum, Bake Pro) | planification de production par prévision de ventes, étiquetage des allergènes, commandes clients récurrentes | P2 |
| Restaurant | Lightspeed,   PdV Restaurant | écran cuisine, commandes à la table depuis tablette, réservations, livraison | P2 |
| Traiteur | Caterease | dégustations, plans de salle, allergènes par convive | P3 |
| Station-service | logiciels de gestion de station (Petrosoft) | lecture automatique des volucompteurs, cartes carburant flotte, rapprochement des jaugeages | P2 |
| Concession automobile | DealerSocket, Dealer.com | financement et leasing, publication d'annonces, gestion des immatriculations | P3 |

## Finance

| Application | Concurrent | Ce qui nous manque | Priorité |
|---|---|---|---|
| Comptabilité | Sage 100 Comptabilité,   Comptabilité | états financiers SYSCOHADA prêts à déposer (DSF), télédéclaration, rapprochement bancaire automatique par flux | P1 |
| Analytique | Sage,   | budgets analytiques avec écarts, répartition par clés à la saisie | P3 |
| Budgets | Planful, Sage | versions de budget et simulations, prévisions glissantes | P2 |
| Trésorerie | Kyriba, Agicap | connexion bancaire automatique, prévision par scénarios | P2 |
| Paiements | Stripe, CinetPay | passerelles de paiement mobile et carte, liens de paiement | P1 |
| Recouvrement | Upflow, Sidetrade | portail débiteur, paiement en ligne depuis la relance, score de risque client | P2 |
| Immobilisations | Sage Immobilisations | amortissement fiscal et comptable en parallèle, étiquettes code-barres pour l'inventaire | P3 |
| Microfinance | Mifos / Apache Fineract, Perfect Vision | application agent sur mobile, paiement mobile des échéances, centrale des risques | P1 |
| Conformité LBC/FT | ComplyAdvantage, Refinitiv World-Check | listes de sanctions mises à jour automatiquement, filtrage en temps réel | P1 |
| Conformité financière | outils des régulateurs (COBAC) | export au format exact du régulateur | P2 |
| Transfert d'argent | logiciels d'agrégateurs (Thunes, solutions locales) | API vers les réseaux de paiement mobile, contrôles KYC par photo | P2 |
| Courtage en assurance | Applied Epic, logiciels de courtage africains | tarification connectée aux assureurs, espace assuré en ligne | P2 |
| Tontines | applications de tontine (Njangi, Kolo) | application mobile des membres, cotisation par paiement mobile | P2 |
| Cabinet juridique / comptable | Clio, Pennylane | portail client avec dépôt de pièces, saisie des heures sur mobile | P2 |

## Ressources humaines

| Application | Concurrent | Ce qui nous manque | Priorité |
|---|---|---|---|
| Dossiers RH | BambooHR,   Employés | libre-service salarié (consulter, demander), organigramme visuel interactif | P1 |
| Temps et congés | Kelio,   Congés | pointage par badge ou visage, géolocalisation du pointage mobile | P2 |
| Paie | Sage Paie, logiciels de paie camerounais | virements de masse vers la banque, télédéclaration CNPS / DIPE, bulletins envoyés par e-mail | P1 |
| Planning | Deputy, Skello | application mobile des équipes, échanges de créneaux depuis le téléphone | P2 |
| Formation | Cornerstone | catalogue en ligne avec inscription libre, lien vers l'e-learning | P3 |
| Recrutement | Recruitee,   Recrutement | publication multi-sites d'emploi, page carrières, analyse automatique des CV | P2 |
| SST | Enablon, Intelex | application mobile d'inspection, statistiques TF/TG automatiques | P2 |

## Collaboration

| Application | Concurrent | Ce qui nous manque | Priorité |
|---|---|---|---|
| Courrier | Maarch Courrier, Alfresco | numérisation avec lecture automatique (OCR) à l'enregistrement, signature électronique des réponses | P1 |
| Archives / GED | Alfresco, M-Files | recherche plein texte dans le contenu des fichiers, visionneuse intégrée | P1 |
| Tâches | Asana, Todoist | tâches récurrentes, vue calendrier, rappels mobiles | P2 |
| Projets |   ,   Projet | diagramme de Gantt avec dépendances, feuilles de temps liées à la facturation | P1 |
| Calendrier | Google Agenda, Outlook | synchronisation bidirectionnelle avec Google et Outlook, visioconférence intégrée | P1 |
| Messagerie interne | Slack, Teams | appels audio et vidéo, fils de discussion (réponses), application mobile | P2 |
| Webmail | Outlook, Gmail | calendrier dans le webmail, réponses suggérées | P3 |
| Espaces de travail | SharePoint, Confluence | coédition de documents en direct, wiki | P2 |
| Workflows | Power Automate, Zapier | connecteurs vers des services externes (bibliothèque d'intégrations) | P2 |
| Rendez-vous | Calendly | page de réservation publique, paiement à la réservation | P1 |

## Opérations et gouvernance

| Application | Concurrent | Ce qui nous manque | Priorité |
|---|---|---|---|
| Maintenance | IBM Maximo,   Maintenance | application mobile technicien, QR code sur les équipements, capteurs connectés (IoT) | P2 |
| Interventions terrain | Salesforce Field Service, Praxedo | planification optimisée des tournées, signature du client sur mobile | P1 |
| Helpdesk | Zendesk, Freshdesk | tickets créés depuis l'e-mail et WhatsApp, base de connaissances publique, enquête de satisfaction | P1 |
| Qualité | Qualios, Ennov | gestion documentaire qualité (versions approuvées), audits fournisseurs | P2 |
| Tableaux de bord | Power BI, Metabase | partage externe d'un tableau de bord, alertes par e-mail | P3 |
| Affaires juridiques | Legisway | registre des délégations de pouvoir, bibliothèque de modèles d'actes | P3 |
| Audit interne | TeamMate+, AuditBoard | questionnaires envoyés aux audités, cartographie des risques visuelle | P3 |
| Données personnelles | OneTrust | bandeau et registre des consentements web, demandes d'accès en ligne | P2 |

## Transport et logistique

| Application | Concurrent | Ce qui nous manque | Priorité |
|---|---|---|---|
| Livraisons et flotte | Fleetio, Onfleet | application chauffeur hors ligne, preuve de livraison photo et signature | P1 |
| Coursier | Onfleet, Tookan | application commerçant pour commander, suivi public pour le destinataire | P2 |
| Transit | CargoWise | échange électronique avec la douane (Sydonia / GUCE), suivi des conteneurs par les compagnies | P1 |
| Entrepôt (WMS) | Manhattan,   Inventaire | terminaux de scan, étiquettes transporteurs | P2 |
| Garage | logiciels de garage (Sidexa, Kerridge) | catalogue de pièces constructeur, envoi du devis par SMS avec accord en ligne | P2 |
| Location de véhicules | Rent Centric, RentSyst | réservation en ligne, état des lieux photo sur mobile, télématique | P2 |
| Transport de voyageurs | Busbud, logiciels des agences | vente de billets en ligne et par paiement mobile, contrôle des billets sur mobile | P1 |

## Immobilier et construction

| Application | Concurrent | Ce qui nous manque | Priorité |
|---|---|---|---|
| Gestion locative | Yardi, Lodgis | paiement du loyer par paiement mobile, espace locataire | P1 |
| Syndic | Vilogi | extranet des copropriétaires, vote en ligne en assemblée | P2 |
| Agence immobilière | Apimo, Hektor | diffusion vers les portails d'annonces, visite virtuelle | P2 |
| BTP | Procore, Batappli | plans et annotations sur mobile, photos géolocalisées du chantier | P2 |

## Santé

| Application | Concurrent | Ce qui nous manque | Priorité |
|---|---|---|---|
| Hôpital / clinique | OpenMRS,   Santé (tiers) | prise de rendez-vous, facturation des tiers payants et assurances, imagerie (DICOM) | P1 |
| Laboratoire | OpenELIS, LabWare | connexion aux automates d'analyse, résultats envoyés au patient | P2 |
| Pharmacie | logiciels d'officine (LGPI) | commandes automatiques aux grossistes, alertes d'interactions médicamenteuses | P2 |
| Cabinet dentaire | Dentrix, Julie | imagerie radiologique, rappels SMS | P3 |
| Paramédical | Doctolib (cabinets) | réservation en ligne, téléconsultation | P2 |
| Opticien | logiciels d'optique (Optimum) | prise de mesures connectée, tiers payant mutuelles | P3 |
| Vétérinaire | Vetup, ezyVet | rappels de vaccins par SMS, boutique de produits | P3 |
| Maison de retraite | Netsoins | transmissions entre équipes sur tablette, accès des familles | P3 |

## Éducation, culture, services, agriculture

| Application | Concurrent | Ce qui nous manque | Priorité |
|---|---|---|---|
| École | Pronote,   Éducation (tiers) | portail des parents (notes, absences, paiement des frais), emploi du temps | P1 |
| Université | Apogée, Sakai | candidatures en ligne, emploi du temps des salles | P2 |
| E-learning | Moodle | vidéos hébergées et suivi de lecture, classes virtuelles | P2 |
| Centre de formation | Digiforma | catalogue public avec inscription, signature électronique de présence | P2 |
| Bibliothèque | Koha | catalogue public en ligne (OPAC), import de notices (Z39.50) | P2 |
| Musée | CollectiveAccess | collection en ligne, billetterie | P3 |
| Archives historiques | AtoM | import et export EAD / EAC, interopérabilité OAI-PMH | P2 |
| Hôtel | Cloudbeds, Opera | channel manager (Booking, Expedia), moteur de réservation | P1 |
| Événements | Eventbrite | billetterie en ligne et scan des billets sur mobile | P1 |
| Salle de sport | Mindbody | application des membres, réservation des cours en ligne | P2 |
| Salon de beauté | Fresha | réservation en ligne, rappels SMS | P2 |
| Cinéma et théâtre | Vista | vente de places en ligne avec plan de salle | P2 |
| Parc de loisirs | accesso | billets datés en ligne, bracelets connectés | P3 |
| Pressing | CleanCloud | SMS « prêt à retirer », collecte et livraison | P3 |
| Atelier de réparation | RepairShopr | suivi public de la réparation, SMS d'avancement | P3 |
| Pompes funèbres | logiciels funéraires (Funeral Manager) | avis de décès en ligne, contrats obsèques | P3 |
| Agence de voyages | Travefy | réservation connectée aux GDS (Amadeus), itinéraire client en ligne | P2 |
| Club sportif | TeamSnap, Assoconnect | application des licenciés, paiement des cotisations | P3 |
| Exploitation agricole | Farmbrite, Agrivi | cartes des parcelles, météo, application terrain hors ligne | P2 |
| Élevage | Farmbrite | identification RFID des animaux | P3 |
| Pêche et aquaculture | logiciels de traçabilité (Trace One) | capteurs de qualité d'eau connectés | P3 |
| Mines et carrières | Deswik, Micromine | pont-bascule connecté, modèle géologique | P3 |

## Ce que je recommande d'abord
1. **Paiement mobile** (MoMo, Orange Money) dans le module Paiements. Il débloque à lui seul la caisse, la location, l'école, la microfinance, les tontines et la billetterie.
2. **SMS et WhatsApp** dans les notifications : rappels, reçus et alertes dans plus de 30 applications.
3. **Portail générique** client, usager ou parent : suivre un dossier, payer, télécharger.
4. **Application mobile hors ligne** (PWA) pour la caisse, le terrain, les livreurs et l'inspection.
5. **Visionneuse intégrée et recherche plein texte** dans les fichiers (Archives, Courrier, Espaces de travail).

Les extensions qui comblent ces manques sont dans le rapport voisin, [rapport-addons.md](rapport-addons.md).
