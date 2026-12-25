# Omni : catalogue des modules

ERP modulaire et **open source**, suite d'ERP-Ultima, avec une offre en ligne sur abonnement (voir section 14). Un noyau commun sur lequel chaque client active les modules dont il a besoin. Conçu pour fonctionner dans tous les pays grâce à des **packs pays** (voir section 8). Chaque module peut être enrichi par des **add-ons** développés et installés à part (voir section 9). Les besoins non couverts se configurent avec **Omni Studio** (section 10), et chaque module peut être piloté par des agents IA via son **add-on MCP** (section 11), ces agents pouvant collaborer entre eux grâce à l'**add-on A2A** (section 12).

**Total : 136 modules** (67 transversaux + 69 verticaux), plus des add-ons, des packs pays et un serveur MCP par module. Les numéros sont des identifiants stables, pas un ordre

---

## 1. Noyau (1–8, 81, 120–124)

| # | Module | Fonctions essentielles | Requiert |
|---|--------|------------------------|----------|
| 1 | Organisations | Structure : organisation, entités (filiales, agences), unités (directions, services), postes ; modules activés par entité (voir section 13) | — |
| 2 | Utilisateurs et accès | Comptes, 2FA, SSO, affectations aux postes et groupes, droits par module, périmètre et durée (voir section 13) | 1 Organisations |
| 3 | Registre de modules | Activation par client, dépendances, prix par module (Omni Cloud uniquement) | 1 Organisations |
| 4 | Localisation | Toutes langues (dont écriture de droite à gauche), formats de date/nombre/adresse, fuseaux horaires, calendriers locaux, unités de mesure | 1 Organisations |
| 5 | Notifications | In-app, email, SMS, WhatsApp, push | 2 Utilisateurs |
| 6 | Audit et sécurité | Journal des actions, sauvegardes, chiffrement | 2 Utilisateurs |
| 7 | API et intégrations | REST, webhooks, import/export Excel | 2 Utilisateurs, 6 Audit |
| 8 | Intelligence artificielle | Application de gestion de l'IA (fournisseurs, profils, accès, mentions, diagnostic) ; recherche, résumés, saisie vocale, rapports ; historique et mémoire personnelle indexée et classée | 7 API |
| 81 | Omni Studio | Constructeur no-code : objets, champs, écrans, règles et rapports sur mesure (voir section 10) | 3 Registre, 7 API |
| 120 | Produits et services | Catalogue central partagé par tous les modules : articles, services, unités de mesure, catégories, prix de base | — |
| 121 | Moteur de documents | Modèles PDF, impression, numérotation légale des pièces, mentions obligatoires, en-têtes par entité | — |
| 122 | Recherche globale | Recherche unique dans tous les modules activés, filtrée selon les droits de l'utilisateur | — |
| 123 | Import et migration | Assistant d'import Excel/CSV, correspondance des champs, reprise depuis Sage, QuickBooks,  , ERP-Ultima | 7 API |
| 124 | Facturation Omni Cloud | Forfaits, essais gratuits, facturation des modules et add-ons, quotas MCP et A2A (édition Cloud uniquement) | 3 Registre |

## 2. Collaboration et communication (9–16, 73, 116, 130–132, 135)

| # | Module | Fonctions essentielles | Requiert |
|---|--------|------------------------|----------|
| 9 | Contacts / CRM | Fiches, segments, pipeline, historique | — |
| 10 | Calendrier | Agenda partagé, rappels, synchro Google/Outlook | — |
| 11 | Rendez-vous | Réservation en ligne, créneaux, confirmation SMS | 9 Contacts, 10 Calendrier |
| 12 | Tâches | Sous-tâches, assignation, échéances, Kanban | — |
| 13 | Projets | Jalons, Gantt, budget, temps passé | 12 Tâches |
| 14 | Archivage / GED | Plan de classement, versions, durées de conservation, OCR | — |
| 15 | Messagerie interne | Canaux publics, privés, d'annonces et d'unité, messages directs et de groupe, fils, réactions, mentions, fichiers, présence, modération et conservation | — (5 Notifications si activé) |
| 16 | Workflows | Circuits d'approbation (étapes, affectation utilisateur/unité/poste/supérieur, délégations, liens externes), formulaires dynamiques, calendriers ouvrés, signatures et pièces, relances et escalades, déclencheurs sur événements | 12 Tâches |
| 137 | Espaces de travail | Espaces collaboratifs (modèles, quotas, cycle de vie), membres et rôles, groupes, invitations et demandes d'adhésion, documents versionnés avec verrou et droits par dossier, liens de partage externes, conversations, forum, actualités, fil d'activité | — |
| 138 | Messagerie électronique | Comptes IMAP/SMTP au mot de passe chiffré, boîtes partagées et délégués, dossiers, conversations, pièces jointes, étiquettes, règles de tri, doublons, file d'envoi avec reprises | — |
| 139 | Console IA | Langage de commande compact pour l'IA et les personnes, sur toutes les ressources du kit, avec les droits de l'utilisateur, politique par module, aperçu puis confirmation des écritures, passerelle MCP à jetons ; onglet Diagnostic de l'application Intelligence artificielle | — |
| 140 | Passerelle IA | Relie l'IA à toutes les applications sans code dans les modules (découverte des routes, actions et champs), panneau de chat latéral avec liens vers les résultats, échanges compacts (commandes groupées, historique réduit), droits de la personne connectée ; mentions @IA dans le chat, les espaces de travail et les notes | — |
| 116 | Correspondances | Registre du courrier entrant et sortant, numéro d'ordre, expéditeur et destinataire, imputation, suivi des réponses et des délais | 9 Contacts |
| 73 | Communication | Plan de communication, publications planifiées sur les réseaux sociaux, communiqués et relations presse, annonces internes et intranet, boîte de réception unifiée (WhatsApp, email, chat, réseaux sociaux), charte graphique et banque de visuels, statistiques d'audience | 9 Contacts |
| 130 | Site web / CMS | Constructeur de site par blocs, pages, blog, formulaires de contact, multilingue | — |
| 131 | Base de connaissances | Wiki interne, procédures, recherche, versions | — |
| 132 | Enquêtes et sondages | Questionnaires, enquêtes de satisfaction, votes, résultats | 9 Contacts |
| 135 | Accueil des visiteurs | Registre des visiteurs, badges, prévenir l'hôte à l'arrivée | 9 Contacts |

## 3. Commercial et relation client (17–24, 74–76, 79, 126, 133)

| # | Module | Fonctions essentielles | Requiert |
|---|--------|------------------------|----------|
| 17 | Ventes | Devis, commandes, factures, avoirs | 9 Contacts, 26 Moteur fiscal, 120 Produits et services |
| 18 | Achats | Demandes, bons de commande, réceptions, fournisseurs | 9 Contacts, 26 Moteur fiscal, 120 Produits et services |
| 19 | Stock | Multi-entrepôts, lots, péremption, inventaires, alertes | 120 Produits et services |
| 20 | Point de vente | Caisse hors-ligne, codes-barres, tickets | 17 Ventes, 19 Stock, 27 Trésorerie |
| 21 | E-commerce | Boutique en ligne, panier, stock synchronisé | 17 Ventes, 19 Stock, 28 Paiements |
| 22 | Portail client | Factures, paiements, demandes, suivi | 9 Contacts, 17 Ventes |
| 23 | Fidélité | Points, coupons, cartes cadeaux | 9 Contacts, 17 Ventes |
| 24 | Marketing | Campagnes SMS/WhatsApp/email, statistiques | 9 Contacts, 5 Notifications |
| 74 | Service client / tickets (clients externes) | Réclamations, SAV, files d'attente, délais garantis (SLA), base de connaissances | 9 Contacts |
| 75 | Abonnements | Facturation récurrente, formules, renouvellements, relances, résiliations | 9 Contacts, 17 Ventes, 28 Paiements |
| 76 | Contrats | Modèles, échéances, renouvellements, avenants, alertes | 9 Contacts |
| 79 | Adhésions et cotisations | Membres, cartes, suivi des cotisations, droits d'accès ; facturation par add-on (associations, clubs, coopératives) | 9 Contacts |
| 126 | Recouvrement | Créances clients, balance âgée, relances graduées, échéanciers, promesses de paiement | 9 Contacts, 17 Ventes |
| 133 | Portail fournisseurs | Dépôt de factures, réponses aux appels d'offres, suivi des paiements | 18 Achats |

## 4. Finance et contrôle de gestion (25–30, 80, 119, 127)

| # | Module | Fonctions essentielles | Requiert |
|---|--------|------------------------|----------|
| 25 | Comptabilité multi-référentiels | Plans comptables par pays (SYSCOHADA, PCG, IFRS, US GAAP…), exercices décalés, consolidation multi-pays | 4 Localisation, pack pays |
| 26 | Moteur fiscal mondial | TVA, GST, taxes de vente, retenues à la source, facturation électronique obligatoire, déclarations par pays | 4 Localisation, pack pays |
| 27 | Trésorerie | Banques, caisses, rapprochement, prévisions ; liaison comptable par add-on | — |
| 28 | Paiements | Passerelles par région (Mobile Money, M-Pesa, Stripe, PayPal, SEPA, UPI, Pix, Alipay…), multi-devises, taux de change | 27 Trésorerie |
| 29 | Budgets | Prévisionnel, écarts par centre de coût | 25 Comptabilité |
| 30 | Immobilisations | Registre, amortissements, cessions | 25 Comptabilité |
| 80 | Notes de frais | Saisie depuis le téléphone, photo du justificatif, plafonds, approbation, remboursement | 31 Dossiers RH, 16 Workflows, 27 Trésorerie |
| 119 | Contrôle de gestion | Comptabilité analytique, centres de coûts et de profit, coûts de revient, budget contre réalisé, prévisions, rentabilité par produit, client, agence ou projet, reporting mensuel | 25 Comptabilité, 29 Budgets, 37 Tableaux de bord |
| 127 | Financements | Emprunts, leasing, lignes de crédit, échéanciers, intérêts | 25 Comptabilité |

## 5. Ressources humaines (31–34, 78, 128, 129)

| # | Module | Fonctions essentielles | Requiert |
|---|--------|------------------------|----------|
| 31 | Dossiers RH | Employés, contrats, documents | — |
| 32 | Paie | Bulletins, cotisations et impôts selon le pack paie du pays (add-on obligatoire) ; comptabilisation et virements par add-ons | 31 Dossiers RH, 33 Présences, add-on pack paie du pays |
| 33 | Présences et congés | Pointage, horaires, demandes | 31 Dossiers RH |
| 34 | Recrutement | Offres, candidatures, entretiens | 31 Dossiers RH |
| 78 | Planning d'équipes | Quarts de travail, rotations, remplacements, heures supplémentaires | 31 Dossiers RH, 10 Calendrier |
| 128 | Santé et sécurité au travail | Incidents et accidents, équipements de protection, inspections, permis de travail | 12 Tâches, 31 Dossiers RH |
| 129 | Formation et compétences | Catalogue de formations internes, inscriptions, compétences, plans de développement | 31 Dossiers RH |

