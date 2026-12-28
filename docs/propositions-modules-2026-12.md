# Fonctionnalités et add-ons à ajouter, module par module (26/12/2026)

Analyse des 116 modules (`modules/*/omni_manifest.yaml`, modèles, événements émis) et des 98 add-ons déjà sur disque.
Pour chaque module : 2 ou 3 ajouts. **F** = fonctionnalité dans le module, **A** = add-on séparé.
★ = add-on déjà déclaré dans le manifeste du module mais pas encore écrit (priorité naturelle).

## Noyau et plateforme

| Module | Ajouts proposés |
|---|---|
| organizations (1) | **F** Organigramme historisé (voir l'organisation à une date passée) · **F** Délégations de signature par poste avec plafonds · **A** `org_import_chart` (import Excel / Visio d'un organigramme) |
| users (2) | **F** Revue périodique des accès (campagne « confirmer les droits de son équipe ») · **A** `users_sso` (SAML / OpenID Connect, Azure AD, Google) · **F** Comptes invités à durée limitée |
| registry (3) | **F** Graphe visuel des dépendances entre modules · **F** Simulation d'installation / désinstallation (ce qui sera ajouté, ce qui casse) |
| localization (4) | **F** Éditeur de traductions en ligne avec chaînes manquantes · (traduction des chaînes : par le socle IA, relecture humaine) |
| notifications (5) | ★ **A** `notifications_push` (Web Push / mobile) · **F** Résumé quotidien regroupé (digest) · **F** Heures calmes par utilisateur |
| audit (6) | **F** Détection d'anomalies de connexion (pays, heure, rafale d'échecs) · **A** `audit_siem_export` (Syslog / Elastic / Wazuh) · **F** Journal scellé (chaînage d'empreintes, preuve de non-altération) |
| api (7) | **F** Clés d'API par application avec portée et quota · **F** Portail développeur (doc OpenAPI interactive, bac à sable) · **A** `api_graphql` |
| backups (141) | **F** Test de restauration automatique planifié · **A** `backups_offsite` (copie chiffrée vers les espaces de stockage / NAS du cœur) · **F** Politique de rétention GFS (jour / semaine / mois) |
| data_import (123) | ★ **A** `import_sage` · ★ **A** `import_quickbooks` · **F** Modèles de correspondance de colonnes réutilisables |
| documents (121) | ★ **A** `documents_html_pdf` (rendu HTML → PDF fidèle) · **F** Champs de fusion conditionnels et tableaux répétés · **F** Versions de modèles avec date d'effet |
| search (122) | ★ **A** `search_fulltext` (contenu des pièces jointes, tous modules) · **F** Recherches enregistrées et alertes « nouveau résultat » · **F** Recherche sémantique (via la passerelle IA) |
| studio (81) | ★ **A** `studio_portal` (objets Studio exposés au portail client) · ★ **A** `studio_maps` (vue carte des objets géolocalisés) · **F** Formules calculées et champs dépendants |
| cloud_billing (124) | ★ **A** `billing_partners` (revendeurs, commissions) · ★ **A** `billing_einvoicing` · **F** Calcul de la facturation à l'usage avec paliers |

## Collaboration et documents

| Module | Ajouts proposés |
|---|---|
| ai_assistant (8) | ★ **A** `ai_rag` (réponses sourcées sur les documents de tous les modules) · ★ **A** `ai_voice` (dictée et réponse vocale) · ★ **A** `ai_a2a` (agents qui se délèguent des tâches) |
| ai_gateway (140) | ★ **A** `ai_ocr` (OCR des images et scans renvoyés par tous les modules) · **F** Budget et plafond de jetons par entité / module · **F** Mise en cache des réponses identiques · **F** Repli automatique vers un 2e fournisseur |
| ai_shell (139) | **F** Scripts enregistrés et rejouables · **F** Mode « simulation » (affiche ce que la commande changerait) |
| contacts (9) | ★ **A** `contacts_enrichment` (NIU, RCCM, site, réseaux) · ★ **A** `business_card_scan` · ★ **A** `contacts_consent` |
| calendar (10) | ★ **A** `calendar_rooms` (salles et matériel réservables) · ★ **A** `calendar_video` (lien Jitsi / Meet / Teams) · ★ **A** `calendar_recurrence` (règles RRULE complètes, exceptions) |
| appointments (11) | **F** Liste d'attente et rappel du suivant en cas d'annulation · **F** Acompte à la réservation (paiement mobile) · **F** Ressources partagées (cabine, fauteuil) |
| tasks (12) | ★ **A** `tasks_time_tracking` · ★ **A** `tasks_kanban_dnd` · **F** Dépendances entre tâches |
| projects (13) | ★ **A** `projects_client_portal` · **F** Gestion des ressources (charge / capacité par personne) · **F** Valeur acquise (EVM : CPI, SPI) |
| archives (14) | ★ **A** `bulk_scanning` (lots de numérisation, séparateurs à code-barres) · ★ **A** `evidential_archiving` (archivage probant NF Z42-013 / scellement) |
| chat (15) | **F** Fils de discussion et messages épinglés · **A** `chat_calls` (appels audio / vidéo WebRTC) · **F** Messages éphémères / programmés |
| workflows (16) | ★ **A** `workflows_visual_editor` · **F** Délais et escalade automatique par étape · **F** Simulation d'un circuit avant publication |
| correspondence (116) | **F** Accusé de réception automatique au correspondant · **F** Tableau de bord des délais de réponse par service · **A** `correspondence_ocr_intake` (lecture de l'expéditeur et de l'objet sur le scan) |
| communication (73) | ★ **A** `communication_webchat_widget` · ★ **A** `communication_whatsapp_cloud` · **F** Réponses types et macros |
| webmail (138) | **F** Règles de tri et réponses d'absence · **F** Envoi différé et rappel « pas de réponse » · **A** `webmail_pgp` (chiffrement S/MIME / PGP) |
| workplaces (137) | **F** Wiki par espace avec historique · **F** Sondages et votes · **A** `workplaces_guests` (invités externes à durée limitée) |
| visitors (135) | ★ **A** `visitors_badges` (badge imprimé avec QR) · ★ **A** `visitors_preregistration` · **F** Liste d'interdiction et contrôle à l'entrée |

## Commercial

| Module | Ajouts proposés |
|---|---|
| products (120) | ★ **A** `products_variants` · ★ **A** `products_images` · **F** Nomenclatures et kits |
| sales (17) | **F** Acomptes et factures d'avancement · **F** Commissions des commerciaux · **A** `sales_einvoice_cm` (facture normalisée DGI Cameroun) |
| purchases (18) | **F** Demandes d'achat internes avec circuit d'approbation · **F** Évaluation des fournisseurs (délai, qualité, prix) · **F** Rapprochement à 3 voies (commande / réception / facture) |
| stock (19) | **F** Lots et dates de péremption (FEFO) · **F** Inventaire tournant planifié · **F** Réapprovisionnement par prévision de consommation |
| pos (20) | **F** Fidélité (points, cartes cadeaux) · **F** Multi-caisses avec fonds de caisse et écarts · **A** `pos_kitchen_display` (écran cuisine, partagé avec restaurant) |
| crm (142) | ★ **A** `crm_enrichment` · ★ **A** `crm_calendar_sync` · (notation des pistes : par le socle IA) |
| marketing (24) | ★ **A** `marketing_social_publish` · ★ **A** `marketing_landing_pages` · **F** Tests A/B des campagnes |
| subscriptions (75) | **F** Montée / baisse de formule au prorata · **F** Indicateurs MRR, churn, LTV · **F** Période d'essai et conversion |
| contracts (76) | **F** Bibliothèque de clauses et assemblage de contrats · **F** Indexation automatique des prix (indice, date) · (revue des clauses à risque : compétence du socle IA) |
| memberships (79) | **F** Carte de membre numérique (QR) · **F** Cotisations au prorata et relances · **F** Annuaire des membres |

## Finance

| Module | Ajouts proposés |
|---|---|
| accounting (25) | ★ **A** `accounting_consolidation` · ★ **A** `accounting_ifrs_ledger` · ★ **A** `accounting_einvoice_archive` |
| tax_engine (26) | ★ **A** `tax_withholding` (retenues à la source : précompte, IRCM, TSR) · ★ **A** `tax_einvoicing` · **F** Simulation de taxes sur un panier |
| treasury (27) | ★ **A** `treasury_forecast` (prévision à 13 semaines) · **F** Gestion des placements et emprunts · **F** Positions multi-devises avec réévaluation |
| payments (28) | **F** Remboursements partiels et litiges · **F** Paiements fractionnés (plusieurs moyens) · **A** `payments_qr_merchant` (QR marchand interopérable GIMAC) |
| budgets (29) | ★ **A** `budgets_public_sector` (nomenclature budgétaire, LOLF / régime financier de l'État) · ★ **A** `budgets_projects` · **F** Révisions budgétaires versionnées |
| fixed_assets (30) | ★ **A** `fixed_assets_inventory_scan` (inventaire par code-barres / RFID) · **F** Composants (amortissement par composant) · **F** Crédit-bail |
| analytic (119) | ★ **A** `analytic_allocation_keys` · **F** Répartition en cascade (sections auxiliaires → principales) · **F** Budget analytique et écarts |
| collections (126) | ★ **A** `collections_legal` (injonction de payer, huissier) · **F** Notation du risque client · **F** Portail de paiement des impayés |
| microfinance (66) | **F** Tableau de bord des ratios COBAC (PAR30, solvabilité) · **F** Épargne bloquée et dépôts à terme · **A** `microfinance_credit_bureau` (centrale des risques) |
| insurance_brokerage (67) | **F** Comparateur de devis multi-assureurs · **F** Commissions et rétrocessions · **A** `insurance_portal` (espace assuré, sinistre en ligne) |
| professional_firm (68) | **F** Lettre de mission et honoraires au forfait / au temps · **F** Contrôle des conflits d'intérêts · **A** `professional_firm_client_portal` |
| money_transfer (98) | **F** Plafonds par client et par jour (KYC à paliers) · **F** Rapprochement avec les réseaux partenaires · **A** `money_transfer_api_partners` (Western Union, MoneyGram, Wari…) |
| tontines (99) | **F** Tirage au sort traçable de l'ordre des mains · **F** Pénalités de retard automatiques · **A** `tontines_mobile_money` (cotisation par mobile money) |

## Ressources humaines

| Module | Ajouts proposés |
|---|---|
| hr (31) | ★ **A** `hr_disciplinary` · ★ **A** `hr_documents` (génération d'attestations, certificats) · **F** Entretiens annuels et objectifs |
| payroll (32) | ★ **A** `payroll_loans` (prêts et avances sur salaire) · ★ **A** `payroll_portal` · **F** Simulation de salaire (brut ↔ net) |
| attendance (33) | ★ **A** `attendance_geofence` (pointage mobile géolocalisé) · ★ **A** `attendance_workflow` · **F** Heures supplémentaires avec majorations |
| recruitment (34) | (tri des CV : fait par le socle IA, compétence `tri-candidatures`, sans code dans le module) · **F** Vivier de talents et relance · **F** Tests en ligne |
| shifts (78) | ★ **A** `shifts_auto` (planification automatique sous contraintes) · ★ **A** `shifts_marketplace` (bourse aux créneaux) · **F** Contrôle des repos légaux |
| ohs (128) | ★ **A** `ohs_medical` (visites médicales) · ★ **A** `ohs_chemicals` (fiches de données de sécurité) · ★ **A** `ohs_lockout` (consignation) |
| training (129) | ★ **A** `training_elearning` · ★ **A** `training_fund` (financement, FNE) · ★ **A** `training_reviews` (évaluation à froid) |

## Opérations

| Module | Ajouts proposés |
|---|---|
| maintenance (35) | ★ **A** `maintenance_iot` (relevés automatiques de compteurs) · ★ **A** `maintenance_contractors` · **F** Analyse des pannes (MTBF, MTTR, Pareto) |
| fleet (36) | ★ **A** `fleet_gps` · ★ **A** `fleet_optimizer` (tournées optimisées) · ★ **A** `fleet_billing` |
| dashboards (37) | ★ **A** `dashboards_export` (PDF / PowerPoint) · ★ **A** `dashboards_studio` · **F** Commentaires et annotations sur les widgets |
| quality (38) | ★ **A** `quality_8d` · ★ **A** `quality_suppliers` · ★ **A** `quality_documents` (maîtrise documentaire ISO 9001) |
| field_service (77) | ★ **A** `field_service_billing` · ★ **A** `field_service_contracts` · ★ **A** `field_service_stock` |
| helpdesk (134) | ★ **A** `helpdesk_discovery` (inventaire réseau automatique) · **F** Enquête de satisfaction après résolution · **F** Gestion des changements (ITIL : CAB, fenêtre) |

## Gouvernance

| Module | Ajouts proposés |
|---|---|
| legal (117) | ★ **A** `legal_corporate` (vie sociale : AG, PV, registre des titres) · ★ **A** `legal_contracts` · ★ **A** `legal_accounting` (provisions → compta) |
| internal_audit (118) | ★ **A** `audit_risk_register` · ★ **A** `audit_committee` · **F** Échantillonnage statistique |
| privacy (125) | ★ **A** `privacy_portal` (demandes des personnes en ligne) · ★ **A** `privacy_consents` · ★ **A** `privacy_vendors` (sous-traitants) |

## Santé

| Module | Ajouts proposés |
|---|---|
| hospital (39) | **F** Dossier de soins infirmiers (pancarte, constantes) · **F** Gestion des lits en temps réel · **A** `hospital_dhis2` (statistiques sanitaires nationales) |
| laboratory (40) | **F** Contrôle qualité interne (Levey-Jennings) · **F** Résultats en ligne pour le patient · **A** `laboratory_lis_referral` (envoi aux labos partenaires) |
| pharmacy (41) | **F** Lots, péremptions et retraits de lot · **F** Ordonnances renouvelables · **A** `pharmacy_insurance_tp` (tiers payant) |
| dental (51) | **F** Schéma dentaire interactif · **A** `dental_imaging` (radios DICOM) |
| veterinary (52) | **F** Carnet de vaccination et rappels au propriétaire · **F** Pension et hospitalisation animale |
| nursing_home (107) | **F** Plan de soins individualisé · **F** Portail famille (nouvelles, visites) |
| optician (108) | **F** Ordonnance et mesures (écart pupillaire, hauteurs) · **F** Tiers payant mutuelle |
| paramedical (109) | **F** Séances prescrites et décompte · **F** Bilans et comptes-rendus types |

## Éducation, culture, agriculture

| Module | Ajouts proposés |
|---|---|
| school (42) | **F** Emploi du temps automatique · **F** Cahier de textes et devoirs · **A** `school_transport` (cars, arrêts, présence) |
| elearning (43) | **F** Quiz avec banque de questions et correction automatique · **F** Classes virtuelles · **A** `elearning_scorm` (SCORM / xAPI) |
| training_center (53) | **F** Catalogue public et inscription en ligne · **F** Feuilles d'émargement signées |
| university (106) | **F** Inscriptions pédagogiques en ligne · **F** Délibérations et PV de jury · **A** `university_lmd_transcripts` (relevés LMD, ECTS) |
| library (71) | **F** OPAC public avec réservation · **A** `library_marc` (import / export MARC 21, Z39.50) |
| museum (72) | **F** Constats d'état et restauration · **F** Expositions et parcours · **A** `museum_online_collection` |
| historical_archives (136) | ★ **A** `historical_archives_digitization` (chaîne de numérisation) · **F** Salle de lecture : réservation de documents |
| farming (82) | **F** Carnet de parcelles et traitements phytosanitaires · **F** Calendrier cultural et alertes météo · **A** `farming_cooperative` (collecte chez les producteurs, paiement) |
| livestock (83) | **F** Généalogie et reproduction · **F** Plan sanitaire et traçabilité |
| fishery (84) | **F** Quotas et déclarations de capture · **F** Traçabilité du lot de la capture à la vente |
| mining (85) | **F** Teneurs et réconciliation mine / usine · **F** Registre des explosifs · **A** `mining_itie` (déclarations ITIE) |

## Commerce de détail et restauration

| Module | Ajouts proposés |
|---|---|
| shop (44) | **F** Promotions et lots · **A** `shop_ecommerce` (boutique en ligne synchronisée) |
| restaurant (45) | **F** Plan de salle et réservations de table · **F** Fiches techniques et coût matière · **A** `restaurant_delivery` (commandes en ligne et livraison) |
| bakery (54) | **F** Planification de la production selon les ventes · **F** Commandes clients (gâteaux, événements) |
| fuel_station (55) | **F** Jaugeage automatique des cuves · **F** Cartes carburant pour les flottes clientes |
| hardware_store (56) | **F** Devis chantier et ventes en gros · **F** Découpe et vente au mètre |
| wholesale (90) | **F** Prévente terrain (tablette) · **F** Remises par palier et ristournes de fin d'année |
| car_dealer (91) | **F** Financement et dossier de crédit · **F** Préparation et livraison du véhicule |
| catering (94) | **F** Fiches techniques et liste de production · **F** Gestion du personnel extra |

## Services

| Module | Ajouts proposés |
|---|---|
| hotel (46) | **F** Gouvernante (état des chambres) · **F** Tarification dynamique · **A** `hotel_keycards` (serrures électroniques) |
| beauty_salon (57) | **F** Fiche technique client (couleurs, soins) · **F** Commissions des employés |
| gym (58) | **F** Programmes d'entraînement et suivi · **F** Contrôle d'accès par QR / badge |
| events (59) | **F** Plan de salle et placement · **F** Badges et contrôle d'accès |
| travel_agency (60) | **F** Circuits et forfaits packagés · **F** Visas et documents de voyage |
| cinema (111) | **F** Abonnements et cartes de fidélité · **F** Confiserie liée à la caisse |
| leisure_park (112) | **F** Bracelets cashless · **F** Capacité et créneaux par attraction |
| laundry (113) | **F** Étiquettes code-barres des articles · **F** Collecte et livraison à domicile |
| funeral (114) | **F** Contrats obsèques prévoyance · **F** Gestion des concessions de cimetière |
| repair_shop (115) | **F** Garantie et retours · **F** Pièces détachées liées au stock |
| sports_club (110) | **F** Compétitions et classements · **F** Transferts de joueurs |

## Immobilier et BTP

| Module | Ajouts proposés |
|---|---|
| property_rental (48) | **F** Révision annuelle des loyers · **F** États des lieux sur tablette avec photos |
| real_estate_agency (61) | **F** Rapprochement acquéreurs / biens · **F** Visites virtuelles |
| construction (62) | **F** Planning de chantier · **F** Journal de chantier avec photos · **A** `construction_bim` (lecture IFC, métrés) |
| condominium (100) | **F** Vote en ligne pour l'AG · **F** Carnet d'entretien de l'immeuble |

## Transport et logistique

| Module | Ajouts proposés |
|---|---|
| garage (49) | ★ **A** `garage_insurance` (sinistres et experts) · ★ **A** `garage_appointments` |
| vehicle_rental (63) | ★ **A** `rental_online` · ★ **A** `rental_gps` |
| passenger_transport (64) | ★ **A** `passenger_fleet` (lien avec la flotte) · **F** Rendement par ligne et taux de remplissage |
| freight_forwarding (65) | **F** Suivi des conteneurs (suivi des armateurs) · **F** Calcul de la marge par dossier |
| warehousing (92) | **F** Facturation du stockage au m² / à la palette · **F** Optimisation des emplacements (classes ABC) |
| courier (93) | **F** Preuve de livraison (photo, signature, code) · **F** Tarification par zone et poids |

## Par où commencer

1. **Les ★** : déjà déclarés dans les manifestes, ils sont prévus par l'architecture et attendus par les écrans de réglages.
   Il y en a environ 90.
2. **Les transverses à fort effet** : `search_fulltext`, `ai_ocr`, `ai_rag`, `notifications_push`, `users_sso`,
   `tax_withholding`, `accounting_einvoice_archive`.
3. **Les spécifiques Cameroun / CEMAC** : `sales_einvoice_cm`, `tax_withholding`, `budgets_public_sector`,
   `payments_qr_merchant`, `microfinance_credit_bureau`.


## Principe IA (26/12)

Aucun module métier ne contient de code IA. Le socle IA (modules 8, 139, 140 et leurs add-ons) agit sur tous les
modules, présents et futurs, par leurs propres routes et avec les droits de la personne : la passerelle découvre
ressources, champs et actions, lit le texte des fichiers renvoyés (PDF, Word, tableur, texte), et les savoir-faire
métier (trier des CV, revoir un contrat, noter des pistes) sont des compétences (`ai_skills`), pas des add-ons de
module. Les rares raccourcis propres à un module vivent dans `modules/ai_assistant/module_tools/`.