## 6. Opérations, gouvernance et support (35–38, 77, 117, 118, 125, 134)

| # | Module | Fonctions essentielles | Requiert |
|---|--------|------------------------|----------|
| 35 | Maintenance | Équipements, interventions préventives et correctives | 12 Tâches |
| 36 | Livraisons et flotte | Tournées, chauffeurs, véhicules, carburant | 17 Ventes |
| 37 | Tableaux de bord | Indicateurs, exports, rapports planifiés | — |
| 38 | Qualité | Non-conformités, actions correctives, audits | 12 Tâches, 14 Archivage (configuré) |
| 77 | Interventions terrain | Ordres de mission, techniciens, itinéraires, rapport et signature client sur écran | 9 Contacts, 10 Calendrier, 12 Tâches |
| 117 | Affaires juridiques | Dossiers de contentieux (parties, juridiction, avocats, audiences, enjeux financiers), base de jurisprudence de l'entreprise, avis et consultations juridiques, veille juridique, registre des litiges | 9 Contacts, 10 Calendrier, 12 Tâches, 14 Archivage (configuré) |
| 118 | Audit interne | Plan d'audit fondé sur les risques, missions, papiers de travail, constats et recommandations, plans d'action et suivi, matrice des risques et des contrôles, rapports au comité d'audit | 6 Audit, 12 Tâches, 14 Archivage (configuré) |
| 125 | Protection des données personnelles | Registre des traitements, demandes d'accès et de suppression, durées de conservation, gestion des violations | 9 Contacts, 14 Archivage (configuré) |
| 134 | Helpdesk interne et parc informatique | Tickets des employés, inventaire des postes et équipements, licences logicielles | 12 Tâches |

## 7. Verticaux (39–72, 82–115)

### Santé

| # | Module | Fonctions essentielles | Requiert |
|---|--------|------------------------|----------|
| 39 | Hôpital / clinique | Dossier patient, consultations, hospitalisation, facturation des actes | 9 Contacts, 11 Rendez-vous, 17 Ventes, 14 Archivage (configuré), pack conformité santé |
| 40 | Laboratoire | Demandes d'analyses, résultats, imagerie | 9 Contacts, 17 Ventes |
| 41 | Pharmacie | Ordonnances, lots, péremption, assurances | 19 Stock, 20 Point de vente, 26 Moteur fiscal |
| 51 | Cabinet dentaire | Schéma dentaire, soins, devis, rappels de contrôle | 9 Contacts, 11 Rendez-vous, 17 Ventes |
| 52 | Clinique vétérinaire | Fiches animaux, vaccins, consultations, rappels | 9 Contacts, 11 Rendez-vous, 17 Ventes, 19 Stock |
| 107 | Maison de retraite | Résidents, plans de soins, médicaments, facturation des familles | 9 Contacts, 17 Ventes, 75 Abonnements, 78 Planning |
| 108 | Opticien | Ordonnances de vue, montures et verres, commandes au laboratoire | 9 Contacts, 17 Ventes, 19 Stock |
| 109 | Cabinet paramédical | Kinésithérapie, psychologie, nutrition : séances, dossiers, forfaits | 9 Contacts, 11 Rendez-vous, 17 Ventes |

### Éducation

| # | Module | Fonctions essentielles | Requiert |
|---|--------|------------------------|----------|
| 42 | École | Inscriptions, classes, notes, bulletins, frais de scolarité | 9 Contacts, 10 Calendrier, 17 Ventes |
| 43 | E-learning | Cours, devoirs, quiz, suivi des élèves | 9 Contacts |
| 53 | Centre de formation | Sessions, inscriptions, attestations, formateurs | 9 Contacts, 10 Calendrier, 17 Ventes |
| 106 | Université | Programmes, crédits (LMD), inscriptions pédagogiques, examens, diplômes | 42 École |

### Commerce et restauration

| # | Module | Fonctions essentielles | Requiert |
|---|--------|------------------------|----------|
| 44 | Boutique | Catalogue, variantes, caisse, fournisseurs | 17 Ventes, 19 Stock, 20 Point de vente |
| 45 | Restaurant | Tables, écran cuisine, menus, coût matière | 19 Stock, 20 Point de vente |
| 54 | Boulangerie / production alimentaire | Recettes, production du jour, lots, pertes | 19 Stock, 20 Point de vente |
| 55 | Station-service | Pompes, cuves, relevés d'index, équipes | 19 Stock, 20 Point de vente |
| 56 | Quincaillerie / matériaux | Articles au détail et en gros, unités multiples, crédit client | 17 Ventes, 19 Stock, 20 Point de vente |
| 90 | Grossiste / distribution | Tarifs par client, vente en tournée, commerciaux terrain, retours | 17 Ventes, 18 Achats, 19 Stock |
| 91 | Concessionnaire auto | Véhicules neufs et d'occasion, essais, reprises, financement | 9 Contacts, 17 Ventes, 19 Stock |
| 94 | Traiteur | Devis d'événement, menus, production, livraison et matériel | 10 Calendrier, 17 Ventes, 19 Stock |

### Hébergement, loisirs et services

| # | Module | Fonctions essentielles | Requiert |
|---|--------|------------------------|----------|
| 46 | Hôtel | Chambres, réservations, check-in/out, ménage | 9 Contacts, 17 Ventes |
| 57 | Salon de beauté / spa | Rendez-vous, prestations, forfaits, commissions | 11 Rendez-vous, 17 Ventes, 20 Point de vente |
| 58 | Salle de sport | Abonnements, contrôle d'accès, cours, coachs | 75 Abonnements, 79 Adhésions |
| 59 | Événementiel | Événements, billetterie, prestataires, location de matériel | 9 Contacts, 10 Calendrier, 17 Ventes |
| 60 | Agence de voyage | Dossiers clients, billets, forfaits, fournisseurs | 9 Contacts, 17 Ventes, 18 Achats |
| 110 | Club sportif / fédération | Licenciés, équipes, compétitions, calendrier des matchs | 10 Calendrier, 79 Adhésions |
| 111 | Cinéma / salle de spectacle | Programmation, plans de salle, billetterie, concessions | 17 Ventes, 20 Point de vente |
| 112 | Parc de loisirs | Billets, attractions, files d'attente, abonnements annuels | 17 Ventes, 20 Point de vente, 75 Abonnements |
| 113 | Pressing / blanchisserie | Dépôts, étiquetage, suivi des articles, retrait | 9 Contacts, 17 Ventes, 20 Point de vente |
| 114 | Pompes funèbres | Dossiers de défunts, prestations, cérémonies, contrats prévoyance | 9 Contacts, 17 Ventes, 76 Contrats |
| 115 | Atelier de réparation | Téléphones, électronique, électroménager : réception, diagnostic, garantie | 9 Contacts, 17 Ventes, 19 Stock |

### Immobilier et construction

| # | Module | Fonctions essentielles | Requiert |
|---|--------|------------------------|----------|
| 48 | Gestion locative | Biens, baux, loyers, quittances | 9 Contacts, 17 Ventes, 76 Contrats |
| 61 | Agence immobilière | Mandats, visites, ventes, commissions | 9 Contacts, 76 Contrats |
| 62 | BTP / construction | Chantiers, devis métrés, situations de travaux, sous-traitants | 13 Projets, 17 Ventes, 18 Achats, 19 Stock |
| 100 | Syndic de copropriété | Copropriétaires, charges, assemblées générales, travaux | 9 Contacts, 17 Ventes, 25 Comptabilité |

### Transport et logistique

| # | Module | Fonctions essentielles | Requiert |
|---|--------|------------------------|----------|
| 49 | Garage | Ordres de réparation, pièces, véhicules clients | 9 Contacts, 17 Ventes, 19 Stock |
| 63 | Location de véhicules | Flotte, réservations, contrats, états des lieux | 9 Contacts, 17 Ventes, 76 Contrats |
| 64 | Transport de voyageurs | Lignes, billetterie, bus, envoi de colis | 17 Ventes, 20 Point de vente, 36 Livraisons |
| 65 | Transit / logistique | Dédouanement, conteneurs, suivi des envois, frais | 9 Contacts, 17 Ventes |
| 92 | Entrepôt pour tiers (WMS) | Emplacements, réception, préparation, expédition, facturation au stockage | 17 Ventes, 19 Stock |
| 93 | Coursier / livraison à la demande | Commandes, attribution des livreurs, suivi en direct, paiement à la livraison | 28 Paiements, 36 Livraisons |

### Finance et services professionnels

| # | Module | Fonctions essentielles | Requiert |
|---|--------|------------------------|----------|
| 66 | Microfinance | Épargne, crédits, échéanciers, garanties | 9 Contacts, 25 Comptabilité, 27 Trésorerie, 14 Archivage (configuré), pack conformité financière |
| 67 | Courtage en assurance | Polices, primes, sinistres, commissions | 9 Contacts, 17 Ventes, 76 Contrats |
| 68 | Cabinet juridique / comptable | Dossiers, temps facturable, honoraires, échéances | 9 Contacts, 13 Projets, 17 Ventes |
| 98 | Transfert d'argent / bureau de change | Envois, retraits, taux, plafonds, contrôles anti-blanchiment | 9 Contacts, 27 Trésorerie, 28 Paiements, pack conformité anti-blanchiment |
| 99 | Tontines | Membres, tours de cotisation, bénéficiaires, pénalités | 27 Trésorerie, 79 Adhésions |

### Culture et patrimoine

| # | Module | Fonctions essentielles | Requiert |
|---|--------|------------------------|----------|
| 71 | Bibliothèque | Catalogue (MARC 21/UNIMARC), prêts et retours, adhérents, OPAC, import Koha/PMB | 9 Contacts, 79 Adhésions |
| 72 | Musée | Inventaire des collections, fiches d'œuvres, expositions, billetterie, prêts entre institutions | 17 Ventes |
| 136 | Archives historiques | Archives définitives papier et numériques : description ISAD(G), producteurs ISAAR(CPF), entrées et bordereaux de versement, magasins et contenants, supports de tout type (papier, microfilm, CD, DVD, bandes, disquettes, fichiers) avec extraction et intégrité, conservation, salle de lecture, prêts, EAD/EAC/Dublin Core | 9 Contacts ; add-on Versement : 14 Archivage (configuré) |

### Agriculture et ressources naturelles

| # | Module | Fonctions essentielles | Requiert |
|---|--------|------------------------|----------|
| 82 | Exploitation agricole | Parcelles, cultures, intrants, récoltes, rendement par hectare | 17 Ventes, 19 Stock |
| 83 | Élevage | Cheptel, alimentation, soins vétérinaires, reproduction, ventes | 17 Ventes, 19 Stock |
| 84 | Pêche / aquaculture | Bateaux, campagnes, captures, bassins, chaîne du froid | 17 Ventes, 19 Stock |
| 85 | Mines et carrières | Sites, extraction, tonnages, équipements lourds, sécurité | 19 Stock, 35 Maintenance, 38 Qualité |

### Énergie et environnement

| # | Module | Fonctions essentielles | Requiert |
|---|--------|------------------------|----------|
| 88 | Distribution d'eau / électricité | Abonnés, compteurs, relevés, facturation à la consommation, prépaiement, coupures | 9 Contacts, 75 Abonnements, 77 Interventions, pack conformité énergie |
| 89 | Gestion des déchets | Collecte, tournées, bacs, tri, facturation des clients | 9 Contacts, 36 Livraisons, 75 Abonnements |

### Industrie spécialisée

| # | Module | Fonctions essentielles | Requiert |
|---|--------|------------------------|----------|
| 86 | Textile / confection | Modèles, tailles et coloris, mesures client, ateliers | 69 Industrie |
| 87 | Imprimerie | Devis selon format et papier, bons à tirer, production | 17 Ventes, 69 Industrie |

### Numérique et médias

| # | Module | Fonctions essentielles | Requiert |
|---|--------|------------------------|----------|
| 95 | Agence web / services IT | Clients, projets, maintenance, hébergements, renouvellement des domaines | 9 Contacts, 13 Projets, 75 Abonnements |
| 96 | Presse / édition / média | Rédaction, publication, abonnés, régie publicitaire | 73 Communication, 75 Abonnements |
| 97 | Fournisseur d'accès Internet | Abonnés, forfaits, équipements, interventions, facturation | 9 Contacts, 75 Abonnements, 77 Interventions |

### Services aux entreprises

| # | Module | Fonctions essentielles | Requiert |
|---|--------|------------------------|----------|
| 101 | Sécurité / gardiennage | Agents, sites, rondes, main courante, incidents | 31 Dossiers RH, 78 Planning |
| 102 | Nettoyage | Sites clients, plannings, contrôles qualité, consommables | 17 Ventes, 31 Dossiers RH, 78 Planning |
| 103 | Intérim | Intérimaires, missions, relevés d'heures, facturation client | 17 Ventes, 31 Dossiers RH, 33 Présences |
| 104 | Centre d'appels | Campagnes, scripts, appels entrants et sortants, performances | 9 Contacts, 74 Service client |

### Production et secteur public

| # | Module | Fonctions essentielles | Requiert |
|---|--------|------------------------|----------|
| 50 | Coopérative agricole | Membres, collecte, paiement des producteurs | 19 Stock, 27 Trésorerie, 79 Adhésions |
| 69 | Industrie / fabrication | Nomenclatures, gammes, ordres de fabrication, planification de production (MRP) | 18 Achats, 19 Stock |
| 47 | Église | Membres, offrandes, groupes, événements (ChurchWave) | 10 Calendrier, 79 Adhésions |
| 70 | ONG / mairie | Membres ou citoyens, projets, bailleurs, demandes, courriers | 9 Contacts, 13 Projets |
| 105 | Administration publique | Courrier officiel, marchés publics, budget public, guichet citoyen | 16 Workflows, 29 Budgets, 116 Correspondances |

## 8. Compatibilité mondiale

### Principe : noyau universel + packs pays

Le noyau ne contient aucune règle propre à un pays. Tout ce qui varie d'un pays à l'autre est isolé dans un **pack pays** installable, versionné et mis à jour indépendamment.

| Élément | Contenu d'un pack pays |
|---------|------------------------|
| Comptabilité | Plan comptable, états financiers légaux, règles de clôture |
| Fiscalité | Taux et règles de taxes, retenues, formulaires de déclaration |
| Facturation électronique | Format et transmission imposés par l'administration fiscale (ex. CFDI au Mexique, NF-e au Brésil, SDI en Italie, ZATCA en Arabie saoudite, Peppol en Europe) |
| Paie | Cotisations sociales, barèmes d'impôt, bulletins légaux |
| Données personnelles | Règles de consentement et de conservation (RGPD, Loi 25, LPRPDE, LGPD, POPIA, etc.) |
| Mentions légales | Numéros d'entreprise, mentions obligatoires sur factures et reçus |
| Jours fériés et calendrier | Jours chômés, semaine de travail, calendriers locaux |

### Exigences techniques

- **Langues** : traduction de toute l'interface par fichiers (gettext / i18next), dont les langues à écriture de droite à gauche (arabe, hébreu, persan, ourdou).
- **Devises** : toutes les devises ISO 4217, taux de change automatiques, montants stockés en devise d'origine et en devise de référence.
- **Calendriers** : grégorien par défaut, et aussi hégirien, persan, éthiopien, bouddhiste thaï, etc.
- **Formats** : dates, nombres, adresses et téléphones selon la locale (CLDR, libphonenumber).
- **Hébergement des données** : choix de la région d'hébergement pour les pays qui imposent que les données restent sur leur territoire.
- **Mode hors-ligne** : caisse et saisie qui fonctionnent sans connexion, puis se synchronisent (indispensable là où le réseau est instable).
- **Moyens de paiement** : interface unique de passerelles, avec un connecteur par fournisseur régional.

### Limites à connaître

- **Rendre Omni compatible avec tous les pays, oui. Le rendre conforme partout dès le départ, non.** Chaque pack pays demande d'être validé par un comptable ou un juriste local, puis maintenu à chaque changement de loi. Il faut lancer les packs au rythme des clients.
- **Sanctions internationales** : ta société étant canadienne, certains pays ou personnes visés par des sanctions (canadiennes, onusiennes, américaines via les fournisseurs de paiement) ne peuvent pas être servis. Fais vérifier la liste par un juriste avant d'ouvrir un pays.
- **Verticaux réglementés** : santé (39–41, 51, 107–109), microfinance (66), assurance (67), transfert d'argent (98), énergie et eau (88) sont soumis à des agréments ou à des normes propres à chaque pays (ex. HIPAA aux États-Unis). Ils exigent un pack de conformité sectoriel en plus du pack pays.

## 9. Add-ons

### Principe

Trois niveaux s'emboîtent :

```
Noyau Omni
 └─ Module          (ex. 14 Archivage / GED)
     └─ Add-on      (ex. Signature électronique)
```

Un **add-on** ajoute une fonction à un ou plusieurs modules sans les modifier. Il est développé dans son propre dépôt, publié comme un paquet séparé, et installé ou retiré par client.

### Règles techniques

- **Manifeste** : chaque add-on déclare son nom, sa version, le ou les modules requis et les versions compatibles (ex. `requires: archivage >=2.0`).
- **Points d'extension** : le module expose des hooks (signaux Django, événements, emplacements d'interface, actions d'API). L'add-on s'y branche et ne modifie jamais le code du module.
- **Données séparées** : tables et migrations propres à l'add-on, préfixées par son nom. Les désinstaller ne casse pas le module.
- **Multi-modules** : un même add-on peut servir plusieurs modules s'ils exposent le même point d'extension (ex. la signature électronique pour Archivage, Ventes et RH).
- **Activation par client** : un add-on s'active pour un tenant, avec sa propre tarification dans le registre (module 3).
- **Place de marché** : à terme, des développeurs tiers peuvent publier leurs add-ons, avec revue de sécurité avant publication.

### Add-ons obligatoires, facultatifs et conditionnels

Chaque add-on a un **statut** par rapport à son module, déclaré dans le manifeste :

| Statut | Signification | Exemple |
|--------|---------------|---------|
| **Obligatoire** | Installé avec le module, impossible à retirer tant que le module est actif | Paie → pack paie du pays |
| **Facultatif** | Installé au choix du client | Stock → lecteur RFID |
| **Conditionnel** | Facultatif au départ, **devient obligatoire** quand une condition est remplie | Ventes → facturation électronique, quand le pays l'impose |
| **Recommandé** | Suggéré par le registre selon l'usage, jamais imposé | Correspondances → classement IA quand le volume de courrier augmente |

**Conditions qui rendent un add-on obligatoire :**
- **Pays** : le pack pays de l'entité l'exige (facturation électronique, caisse certifiée, déclarations en ligne).
- **Date d'entrée en vigueur** : une loi qui s'applique à partir d'une date donnée.
- **Vertical** : un module réglementé est activé (ex. Hôpital rend le journal inaltérable obligatoire).
- **Autre module** : l'installation d'un module crée le besoin (ex. Pharmacie rend « lots et péremption » obligatoire dans Stock).
- **Seuil d'usage** : nombre d'entités, d'unités ou d'utilisateurs (ex. Consolidation dès 2 entités).
- **Politique interne** : l'administrateur d'une organisation peut rendre obligatoire un add-on pour toutes ses entités (ex. signature électronique pour tous les contrats).

**Ce qui se passe quand un add-on devient obligatoire :**
1. Les administrateurs sont prévenus, avec la raison et la date limite.
2. Une **période de grâce** s'ouvre (date légale ou délai fixé par l'add-on).
3. L'installation est proposée en un clic, avec ses propres dépendances.
4. Passé le délai, seules les fonctions concernées sont bloquées (ex. émettre une facture), **jamais l'accès aux données**.
5. Rien n'est installé sans la confirmation d'un administrateur.

Si la condition disparaît (ex. l'entité quitte le pays), l'add-on redevient facultatif mais n'est pas désinstallé automatiquement.

**Évolution du produit :** un add-on facultatif devenu indispensable pour presque tous les clients peut être intégré au module lors d'une version majeure, annoncée à l'avance.

**Règle open source :** un add-on obligatoire, ou rendu obligatoire par une loi, doit toujours exister en version Community gratuite. On ne peut jamais rendre obligatoire un add-on payant.

**Exemple de manifeste :**

```yaml
addon: facturation_electronique_mx
module: ventes
version: 1.2.0
status: conditional
becomes_mandatory_when:
  country_pack: MX
  effective_date: "<date légale>"
grace_period_days: 30
requires:
  modules: [ventes, moteur_fiscal]
  configured: [pack_pays_mx]
edition: community
```

### Types de contraintes

Chaque module et chaque add-on déclare ses contraintes dans son manifeste. Le registre (module 3) les vérifie avant toute installation.

| Contrainte | Signification | Exemple |
|------------|---------------|---------|
| Module requis | Le module doit être installé | Point de vente requiert 19 Stock |
| Module requis **configuré** | Le module doit être installé **et** paramétré | Signature électronique requiert 14 Archivage avec plan de classement et durées de conservation définis |
| Add-on requis | Un autre add-on doit être actif | Signature des factures requiert l'add-on Signature électronique |
| Pack requis | Un pack pays ou un pack de conformité doit être actif | Paie requiert le pack pays |
| Incompatibilité | Deux éléments ne peuvent pas coexister | Deux packs paie pour le même pays |

**Règle des dépendances légères :**
- Un module ne requiert que ce sans quoi il **ne peut pas fonctionner**. Tout le reste passe par des add-ons (ex. Adhésions ne requiert que Contacts ; la facturation des cotisations est un add-on qui requiert Ventes).
- Profondeur visée : 3 niveaux de dépendances au maximum, noyau non compris.
- L'intégration continue calcule automatiquement la chaîne complète de chaque module et refuse une contribution qui l'alourdit sans justification.

**Comportement du registre :**
- **Installation** : si une contrainte manque, l'installation est bloquée et le registre affiche la liste de ce qui manque, avec un assistant qui propose d'installer et de configurer les dépendances dans le bon ordre.
- **Configuration** : un module « requis configuré » expose une liste de contrôle (ex. Archivage : plan de classement, règles de conservation, espace de stockage). Tant qu'elle n'est pas complète, les add-ons qui en dépendent restent inactifs.
- **Désinstallation** : impossible tant qu'un module ou un add-on actif en dépend.
- **Noyau** : les modules 1 à 7 sont toujours présents et ne sont pas répétés dans la colonne « Requiert ».

### Add-ons du module Correspondances (116)

| Add-on | Fonction | Requiert |
|--------|----------|----------|
| Workflow d'imputation | Circuit d'attribution du courrier aux services, validations, visas | 16 Workflows (configuré : circuits définis) |
| Documents numériques | Numérisation du courrier, pièces jointes, classement dans les archives | 14 Archivage (configuré) |
| Tâches de traitement | Une tâche créée automatiquement pour chaque courrier à traiter | 12 Tâches |
| Délais et relances | Échéances de réponse, alertes de retard, relances automatiques | 12 Tâches, 10 Calendrier, add-on Tâches de traitement |
| Parapheur électronique | Signature des réponses par le responsable avant envoi | 14 Archivage (configuré), add-on Signature électronique, add-on Workflow d'imputation |
| Courriel entrant | Les courriels reçus sur une adresse dédiée deviennent des courriers enregistrés | Boîte courriel configurée, add-on Documents numériques |
| Classement IA | Lecture du courrier, résumé, proposition de service et de classement | 8 Assistant IA, add-on Documents numériques |
| Accusé de réception | Envoi automatique d'un accusé avec le numéro d'enregistrement | 5 Notifications |
| Modèles de réponse | Lettres types avec champs dynamiques | — |
| Envoi recommandé électronique | Envoi avec preuve de dépôt et de réception | add-on Signature électronique |
| Suivi par l'expéditeur | L'expéditeur suit l'état de son courrier en ligne | 22 Portail client |
| Registre légal | Registre chronologique inaltérable du courrier | 6 Audit, 14 Archivage (configuré) |

### Add-ons du groupe Ressources humaines (31–34, 78, 128, 129)

Détail et statuts : `docs/groupe-5-rh.md` § 4.

| Module | Add-on | Statut | Requiert |
|--------|--------|--------|----------|
| 31 Dossiers RH | Libre-service employé (`hr_portal`), Pièces dans l'archivage (`hr_documents`), Disciplinaire (`hr_disciplinary`), Organigramme (`hr_org_chart`) | Facultatifs | 31 ; `hr_documents` : 14 Archivage (configuré) |
| 33 Présences | Badgeuses (`attendance_devices`), Pointage géolocalisé (`attendance_geofence`) | Facultatifs | 33 |
| 33 Présences | Circuits multi-niveaux (`attendance_workflow`) | Conditionnel (≥ 3 niveaux d'approbation) | 33, 16 Workflows (configuré) |
| 78 Planning | Génération automatique (`shifts_auto`), Bourse aux quarts (`shifts_marketplace`) | Facultatifs | 78 |
| 32 Paie | Pack paie du pays (`payroll_cm`…) | **Obligatoire** selon le pays de l'entité | 32, pack pays |
| 32 Paie | Liaison comptable (`payroll_accounting_link`) | Facultatif | 32, 25 Comptabilité (configuré) |
| 32 Paie | Virements (`payroll_bank_transfer`), Prêts et avances (`payroll_loans`), Bulletins en ligne (`payroll_portal`) | Facultatifs | 32 ; Mobile Money : 28 Paiements ; portail : `hr_portal` |
| 34 Recrutement | Page carrière (`recruitment_careers`), Analyse IA des CV (`recruitment_cv_parsing`), Tests (`recruitment_tests`) | Facultatifs | 34 ; IA : 8 Assistant IA |
| 128 SST | Suivi médical (`ohs_medical`), Consignation LOTO (`ohs_lockout`), Produits dangereux (`ohs_chemicals`) | Facultatifs | 128 |
| 129 Formation | E-learning (`training_elearning`), Entretiens annuels (`training_reviews`), Fonds de formation (`training_fund`) | Facultatifs | 129 ; fonds : pack pays |

### Exemples d'add-ons

| Module parent | Add-on | Fonction | Requiert |
|---------------|--------|----------|----------|
| 14 Archivage / GED | Signature électronique | Signer et faire signer des documents, horodatage, preuve d'intégrité | 14 Archivage (configuré : plan de classement, durées de conservation) |
| 14 Archivage / GED | OCR avancé IA | Extraction des données de factures, contrats, pièces d'identité | 14 Archivage, 8 Assistant IA |
| 14 Archivage / GED | Numérisation en masse | Scan par lots, séparation automatique des documents | 14 Archivage (configuré) |
| 14 Archivage / GED | Archivage légal à valeur probante | Coffre-fort numérique, empreintes, journal inaltérable | 14 Archivage (configuré), 6 Audit |
| 9 Contacts / CRM | Enrichissement de fiches | Complétion automatique des informations d'entreprise | 9 Contacts |
| 10 Calendrier | Visioconférence | Lien Zoom, Meet ou Jitsi généré pour chaque rendez-vous | 10 Calendrier |
| 11 Rendez-vous | Paiement à la réservation | Acompte en ligne pour confirmer un créneau | 11 Rendez-vous, 28 Paiements (passerelle configurée) |
| 13 Projets | Feuilles de temps terrain | Saisie du temps et géolocalisation sur le terrain | 13 Projets |
| 17 Ventes | Numérisation des factures | Scan ou import des factures papier, rattachement à la pièce comptable | 14 Archivage (configuré) |
| 17 Ventes | Signature des factures | Factures signées électroniquement et archivées automatiquement | 14 Archivage (configuré), add-on Signature électronique |
| 18 Achats | Numérisation des factures fournisseurs | Scan, OCR et rapprochement avec le bon de commande | 14 Archivage (configuré), add-on OCR avancé IA |
| 17 Ventes | Facturation électronique pays | Connecteur vers l'administration fiscale d'un pays | 17 Ventes, 26 Moteur fiscal, pack pays (configuré) |
| 19 Stock | Lecteur RFID | Inventaire par puces RFID | 19 Stock |
| 20 Point de vente | Balance connectée | Pesée et prix au poids à la caisse | 20 Point de vente |
| 20 Point de vente | Terminal de paiement | Lecteur de carte et paiement sans contact | 20 Point de vente, 28 Paiements |
| 24 Marketing | Chatbot WhatsApp | Réponses automatiques et prise de commande | 24 Marketing, 5 Notifications (WhatsApp configuré) |
| 28 Paiements | Connecteur par passerelle | Un add-on par fournisseur (MTN, Orange, M-Pesa, Stripe…) | 28 Paiements |
| 32 Paie | Pack paie d'un pays | Règles de cotisation et bulletins légaux d'un pays | 32 Paie |
| 33 Présences | Pointage biométrique | Empreinte ou reconnaissance faciale | 33 Présences |
| 36 Livraisons | Suivi GPS en direct | Position des chauffeurs et preuve de livraison avec photo | 36 Livraisons |
| 117 Affaires juridiques | Recherche IA dans la jurisprudence | Recherche en langage naturel, résumé des décisions, rapprochement avec les dossiers en cours | 117 Affaires juridiques, 8 Assistant IA |
| 117 Affaires juridiques | Provisions pour litiges | Estimation du risque et passage automatique des provisions en comptabilité | 117 Affaires juridiques, 25 Comptabilité |
| 117 Affaires juridiques | Avocats et honoraires externes | Mandats, suivi des honoraires, factures des cabinets | 117 Affaires juridiques, 18 Achats |
| 117 Affaires juridiques | Secrétariat juridique | Assemblées générales, procès-verbaux, registres légaux, délégations de pouvoir | 117 Affaires juridiques, add-on Signature électronique |
| 118 Audit interne | Analyse de données | Détection d'anomalies sur les données de tous les modules : doublons de paiement, fournisseurs fictifs, écarts de stock | 118 Audit interne, 8 Assistant IA |
| 118 Audit interne | Signalement des lanceurs d'alerte | Canal de signalement anonyme, suivi confidentiel des dossiers | 118 Audit interne |
| 118 Audit interne | Échantillonnage statistique | Tirage et justification des échantillons de test | 118 Audit interne |
| 119 Contrôle de gestion | Coût de revient industriel | Coûts matière, main-d'œuvre et frais de fabrication par produit | 119 Contrôle de gestion, 69 Industrie |
| 119 Contrôle de gestion | Prévisions et scénarios | Prévisions révisées, simulations « et si », prévisions par IA | 119 Contrôle de gestion, 8 Assistant IA |
| 79 Adhésions | Facturation des cotisations | Factures et reçus de cotisation, relances | 79 Adhésions, 17 Ventes |
| 27 Trésorerie | Liaison comptable | Passage automatique des mouvements de caisse et de banque en comptabilité | 27 Trésorerie, 25 Comptabilité |
| 19 Stock | Emballages consignés | Bouteilles de gaz, casiers, palettes : consignes, retours, soldes par client | 19 Stock, 17 Ventes |
| 17 Ventes | Commissions des commerciaux | Barèmes, calcul par vente ou encaissement, versement par la paie | 17 Ventes, 32 Paie |
| 126 Recouvrement | Contentieux de recouvrement | Passage d'une créance impayée en dossier contentieux | 126 Recouvrement, 117 Affaires juridiques |
| Plusieurs (79, 99, 66, 50, 88) | Accès USSD et SMS | Consulter son solde, cotiser, payer ou déclarer depuis un téléphone simple, sans Internet | 5 Notifications, passerelle USSD d'un opérateur (configurée) |
| 39 Hôpital | Télémédecine | Consultation vidéo et ordonnance à distance | 39 Hôpital, 10 Calendrier |
| 42 École | Portail parents | Notes, absences et paiement des frais en ligne | 42 École, 28 Paiements |
| 45 Restaurant | Commande par QR code | Le client commande depuis sa table | 45 Restaurant, 28 Paiements |
| 71 Bibliothèque | Prêt en libre-service RFID | Automates de prêt et de retour | 71 Bibliothèque |
| 72 Musée | Audioguide | Parcours audio multilingue sur le téléphone du visiteur, via QR code et navigateur | 72 Musée |
| 73 Communication | Studio de visuels IA | Création d'affiches et de publications à partir de la charte | 73 Communication, 8 Assistant IA |

Les packs pays (section 8) suivent la même mécanique : ce sont des add-ons attachés au noyau et aux modules Comptabilité, Taxes et Paie.

## 10. Omni Studio

Constructeur no-code qui couvre les métiers absents du catalogue. Le client configure lui-même son activité, sans développement.

| Fonction | Ce que le client peut faire |
|----------|-----------------------------|
| Objets sur mesure | Créer ses propres entités (ex. « Défunt », « Parcelle », « Licencié ») |
| Champs personnalisés | Ajouter des champs à n'importe quel module existant |
| Écrans | Composer des formulaires, listes, Kanban, calendriers et cartes par glisser-déposer |
| Règles et automatisations | « Quand… alors… » : calculs, validations, notifications, création d'enregistrements |
| Rapports | Tableaux et graphiques sur ses propres objets |
| Modèles de documents | Factures, attestations, contrats personnalisés avec champs dynamiques |
| Portails | Exposer certains objets à ses clients ou membres |
| Export en add-on | Empaqueter une configuration pour la réinstaller chez d'autres clients ou la publier sur la place de marché |

Ce dernier point est le plus important : chaque configuration réussie dans Studio peut devenir un nouveau vertical sans écrire de code.

**Règle technique** : les objets de Studio passent par le même moteur de permissions, d'audit, d'API et de MCP que les modules natifs.

## 11. Add-ons MCP (agents IA)

### Principe

Chaque module a son **add-on MCP** : un serveur Model Context Protocol qui permet à un agent IA (Claude, ChatGPT, l'assistant Omni, etc.) de lire et d'agir dans ce module. Il s'installe et s'active comme n'importe quel add-on.

```
Module 19 Stock
 ├─ Add-on Lecteur RFID
 └─ Add-on MCP Stock   → outils : consulter_stock, créer_mouvement, alertes_rupture…
```

### Règles

- **Un MCP par module** (`omni-mcp-stock`, `omni-mcp-ventes`…), activable séparément par client. Contraintes : le module parent installé et 7 API.
- **Passerelle MCP unique** : une seule adresse par client qui regroupe les outils de tous les MCP activés.
- **Permissions héritées** : l'agent agit avec les droits de l'utilisateur qui l'a connecté, jamais plus. Connexion par OAuth, jetons révocables.
- **Trois niveaux d'accès** : lecture seule, écriture, actions sensibles. Les actions sensibles (paiement, suppression, envoi en masse, paie) demandent une confirmation humaine.
- **Journal d'audit** : chaque appel d'outil est tracé (module 6), avec l'agent, l'utilisateur et les données touchées.
- **Studio inclus** : les objets créés dans Studio génèrent automatiquement leurs outils MCP (lister, lire, créer, modifier).
- **Add-ons inclus** : un add-on peut ajouter ses propres outils au MCP de son module parent.
- **Limites d'usage** : quotas d'appels par client, pour la sécurité et la facturation.

### Exemples d'outils

| MCP | Outils exposés |
|-----|----------------|
| Contacts / CRM | rechercher_contact, créer_opportunité, historique_client |
| Calendrier | créneaux_libres, créer_événement, déplacer_rendez-vous |
| Tâches / Projets | créer_tâche, assigner, avancement_projet |
| Archivage / GED | rechercher_document, classer, résumer_dossier |
| Ventes | créer_devis, convertir_en_facture, factures_impayées |
| Stock | niveau_stock, créer_mouvement, produits_en_rupture |
| Comptabilité | balance, grand_livre, écritures_à_valider |
| Paie | simuler_bulletin (lecture), lancer_paie (confirmation requise) |
| Affaires juridiques | dossiers_en_cours, prochaines_audiences, rechercher_jurisprudence (droits juridiques requis) |
| Audit interne | missions_en_cours, recommandations_en_retard, détecter_anomalies (lecture seule) |
| Contrôle de gestion | budget_contre_réalisé, rentabilité_par_agence, coût_de_revient |
| Service client | tickets_ouverts, répondre_ticket, escalader |
| Communication | planifier_publication, statistiques_audience |
| Hôpital | dossier_patient (droits médicaux requis), agenda_consultations |
| École | notes_élève, absences, frais_impayés |
| Pharmacie | médicaments_périmés_bientôt, vérifier_ordonnance |

### Tarification possible

Offrir le MCP en lecture seule dans tous les forfaits, et facturer l'écriture et les automatisations par agent comme add-on payant.

## 12. Add-on Agents IA à IA (A2A)

### Principe

Le MCP (section 11) relie un agent IA aux **outils** d'un module. L'add-on A2A relie un agent IA à **d'autres agents IA** : ceux des autres modules d'Omni, ceux d'autres clients d'Omni, ou ceux de systèmes externes. Il s'appuie sur le protocole ouvert **A2A (Agent2Agent)**, complémentaire du MCP.

```
Agent Stock (client A) ──A2A──▶ Agent Ventes (fournisseur B)
        │                               │
     MCP Stock                       MCP Ventes
```

Exemple : le stock d'une pharmacie passe sous le seuil, son agent demande un devis à l'agent du grossiste, compare deux offres, prépare la commande, puis la soumet au pharmacien pour validation.

### Trois portées

| Portée | Description | Exemple |
|--------|-------------|---------|
| Interne | Agents de modules différents chez un même client | L'agent RH demande à l'agent Planning de remplacer un employé absent |
| Inter-Omni | Agents de deux clients d'Omni | Achat automatique entre une boutique et son fournisseur |
| Externe | Agents de systèmes tiers compatibles A2A | Réservation chez une compagnie de transport, réponse à un agent d'administration fiscale |

### Règles

- **Contraintes** : 8 Assistant IA, et l'add-on MCP de chaque module que l'agent doit utiliser.
- **Carte d'agent** : chaque agent publie son identité, son organisation, ses compétences et ses conditions d'accès. C'est ce qui permet aux autres agents de le découvrir.
- **Mandat** : le client définit ce que son agent a le droit de faire : actions permises, montant maximal par opération, budget mensuel, partenaires autorisés, durée de validité.
- **Validation humaine** : au-delà du mandat, l'agent prépare et un humain approuve (commande, paiement, signature, engagement contractuel).
- **Authentification** : échanges chiffrés, identités vérifiées, messages signés. Un agent inconnu n'a accès à rien.
- **Données minimales** : un agent ne partage que les données nécessaires à l'échange ; les données personnelles et médicales ne sortent jamais sans base légale.
- **Traçabilité** : chaque conversation entre agents est enregistrée (qui, quoi, quel mandat, quelle décision) et rattachée aux pièces créées.
- **Arrêt d'urgence** : le client peut suspendre un agent ou couper tous les échanges A2A en un clic.

### Exemples par module

| Module | Ce que l'agent négocie ou échange |
|--------|-----------------------------------|
| 116 Correspondances | Échange de courriers officiels avec l'agent d'une autre organisation, avec accusé de réception |
| 18 Achats | Demandes de devis, comparaison, commandes auprès des agents fournisseurs |
| 17 Ventes | Réponse automatique aux demandes de devis reçues |
| 11 Rendez-vous | Trouver un créneau commun avec l'agent d'un client ou d'un partenaire |
| 27 Trésorerie | Rapprochement des paiements avec les agents bancaires ou de paiement |
| 26 Moteur fiscal | Transmission des déclarations à un agent d'administration fiscale compatible |
| 36 Livraisons | Réserver un transporteur et suivre l'envoi |
| 74 Service client | Transmettre un ticket à l'agent du fabricant (garantie, SAV) |
| 39 Hôpital | Demande d'analyses à l'agent d'un laboratoire externe (droits médicaux requis) |
| 41 Pharmacie | Vérification de couverture auprès de l'agent d'un assureur |
| 103 Intérim | Recevoir des besoins de personnel et proposer des profils |

### Tarification possible

Facturer l'add-on A2A par agent actif ou par volume d'échanges. Les échanges internes peuvent être inclus, les échanges inter-Omni et externes payants.

## 13. Organisation, postes et droits d'accès

### Principe

Les droits ne sont pas attachés à la personne mais au **poste** qu'elle occupe, complétés par des **affectations** ponctuelles. Quand quelqu'un change de poste, ses droits changent avec lui, sans reconfiguration.

### Structure

```
Organisation (groupe, holding, association…)
 └─ Entité          (filiale, agence, établissement, pays)
     └─ Unité       (direction, service, bureau)
         └─ Poste   (Directeur, DRH, Comptable, Caissier…)
             └─ Personne, par une affectation datée
Groupes transverses (Bureau du courrier, Comité d'achat…) : traversent les unités
```

### Ce qu'est un droit

Un droit répond à cinq questions :

| Question | Valeurs possibles |
|----------|-------------------|
| **Qui** | Un poste, un groupe ou une personne |
| **Quoi** | Un module, un objet (ex. facture), un champ (ex. salaire) |
| **Quelle action** | Aucune, lecture, création, modification, validation, suppression, export, administration du module |
| **Où** (périmètre) | Toute l'organisation, une entité, une unité, ses propres enregistrements, une liste précise |
| **Quand et à quelles conditions** | Date de début et de fin ; conditions (ex. valider jusqu'à 500 000 FCFA, seulement les courriers sortants) |

### Règles

- **Cumul** : une personne peut occuper plusieurs postes et recevoir plusieurs affectations ; ses droits s'additionnent.
- **Interdiction explicite** : un « ne peut pas » l'emporte toujours sur un « peut ». C'est ce qui permet de dire qu'un Directeur voit tout, mais ne peut pas modifier la paie.
- **Séparation des tâches** : certaines combinaisons sont bloquées (ex. la même personne ne peut pas créer un paiement et le valider).
- **Affectations datées** : une mission ou un intérim a une date de fin ; les droits disparaissent automatiquement à cette date. L'historique reste conservé.
- **Délégation** : un responsable absent délègue tout ou partie de ses droits pour une période ; chaque action faite par délégation est marquée comme telle.
- **Champs sensibles** : salaires, dossiers médicaux, données personnelles peuvent être masqués même pour qui voit le reste de l'enregistrement.
- **Héritage vers les agents IA** : les MCP et agents A2A n'ont jamais plus de droits que la personne qui les a connectés.

### Plusieurs entités ou agences

- **Modules par entité** : l'agence de Douala peut avoir Boutique et Stock, celle d'Ottawa seulement Ventes et Comptabilité.
- **Cloisonnement par défaut** : chaque entité ne voit que ses données. Le partage se décide explicitement (ex. catalogue de produits ou contacts communs).
- **Pack pays par entité** : une agence au Cameroun (SYSCOHADA, FCFA) et une au Canada (TPS/TVQ, CAD) dans la même organisation.
- **Consolidation** : la direction générale peut voir les chiffres de toutes les entités, si son poste le permet.
- **Transferts** : stock, personnel ou dossiers peuvent passer d'une entité à l'autre, avec trace.

### Tes exemples, traduits en configuration

| Situation | Configuration |
|-----------|---------------|
| Le Directeur peut beaucoup, mais pas tout | Poste « Directeur » : lecture sur tous les modules de l'entité, validation des achats ; **interdiction** de modifier la paie et de supprimer des écritures comptables |
| Le DRH gère le personnel et, en plus, le stock | Poste « DRH » : modules RH (31–34, 78). **Affectation** supplémentaire : rôle « Gestionnaire de stock » sur 19 Stock, périmètre agence de Yaoundé |
| Le Responsable administratif gère l'école et les finances, puis est réaffecté | Deux affectations datées : 42 École et 25–29 Finances, du 1er janvier au 30 juin. Au 1er juillet, nouvelle affectation ailleurs ; les anciens droits tombent, l'historique reste |
| Un groupe gère le courrier sortant | Groupe « Bureau du courrier » : 116 Correspondances, création et envoi, **condition** : courriers sortants uniquement |
| Deux agences avec des services séparés | Deux entités, chacune avec ses unités, ses modules activés et ses postes ; données cloisonnées, consolidation au siège |

### Outils d'administration

- **Modèles de postes** fournis par vertical (école, hôpital, boutique…), à adapter.
- **Matrice des droits** : vue en tableau postes × modules × actions.
- **Simulateur** : « Que peut faire Marie ? » ou « Qui peut valider ce paiement ? ».
- **Revue des accès** : rappel périodique pour confirmer ou retirer les droits.
- **Journal** : toute modification de droits est tracée (module 6).

### Notes techniques

- Moteur de permissions propre (Django), avec vérification à chaque requête d'API, pas seulement dans l'interface.
- Cloisonnement des entités renforcé au niveau base de données (Row-Level Security de PostgreSQL).
- Chaque module déclare dans son manifeste ses objets, actions et champs sensibles ; Studio fait de même pour les objets sur mesure.
- Droits mis en cache et recalculés à chaque changement d'affectation.

## 14. Open source et offre en ligne

### Deux éditions, un seul code

| | Omni Community | Omni Cloud |
|---|----------------|------------|
| Prix | Gratuit | Abonnement mensuel ou annuel |
| Hébergement | Par le client (son serveur) | Par toi, multi-tenant |
| Modules | Tous les modules open source | Les mêmes |
| Mises à jour | Manuelles | Automatiques |
| Sauvegardes, sécurité, supervision | À la charge du client | Incluses |
| Support | Communauté (forum, GitHub) | Support avec délais garantis |
| Packs pays | Communautaires | Maintenus et vérifiés |
| Passerelle MCP / réseau A2A | À héberger soi-même | Hébergés et prêts à l'emploi |

### Choix de la licence

C'est la décision la plus structurante. Deux options sérieuses :

- **AGPL-3.0** : quiconque propose Omni modifié en ligne doit publier ses modifications. Ça protège ton offre Cloud contre un concurrent qui reprendrait le code sans contribuer. En contrepartie, les add-ons tiers devront en pratique être eux aussi open source.
- **LGPL-3.0** (modèle d'  Community) : plus permissive. Elle permet à des intégrateurs de vendre des add-ons propriétaires sur ta place de marché, mais protège moins ton offre Cloud.

Si la place de marché d'add-ons payants est au cœur du modèle, la LGPL est plus adaptée ; si la priorité est de protéger le Cloud, l'AGPL.

**Recommandation par défaut : LGPL-3.0.** La stratégie (section 17) repose sur des partenaires intégrateurs et une place de marché, comme  . L'offre Cloud se protège par la marque, la qualité du service et les packs pays maintenus. À faire valider par un juriste spécialisé en logiciel libre avant la première publication du code.

### Conséquences techniques

- **Même code** pour les deux éditions ; le multi-tenant est une option de configuration, le mode mono-organisation est le défaut en auto-hébergement.
- **Installation en une commande** (Docker Compose), avec une documentation publique.
- **Aucune fonction de sécurité réservée au payant** (2FA, chiffrement, audit restent gratuits).
- **API et points d'extension versionnés** (SemVer) et documentés, pour que les add-ons tiers ne cassent pas à chaque mise à jour.
- **Contributions** : guide du contributeur, DCO ou accord de contribution, revue de code, tests automatiques obligatoires.
- **Sécurité** : politique de signalement des vulnérabilités et correctifs publiés rapidement.
- **Traductions** communautaires (ex. Weblate), indispensables pour la compatibilité mondiale.
- **Télémétrie** désactivée par défaut dans Community.
- **Marque** : le code est libre, mais le nom et le logo restent protégés. Vérifie la disponibilité de « Omni » comme marque : le nom est déjà très utilisé dans le logiciel.

## 15. Add-ons obligatoires, facultatifs et conditionnels par module

Rappel : **obligatoire** = installé avec le module ; **facultatif** = au choix ; **devient obligatoire si** = conditionnel (voir les règles en section 9). Les add-ons MCP (section 11) et A2A (section 12) sont facultatifs pour tous les modules.

### Noyau

| Module | Obligatoires | Facultatifs | Devient obligatoire si |
|--------|--------------|-------------|------------------------|
| 1 Organisations | — | Multi-entités, organigramme graphique | Multi-entités : dès la création d'une 2e entité |
| 2 Utilisateurs et accès | 2FA | SSO (SAML/OIDC), annuaire LDAP/AD, connexion par code SMS | SSO : quand l'organisation impose son fournisseur d'identité |
| 3 Registre de modules | Vérification des dépendances | Place de marché, mises à jour automatiques | — |
| 4 Localisation | Pack langue de l'entité | Langues supplémentaires, calendriers locaux | Calendrier local : quand le pack pays l'impose |
| 5 Notifications | Email | SMS, WhatsApp, notifications du navigateur | SMS : quand un module installé l'exige (ex. rappels de rendez-vous) |
| 6 Audit et sécurité | Journal des actions | Journal inaltérable (chaîné), export vers un SIEM | Journal inaltérable : vertical réglementé (santé, finance) ou pack pays |
| 7 API et intégrations | Clés API | Webhooks, connecteurs n8n/Zapier | — |
| 8 Assistant IA | — | Connecteur fournisseur LLM, modèle local, saisie vocale | Modèle local : quand la politique de données interdit l'envoi à un tiers |
| 81 Omni Studio | — | Export en add-on, portails | — |
| 120 Produits et services | Unités de mesure | Variantes, listes de prix, catalogue multilingue, codes-barres | Variantes : 44 Boutique, 86 Textile |
| 121 Moteur de documents | Numérotation légale | Modèles par entité, signature visuelle, envoi automatique | Mentions légales : pack pays |
| 122 Recherche globale | — | Recherche sémantique par IA | — |
| 123 Import et migration | Import Excel/CSV | Connecteurs Sage, QuickBooks,  , ERP-Ultima | — |
| 124 Facturation Omni Cloud | Gestion des forfaits | Essais, coupons, quotas MCP et A2A | — |

### Collaboration et communication

| Module | Obligatoires | Facultatifs | Devient obligatoire si |
|--------|--------------|-------------|------------------------|
| 9 Contacts / CRM | Dédoublonnage | Enrichissement, scan de cartes de visite, gestion des consentements | Consentements : pack pays avec loi sur les données personnelles |
| 10 Calendrier | — | Synchro Google/Outlook, visioconférence, réservation de salles | — |
| 11 Rendez-vous | Rappels | Paiement à la réservation, liste d'attente | Paiement à la réservation : quand l'entité facture les absences |
| 12 Tâches | — | Récurrence, suivi du temps, Kanban avancé | — |
| 13 Projets | — | Gantt, feuilles de temps terrain, portail client | Feuilles de temps : quand le projet est facturé au temps passé |
| 14 Archivage / GED | Plan de classement, règles de conservation | Signature électronique, OCR IA, numérisation en masse, archivage probant | Archivage probant : vertical réglementé ou pack pays exigeant la valeur probante |
| 15 Messagerie interne | — | Appels audio/vidéo, bots | — |
| 16 Workflows | Moteur de circuits | Éditeur visuel, signature dans le circuit | — |
| 73 Communication | — | Studio de visuels IA, veille médias | — |
| 116 Correspondances | Registre chronologique | Les 12 add-ons de la section 9 | Workflow d'imputation : dès 2 unités destinataires ; registre légal : 105 Administration publique |
| 130 Site web / CMS | — | Blog, multilingue, référencement | — |
| 131 Base de connaissances | — | Recherche par IA, procédures validées par workflow | — |
| 132 Enquêtes et sondages | — | Enquêtes anonymes, vote électronique | — |
| 135 Accueil des visiteurs | Registre des visiteurs | Badges, pré-enregistrement | Registre : sites sécurisés (101) |

### Commercial et relation client

| Module | Obligatoires | Facultatifs | Devient obligatoire si |
|--------|--------------|-------------|------------------------|
| 17 Ventes | Numérotation légale des factures | Signature et numérisation des factures, relances, multi-devises | Facturation électronique pays : quand le pack pays de l'entité l'impose |
| 18 Achats | — | Numérisation des factures fournisseurs, appels d'offres, rapprochement commande-réception-facture | Appels d'offres : 105 Administration publique |
| 19 Stock | — | Lots et péremption, codes-barres, RFID, multi-entrepôts | Lots et péremption : 41 Pharmacie, 54 Boulangerie, 69 Industrie alimentaire |
| 20 Point de vente | Mode hors-ligne | Balance, terminal de paiement, tiroir-caisse, écran client | Caisse certifiée : pays qui l'exigent (ex. MEV au Québec pour la restauration) |
| 21 E-commerce | — | Places de marché, avis clients, référencement | — |
| 22 Portail client | — | Paiement en ligne, signature | — |
| 23 Fidélité | — | Cartes cadeaux, parrainage | — |
| 24 Marketing | Désinscription | Chatbot WhatsApp, emailing, tests A/B | Consentement anti-pourriel : pack pays (ex. LCAP au Canada) |
| 74 Service client | — | Base de connaissances, chat en direct, enquêtes de satisfaction | Suivi des délais (SLA) : dès qu'un contrat (76) engage un délai |
| 75 Abonnements | Relances | Prélèvement automatique, prépaiement | — |
| 76 Contrats | Alertes d'échéance | Signature électronique, modèles | — |
| 79 Adhésions | — | Cartes membres QR, vote en assemblée générale | Vote en AG : quand les statuts l'exigent |
| 126 Recouvrement | Relances | Échéanciers, notation des clients, contentieux de recouvrement | — |
| 133 Portail fournisseurs | — | Dépôt de factures, appels d'offres en ligne | — |
| 79 Adhésions (complément) | — | Facturation des cotisations, accès USSD et SMS | Facturation des cotisations : quand l'entité doit émettre des reçus |

### Finance

| Module | Obligatoires | Facultatifs | Devient obligatoire si |
|--------|--------------|-------------|------------------------|
| 25 Comptabilité | Pack plan comptable du pays | Consolidation, analytique, rapprochement bancaire automatique | Consolidation : dès 2 entités à consolider |
| 26 Moteur fiscal | Pack taxes du pays | Facturation électronique, retenues à la source | Facturation électronique : pays où elle est obligatoire |
| 27 Trésorerie | — | Flux bancaires automatiques, prévisions IA | — |
| 28 Paiements | Au moins un connecteur de passerelle | Connecteurs supplémentaires, liens de paiement | — |
| 29 Budgets | — | Scénarios multiples | Budget public : 105 Administration publique |
| 30 Immobilisations | Méthode d'amortissement du pays | Étiquettes QR, inventaire par scan QR | — |
| 80 Notes de frais | — | OCR des reçus, cartes de paiement | — |
| 119 Contrôle de gestion | Axes analytiques (centres de coûts et de profit) | Coût de revient industriel, prévisions et scénarios, export vers Excel ou un outil BI | Consolidation de gestion : dès 2 entités |
| 127 Financements | Échéanciers | Leasing, suivi des engagements bancaires | — |

### Ressources humaines

| Module | Obligatoires | Facultatifs | Devient obligatoire si |
|--------|--------------|-------------|------------------------|
| 31 Dossiers RH | Masquage des champs sensibles | Portail employé, organigramme, évaluations | — |
| 32 Paie | Pack paie du pays | Virements groupés, déclarations sociales en ligne | Déclarations en ligne : pays où le dépôt électronique est imposé |
| 33 Présences et congés | — | Pointage géolocalisé depuis le téléphone, pointage biométrique | Pointage géolocalisé : quand des équipes travaillent hors site (77, 101) |
| 34 Recrutement | — | Page carrières, tri des CV par IA | — |
| 78 Planning d'équipes | — | Échange de quarts entre employés | Règles de temps de travail : pack pays |
| 128 Santé et sécurité au travail | Registre des incidents | Équipements de protection, inspections, permis de travail | Module entier obligatoire avec 85 Mines, 62 BTP, 69 Industrie |
| 129 Formation et compétences | — | Plans de développement, évaluations à froid | Suivi des formations obligatoires : métiers réglementés |

### Opérations, juridique et audit

| Module | Obligatoires | Facultatifs | Devient obligatoire si |
|--------|--------------|-------------|------------------------|
| 35 Maintenance | — | Capteurs IoT, espace technicien en ligne | — |
| 36 Livraisons et flotte | — | Suivi GPS, preuve de livraison photo | Preuve de livraison : 93 Coursier |
| 37 Tableaux de bord | — | Rapports planifiés, connecteur BI | — |
| 38 Qualité | — | Audits sur le terrain, indicateurs ISO | Maîtrise documentaire : quand une certification ISO est visée |
| 77 Interventions terrain | Rapport d'intervention | Signature client sur écran, mode hors-ligne, GPS | Mode hors-ligne : interventions en zone à faible réseau |
| 117 Affaires juridiques | Confidentialité renforcée (accès restreint aux dossiers, masquage) | Recherche IA dans la jurisprudence, connexion aux bases de jurisprudence publiques, avocats et honoraires externes, secrétariat juridique, veille réglementaire | Provisions pour litiges : quand 25 Comptabilité est actif (les normes comptables imposent de provisionner les risques) |
| 118 Audit interne | Accès d'audit en lecture seule (tous modules audités, sans droit de modification) | Analyse de données, échantillonnage statistique, cartographie des risques, audit sur le terrain, portail du comité d'audit | Signalement des lanceurs d'alerte : pays qui imposent un dispositif de signalement |
| 125 Protection des données personnelles | Registre des traitements | Demandes d'accès en ligne, analyse d'impact, gestion des violations | Responsable désigné et déclarations : pays qui l'imposent (ex. Loi 25 au Québec, RGPD) |
| 134 Helpdesk interne | Tickets internes | Inventaire du parc, licences logicielles | — |

### Santé

| Module | Obligatoires | Facultatifs | Devient obligatoire si |
|--------|--------------|-------------|------------------------|
| 39 Hôpital / clinique | Pack conformité santé, journal inaltérable, masquage des champs | Télémédecine, imagerie (PACS), assurance maladie | Interopérabilité HL7/FHIR : quand le pays l'impose |
| 40 Laboratoire | Traçabilité des échantillons | Connexion aux automates, portail des résultats | — |
| 41 Pharmacie | Lots et péremption | Tiers payant, vérification d'ordonnance par IA | Traçabilité des médicaments : pays qui l'imposent |
| 51 Cabinet dentaire | — | Imagerie, rappels de contrôle | — |
| 52 Clinique vétérinaire | — | Carnet de vaccination en ligne | — |
| 107 Maison de retraite | Plan de soins | Portail familles | — |
| 108 Opticien | — | Connexion aux laboratoires de verres | — |
| 109 Cabinet paramédical | — | Téléconsultation | — |

### Éducation

| Module | Obligatoires | Facultatifs | Devient obligatoire si |
|--------|--------------|-------------|------------------------|
| 42 École | — | Portail parents, emplois du temps, cantine, transport scolaire | Bulletins au format officiel : pack pays |
| 43 E-learning | — | Classes virtuelles, certificats | — |
| 53 Centre de formation | — | Attestations signées | Attestations conformes : formation certifiante |
| 106 Université | — | Plateforme LMS, bibliothèque | Système LMD : universités des pays concernés |

### Commerce et restauration

| Module | Obligatoires | Facultatifs | Devient obligatoire si |
|--------|--------------|-------------|------------------------|
| 44 Boutique | — | Fidélité, e-commerce | — |
| 45 Restaurant | Écran cuisine ou impression des bons | Commande par QR code, livraison | Caisse certifiée : pays qui l'exigent (ex. MEV au Québec) |
| 54 Boulangerie | Lots | Production planifiée | — |
| 55 Station-service | Relevés d'index | Cartes carburant pour flottes | — |
| 56 Quincaillerie | Unités multiples | Crédit client | — |
| 90 Grossiste | Tarifs par client | Vente en tournée hors-ligne | — |
| 91 Concessionnaire auto | — | Financement, atelier | — |
| 94 Traiteur | — | Location de matériel | — |

### Hébergement, loisirs et services

| Module | Obligatoires | Facultatifs | Devient obligatoire si |
|--------|--------------|-------------|------------------------|
| 46 Hôtel | — | Channel manager (Booking, Airbnb), serrures connectées | Registre des voyageurs : pays qui l'imposent |
| 57 Salon de beauté | — | Réservation en ligne, commissions | — |
| 58 Salle de sport | Contrôle d'accès | Badge QR, espace membre en ligne | — |
| 59 Événementiel | — | Billetterie QR, plan de salle | — |
| 60 Agence de voyage | — | Connexion aux systèmes de réservation (GDS) | — |
| 110 Club sportif | — | Licences fédérales en ligne | — |
| 111 Cinéma / spectacle | Plan de salle | Billetterie en ligne | — |
| 112 Parc de loisirs | Billetterie | Bracelets sans espèces | — |
| 113 Pressing | Étiquetage | SMS de retrait | — |
| 114 Pompes funèbres | — | Avis de décès en ligne | — |
| 115 Atelier de réparation | Suivi des garanties | SMS d'avancement | — |

### Immobilier et construction

| Module | Obligatoires | Facultatifs | Devient obligatoire si |
|--------|--------------|-------------|------------------------|
| 48 Gestion locative | Quittances | Prélèvement des loyers, portail locataire | — |
| 61 Agence immobilière | — | Diffusion sur les portails immobiliers | — |
| 62 BTP | Situations de travaux | Métrés, suivi de chantier en ligne, retenues de garantie | — |
| 100 Syndic | — | Vote en AG, portail copropriétaire | — |

### Transport et logistique

| Module | Obligatoires | Facultatifs | Devient obligatoire si |
|--------|--------------|-------------|------------------------|
| 49 Garage | — | Lecture de plaques, portail client | — |
| 63 Location de véhicules | État des lieux | Photos d'état des lieux, télématique | — |
| 64 Transport de voyageurs | Billetterie | Réservation en ligne, suivi GPS | Liste des passagers : réglementation du pays |
| 65 Transit | — | Connexion au guichet unique des douanes | Connexion douane : pays à déclaration électronique obligatoire |
| 92 Entrepôt (WMS) | Emplacements | Scanners portables, RFID | — |
| 93 Coursier | Suivi GPS, preuve de livraison | Espace livreur en ligne | — |

### Finance et services professionnels

| Module | Obligatoires | Facultatifs | Devient obligatoire si |
|--------|--------------|-------------|------------------------|
| 66 Microfinance | Pack conformité financière, KYC, journal inaltérable | Services par téléphone (USSD/SMS), scoring IA | Déclarations à l'autorité de supervision : pays concernés (ex. COBAC) |
| 67 Courtage en assurance | — | Connexion aux assureurs | — |
| 68 Cabinet juridique / comptable | Feuilles de temps | Portail client, signature | — |
| 98 Transfert d'argent | KYC, contrôle anti-blanchiment, journal inaltérable | Connexion aux opérateurs | — |
| 99 Tontines | — | Application membres, Mobile Money | — |

### Agriculture et ressources naturelles

| Module | Obligatoires | Facultatifs | Devient obligatoire si |
|--------|--------------|-------------|------------------------|
| 82 Exploitation agricole | — | Cartographie des parcelles, météo | Traçabilité export : filières qui l'exigent (ex. cacao et café vers l'Europe) |
| 83 Élevage | Identification des animaux | Suivi sanitaire | Traçabilité sanitaire : pays qui l'imposent |
| 84 Pêche / aquaculture | — | Chaîne du froid connectée | Déclaration des captures : réglementation des pêches |
| 85 Mines et carrières | Registre de sécurité | Capteurs | Déclarations de production : code minier du pays |
| 50 Coopérative agricole | — | Paiement des producteurs par Mobile Money, traçabilité | Traçabilité export : comme 82 |

### Énergie, environnement et industrie

| Module | Obligatoires | Facultatifs | Devient obligatoire si |
|--------|--------------|-------------|------------------------|
| 88 Eau / électricité | Relevés | Compteurs prépayés, relève sur le terrain, compteurs intelligents | Tarifs réglementés : autorité de régulation |
| 89 Déchets | — | Suivi GPS des camions | Bordereaux de déchets dangereux : quand l'entité en collecte |
| 69 Industrie | Nomenclatures | Planification (MRP), terminaux d'atelier, machines connectées | Traçabilité des lots : agroalimentaire, pharmaceutique |
| 86 Textile | — | Prise de mesures sur tablette ou téléphone | — |
| 87 Imprimerie | — | Calculateur de devis en ligne | — |

### Numérique et médias

| Module | Obligatoires | Facultatifs | Devient obligatoire si |
|--------|--------------|-------------|------------------------|
| 95 Agence web / IT | — | Supervision des sites | — |
| 96 Presse / média | — | Accès payant aux articles, régie publicitaire | — |
| 97 Fournisseur d'accès Internet | — | Intégration RADIUS | Conservation des données de connexion : loi du pays |

### Services aux entreprises

| Module | Obligatoires | Facultatifs | Devient obligatoire si |
|--------|--------------|-------------|------------------------|
| 101 Sécurité / gardiennage | Main courante | Rondes par QR/NFC, bouton d'alerte | — |
| 102 Nettoyage | — | Contrôle qualité sur le terrain | — |
| 103 Intérim | Relevés d'heures | Portail intérimaire | Contrats de mission conformes : pack pays |
| 104 Centre d'appels | — | Téléphonie VoIP, enregistrement des appels | Consentement à l'enregistrement : pack pays |

### Culture, culte et secteur public

| Module | Obligatoires | Facultatifs | Devient obligatoire si |
|--------|--------------|-------------|------------------------|
| 71 Bibliothèque | — | RFID, import Koha/PMB, Z39.50, OPAC adapté aux téléphones | — |
| 72 Musée | — | Audioguide, billetterie en ligne | Inventaire réglementaire : musées publics |
| 47 Église | — | Dons en ligne, espace fidèles en ligne, diffusion en direct | Reçus fiscaux pour dons : pays où ils ouvrent droit à déduction (ex. Canada) |
| 70 ONG / mairie | — | Rapports aux bailleurs, portail citoyen | Rapports au format du bailleur : quand le financement l'exige |
| 105 Administration publique | Registre légal du courrier (via 116) | Marchés publics, guichet citoyen | Comptabilité publique : pack pays |

---

## 16. Architecture technique

### Modèle de données commun

Les objets partagés vivent dans le noyau. Les modules les **étendent**, ils ne les recréent jamais.

| Objet commun | Défini dans | Étendu par (exemples) |
|--------------|-------------|------------------------|
| Personne / organisation (tiers) | 9 Contacts | Patient (39), élève (42), membre (79), fournisseur (18), défunt (114) |
| Produit / service | 120 Produits et services | Médicament (41), plat (45), chambre (46), pièce détachée (49) |
| Employé | 31 Dossiers RH | Agent de sécurité (101), technicien (77), enseignant (42) |
| Document | 14 Archivage / GED | Courrier (116), dossier contentieux (117), contrat (76) |
| Adresse, lieu | Noyau | Site client, parcelle (82), chantier (62) |
| Entité, unité, poste | 1 Organisations | Tous les modules |

Une même personne peut ainsi être à la fois client, patient et membre, sans doublon.

### Bus d'événements

- Les modules communiquent par **événements métier** (`facture.validée`, `employé.affecté`, `stock.sous_seuil`), jamais en appelant directement le code d'un autre module.
- Les add-ons, les workflows (16), les MCP et les agents A2A s'abonnent à ces événements.
- Catalogue d'événements versionné et documenté, comme l'API.
- Réalisation proposée : signaux Django pour l'interne, file de messages (Redis ou RabbitMQ, avec Celery) pour les traitements longs et les webhooks.

### Interface web unique (pas d'application mobile)

- Omni n'a **pas d'application mobile native**. Une seule interface web, **responsive**, s'adapte aux ordinateurs, tablettes et téléphones.
- Les écrans s'affichent selon les modules activés et les droits de l'utilisateur.
- **Hors-ligne dans le navigateur** pour les usages qui l'exigent (caisse, interventions terrain, saisie sur site) : stockage local, file d'opérations en attente, synchronisation au retour du réseau.
- **Conflits** : règles déclarées par objet (le dernier gagne, fusion champ par champ, ou validation humaine). Les opérations sensibles (paiement, stock) sont rejouées côté serveur avec contrôle.
- Les téléphones simples, sans navigateur, passent par l'add-on **USSD et SMS**.

### Omni Box (relais matériel)

Petit service installé sur place (mini-PC ou Raspberry Pi) qui relie Omni au matériel local : imprimantes de tickets, balances, tiroirs-caisses, lecteurs de codes-barres et RFID, terminaux de paiement, pointeuses. Il fonctionne aussi quand Internet est coupé.

### Mises à jour et versions

- **Versions LTS** maintenues longtemps (correctifs de sécurité) et versions courantes plus fréquentes.
- Chaque module et add-on livre ses **scripts de migration de données** ; une mise à jour sans script est refusée par l'intégration continue.
- Mise à jour testée d'abord sur une **copie** de la base du client, puis appliquée.
- Montée de version possible module par module.

### Sauvegarde et reprise

| Élément | Exigence Cloud |
|---------|----------------|
| Sauvegarde | Automatique, chiffrée, copie hors du serveur principal |
| Perte de données maximale (RPO) | 1 heure (proposition à valider) |
| Durée maximale de reprise (RTO) | 4 heures (proposition à valider) |
| Test de restauration | Régulier et documenté |
| Export complet | Le client peut récupérer toutes ses données à tout moment (réversibilité) |

### Observabilité

Journaux centralisés, métriques (temps de réponse, erreurs, files d'attente), alertes, page d'état publique pour Omni Cloud.

### Sécurité

- Chiffrement en transit et au repos, **clés par client** pour les données sensibles.
- Isolation des entités et des clients par Row-Level Security (PostgreSQL).
- Gestion des secrets hors du code, rotation des clés.
- Tests d'intrusion réguliers et politique de signalement des vulnérabilités.
- Objectif à terme pour le Cloud : ISO 27001 ou SOC 2.

### Interface et accessibilité

- **Design system Omni** unique (composants web partagés) : les 135 modules ont la même apparence et les mêmes gestes.
- Conformité **WCAG 2.1 AA** : contrastes, clavier, lecteurs d'écran.
- Pages types imposées (liste, fiche, formulaire, tableau de bord) pour tous les modules et pour Studio.

### Données multilingues

L'interface **et** les contenus sont traduisibles : noms de produits, catégories, modèles de documents, pages du site, base de connaissances.

### Environnements et qualité

- **Bac à sable** par client (copie de test) et **données de démonstration** par vertical.
- Intégration continue : tests automatiques, couverture minimale exigée pour chaque module et add-on, analyse de sécurité du code, vérification des dépendances (section 9).
- Documentation utilisateur et développeur publique, aide contextuelle dans chaque écran.

## 17. Stratégie produit

### Cible de lancement

- **Marché** : Afrique francophone, en commençant par le Cameroun, puis les pays de la zone OHADA. Le Canada francophone en second temps.
- **Clients visés** : administrations, mairies, ONG, associations et PME de 10 à 200 personnes.
- **Problème principal résolu** : courrier, archives, circuits de validation et comptabilité SYSCOHADA encore gérés sur papier ou dans Excel.

**Personas :**

| Persona | Besoin principal |
|---------|------------------|
| Secrétaire général / chef du courrier | Enregistrer, imputer et suivre le courrier sans perte |
| Directeur administratif et financier | Comptabilité SYSCOHADA, trésorerie, validations |
| Directeur / maire / coordonnateur | Voir l'état des dossiers et valider rapidement, y compris depuis le navigateur de son téléphone |
| Archiviste / documentaliste | Classer, conserver et retrouver les documents |
| Gérant de PME | Facturer, encaisser par Mobile Money, suivre les impayés |

### MVP (version 1)

| Bloc | Modules et add-ons |
|------|--------------------|
| Noyau | 1–7, 120 Produits et services, 121 Moteur de documents, 123 Import et migration |
| Administration | 9 Contacts, 12 Tâches, 14 Archivage, 16 Workflows, 116 Correspondances avec les add-ons Workflow d'imputation, Documents numériques, Tâches de traitement, Accusé de réception |
| Finance | 17 Ventes, 25 Comptabilité (pack SYSCOHADA Cameroun), 26 Moteur fiscal (pack Cameroun), 27 Trésorerie, 28 Paiements (MTN et Orange Money), 126 Recouvrement |
| Pilotage | 37 Tableaux de bord |
| Accès sur téléphone | Interface web responsive : courrier, validations, tâches, encaissements depuis le navigateur |

**Critère de réussite** : 10 organisations payantes utilisant le MVP en production (objectif proposé).

### Feuille de route par phases

Chaque phase démarre quand la précédente a des clients payants. Les durées sont à estimer après l'inventaire d'ERP-Ultima.

| Phase | Contenu | Condition de passage |
|-------|---------|----------------------|
| 0 | Inventaire d'ERP-Ultima, modèle de données commun, design system, registre de modules | Noyau installable |
| 1 | MVP ci-dessus | Clients pilotes en production |
| 2 | RH et paie (pack Cameroun), achats, stock, point de vente, Studio | Premiers clients PME |
| 3 | Premier vertical complet (à choisir selon les demandes des clients de la phase 1) | Vertical vendu à plusieurs clients |
| 4 | MCP par module, puis A2A interne | Usage IA mesuré chez les clients |
| 5 | Autres pays OHADA, programme partenaires, place de marché | Premiers partenaires certifiés |
| 6 | Canada, autres verticaux, A2A entre organisations | — |

### Grille tarifaire Omni Cloud

Montants proposés pour le lancement au Cameroun, à confirmer par une étude de prix auprès des clients pilotes. Repère :   démarre à environ 25 $ US par utilisateur et par mois.

| Offre | Contenu | Prix |
|-------|---------|------|
| Community | Tout le logiciel, auto-hébergé | Gratuit |
| Cloud Essentiel | Noyau + modules transversaux, support standard | 5 000 FCFA par utilisateur / mois (proposition) |
| Cloud Métier | Essentiel + verticaux + packs pays maintenus | 10 000 FCFA par utilisateur / mois (proposition) |
| Cloud Institution | Métier + hébergement dédié, délais de support garantis, accompagnement | Sur devis |
| Options | Écriture MCP, agents A2A, stockage d'archives supplémentaire, SMS/USSD | À l'usage |

Prévoir un minimum mensuel par organisation, une remise sur l'abonnement annuel, des tarifs en dollars canadiens pour le Canada, et une tarification adaptée au pouvoir d'achat local (prix différents selon les pays) et le paiement par Mobile Money.

### Distribution et partenaires

- **Programme partenaires** : intégrateurs locaux formés et certifiés, qui installent, configurent et forment les clients. C'est le principal canal de vente d' .
- Niveaux de partenaires, formation en ligne, certification, commission sur les abonnements Cloud apportés.
- Partenaires prioritaires : cabinets comptables, sociétés de services informatiques, consultants en archivage.

### Gouvernance open source

- **Structure** : le code est publié par ta société ; une fondation pourra être envisagée si la communauté grandit.
- **Mainteneurs** : un mainteneur responsable par module, qui valide les contributions.
- **Contributions** : guide, DCO, revue de code, tests obligatoires.
- **Feuille de route publique** et vote de la communauté sur les priorités.

### Place de marché

- Add-ons gratuits et payants, publiés par toi et par des développeurs tiers.
- Revue de sécurité et de qualité avant publication.
- Partage des revenus : 70 % au développeur, 30 % à Omni (proposition).
- Les add-ons rendus obligatoires par une loi restent toujours gratuits (section 9).

### Continuité avec ERP-Ultima

1. Inventorier les 130+ tables d'ERP-Ultima.
2. Rattacher chaque table à un module Omni ou à un objet commun (section 16).
3. Identifier ce qui est réutilisable tel quel, à refondre ou à abandonner.
4. Écrire les scripts de migration (module 123) pour les éventuels utilisateurs existants.

Cette correspondance ne peut être faite qu'à partir du schéma de la base d'ERP-Ultima (liste des tables et de leurs champs). C'est la première tâche de la phase 0.
