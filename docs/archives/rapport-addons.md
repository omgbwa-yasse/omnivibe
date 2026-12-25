# Rapport : les add-ons à ajouter à chaque application

*Date : 23 décembre 2026. Ce rapport complète [rapport-concurrents.md](rapport-concurrents.md) : chaque add-on comble un manque relevé face au concurrent, ou relie deux applications.*

## Principes
- Un add-on ne modifie jamais le code de base. Il se branche sur les événements et les registres du noyau (recherche, imports, sauvegardes, outils IA), comme `correspondence_tasks` ou `workplaces_archives` aujourd'hui.
- Deux types :
  - **Liaison** : il relie deux applications installées ; il n'apparaît que si les deux le sont ;
  - **Fonction** : il ajoute une capacité à une seule application.
- Les add-ons existants, à ne pas refaire :
  - les stockages externes des Archives (S3, Drive, OneDrive, Dropbox, Box, WebDAV) ;
  - l'antivirus ClamAV ;
  - les liaisons Courrier vers Documents et Tâches, l'accusé de réception et l'aiguillage du courrier ;
  - la liaison Trésorerie vers Comptabilité ;
  - la paie Cameroun ;
  - le webmail vers le registre du courrier ;
  - le classement des documents des Espaces de travail ;
  - le portail et les versements des Archives historiques.
- **Priorité** : **P1** à faire d'abord, **P2** ensuite, **P3** plus tard.

## Add-ons du noyau, utiles à toutes les applications
Ils sont à faire en premier : chacun sert des dizaines d'applications.

| Add-on | Type | Ce qu'il fait | Priorité |
|---|---|---|---|
| `viewer` Lecteur intégré | Fonction | ouvre les PDF, images et vidéos dans Omni, sans téléchargement, avec zoom, pages et plein écran, partout où il y a un fichier | P1 (demandé) |
| `chat_workplaces` Workplaces dans la messagerie | Liaison | une section « Workplaces » dans le chat montre les messages des espaces et permet d'y répondre sans quitter le chat | P1 (demandé) |
| `payments_mobile_money` | Fonction | passerelles MTN MoMo, Orange Money et Wave : liens de paiement, encaissement, rapprochement automatique | P1 |
| `notifications_sms_whatsapp` | Fonction | canaux SMS et WhatsApp pour les notifications, rappels et reçus | P1 |
| `portal` Portail générique | Fonction | espace en ligne pour les clients, usagers et parents : suivre, payer, télécharger | P1 |
| `documents_sign` Signature électronique | Fonction | signature des documents produits par le moteur de documents, avec preuve horodatée | P2 |
| `archives_ocr` Lecture automatique | Fonction | lit le texte des scans pour la recherche plein texte et le pré-remplissage | P2 |
| `calendar_sync` | Fonction | synchronisation bidirectionnelle avec Google Agenda et Outlook | P2 |
| `statistics_schedule` | Fonction | envoi programmé d'une statistique ou d'un tableau de bord par e-mail (CSV ou Excel) | P2 |
| `backups_encrypt` | Fonction | chiffrement des sauvegardes par mot de passe et sauvegardes planifiées | P2 |

## Commerce et gestion commerciale

| Application | Add-on proposé | Type | Ce qu'il fait | Priorité |
|---|---|---|---|---|
| Contacts / CRM | `crm_pipeline` | Fonction | opportunités par étapes, montants, prévisions | P1 |
|  | `contacts_whatsapp` | Liaison (→ Notifications) | historique des échanges WhatsApp sur la fiche du contact | P2 |
| Ventes | `sales_stock` | Liaison (→ Stock) | une facture validée sort le stock ; les produits sans stock sont signalés | P1 |
|  | `sales_portal_quote` | Liaison (→ Portail) | le client consulte, signe et paie son devis en ligne | P2 |
|  | `sales_pricelists` | Fonction | listes de prix par client et remises par volume | P2 |
| Achats | `purchases_stock` | Liaison (→ Stock) | une réception entre en stock ; réassort proposé à partir des règles du Stock | P1 |
|  | `purchases_tender` | Fonction | appel d'offres à plusieurs fournisseurs, avec comparatif | P2 |
| Stock | `stock_barcode` | Fonction | codes-barres, scan par caméra du téléphone, étiquettes | P1 |
|  | `stock_valuation_accounting` | Liaison (→ Comptabilité) | valorisation FIFO ou coût moyen et écritures de stock | P2 |
| Point de vente | `pos_offline` | Fonction | caisse hors ligne, synchronisée au retour du réseau | P1 |
|  | `pos_hardware` | Fonction | imprimante ticket, tiroir-caisse, lecteur de codes-barres | P2 |
| Boutique | `shop_website` | Fonction | vitrine en ligne et panier, branchés sur la Boutique et le Stock | P2 |
|  | `shop_delivery` | Liaison (→ Coursier) | une commande en ligne crée une course | P3 |
| Quincaillerie | `hardware_store_site_quote` | Liaison (→ BTP) | le devis du chantier devient une vente au comptoir | P3 |
|  | `hardware_store_delivery` | Liaison (→ Livraisons et flotte) | la livraison des matériaux sur le chantier passe en tournée | P3 |
| Commerce de gros | `wholesale_mobile_orders` | Fonction | prise de commande par les représentants sur mobile | P2 |
|  | `wholesale_fleet` | Liaison (→ Livraisons et flotte) | les tournées de livraison des commandes | P3 |
| Contrats | `contracts_sign` | Liaison (→ Signature) | signature électronique du contrat et de ses avenants | P2 |
|  | `contracts_billing` | Liaison (→ Ventes) | échéancier de facturation tiré du contrat | P2 |
| Abonnements | `subscriptions_dunning` | Liaison (→ Recouvrement) | relances automatiques d'impayés et suspension | P2 |
|  | `subscriptions_mobile_money` | Liaison (→ Paiement mobile) | prélèvement récurrent par paiement mobile | P2 |
| Adhésions | `memberships_portal` | Liaison (→ Portail) | renouvellement et paiement en ligne de la cotisation | P3 |
|  | `memberships_directory` | Fonction | annuaire des membres | P3 |
| Restaurant | `restaurant_kitchen_display` | Fonction | écran cuisine des commandes à préparer | P2 |
|  | `restaurant_stock` | Liaison (→ Stock) | les ventes consomment les ingrédients des recettes | P2 |
|  | `restaurant_booking` | Liaison (→ Rendez-vous) | réservation de tables | P3 |
| Boulangerie | `bakery_stock` | Liaison (→ Stock) | la production consomme les ingrédients et entre les produits finis | P2 |
|  | `bakery_forecast` | Fonction | production proposée à partir des ventes passées | P3 |
| Traiteur | `catering_events` | Liaison (→ Événements) | un devis accepté crée l'événement et ses besoins | P3 |
|  | `catering_purchases` | Liaison (→ Achats) | commandes d'ingrédients tirées des menus | P3 |
| Station-service | `fuel_station_fleet_cards` | Liaison (→ Livraisons et flotte) | cartes carburant des flottes clientes, facturées au mois | P2 |
|  | `fuel_station_pos` | Liaison (→ Point de vente) | la boutique de la station passe par la caisse | P3 |
| Concession auto | `car_dealer_garage` | Liaison (→ Garage) | le véhicule vendu passe dans l'historique et les rappels d'entretien du garage | P2 |
|  | `car_dealer_financing` | Fonction | simulation de financement et de leasing | P3 |

## Finance

| Application | Add-on proposé | Type | Ce qu'il fait | Priorité |
|---|---|---|---|---|
| Comptabilité | `accounting_dsf_cm` | Fonction | états financiers SYSCOHADA et liasse DSF prêts à déposer | P1 |
|  | `accounting_sales_purchases` | Liaison (→ Ventes, Achats) | écritures automatiques des factures clients et fournisseurs | P1 |
|  | `accounting_payroll` | Liaison (→ Paie) | écritures de paie | P2 |
| Analytique | `analytic_projects` | Liaison (→ Projets) | chaque projet devient une section analytique | P3 |
|  | `analytic_budgets` | Liaison (→ Budgets) | écarts entre budget et réalisé par section | P3 |
| Budgets | `budgets_purchases` | Liaison (→ Achats) | un bon de commande engage le crédit et bloque en cas de dépassement | P2 |
|  | `budgets_scenarios` | Fonction | versions et simulations de budget | P3 |
| Trésorerie | `treasury_bank_feeds` | Fonction | relevés bancaires importés automatiquement | P2 |
|  | `treasury_mobile_money` | Liaison (→ Paiement mobile) | les comptes de paiement mobile comme comptes de trésorerie | P2 |
| Paiements | `payments_card` | Fonction | paiement par carte (CinetPay, Stripe) | P2 |
|  | `payments_links` | Liaison (→ Notifications) | lien de paiement envoyé par SMS ou e-mail | P1 |
| Recouvrement | `collections_sms` | Liaison (→ SMS) | relances par SMS et WhatsApp, avec lien de paiement | P1 |
|  | `collections_portal` | Liaison (→ Portail) | espace débiteur : voir et payer sa dette | P2 |
| Immobilisations | `fixed_assets_barcode` | Fonction | étiquettes et inventaire physique par scan | P3 |
|  | `fixed_assets_maintenance` | Liaison (→ Maintenance) | l'immobilisation et l'équipement de maintenance ne font qu'un | P3 |
| Microfinance | `microfinance_agent_app` | Fonction | application agent de collecte hors ligne | P1 |
|  | `microfinance_mobile_money` | Liaison (→ Paiement mobile) | remboursement des échéances par paiement mobile | P1 |
|  | `microfinance_aml` | Liaison (→ LBC/FT) | filtrage des membres et des opérations | P2 |
| Conformité LBC/FT | `aml_sanctions_feed` | Fonction | listes ONU, UE et OFAC mises à jour automatiquement | P1 |
|  | `aml_money_transfer` | Liaison (→ Transfert d'argent) | filtrage en temps réel des envois | P1 |
| Transfert d'argent | `money_transfer_kyc_photo` | Fonction | contrôle d'identité par photo de la pièce | P2 |
|  | `money_transfer_mobile_payout` | Liaison (→ Paiement mobile) | paiement au bénéficiaire sur son portefeuille mobile | P2 |
| Courtage assurance | `insurance_portal` | Liaison (→ Portail) | l'assuré consulte ses contrats et déclare un sinistre | P2 |
|  | `insurance_vehicle_rental` | Liaison (→ Location de véhicules) | l'assurance des véhicules loués | P3 |
| Tontines | `tontines_member_app` | Fonction | les membres voient leurs cotisations et les tours sur mobile | P2 |
|  | `tontines_mobile_money` | Liaison (→ Paiement mobile) | cotisation par paiement mobile | P2 |
| Cabinet juridique / comptable | `firm_portal` | Liaison (→ Portail) | le client dépose ses pièces et suit son dossier | P2 |
|  | `firm_legal` | Liaison (→ Affaires juridiques) | partage des dossiers contentieux et des audiences | P3 |

## Ressources humaines

| Application | Add-on proposé | Type | Ce qu'il fait | Priorité |
|---|---|---|---|---|
| Dossiers RH | `hr_self_service` | Fonction | le salarié consulte son dossier, ses bulletins et fait ses demandes | P1 |
|  | `hr_org_chart` | Liaison (→ Organisations) | organigramme visuel interactif à partir des postes | P2 |
| Temps et congés | `attendance_biometric` | Fonction | pointeuses à badge ou à reconnaissance faciale | P2 |
|  | `attendance_payroll` | Liaison (→ Paie) | absences et heures supplémentaires passées en variables de paie | P1 |
| Paie | `payroll_bank_transfer` | Liaison (→ Trésorerie) | fichier de virements de masse | P1 |
|  | `payroll_cm_declarations` | Fonction | télédéclarations CNPS et DIPE | P1 |
|  | `payroll_payslip_email` | Liaison (→ Notifications) | bulletins envoyés au salarié, protégés par mot de passe | P2 |
| Planning | `shifts_mobile` | Fonction | planning et échanges de créneaux sur mobile | P2 |
|  | `shifts_attendance` | Liaison (→ Temps et congés) | comparaison entre le prévu et le pointé | P2 |
| Formation | `training_elearning` | Liaison (→ E-learning) | les sessions en ligne et le suivi des cours | P3 |
|  | `training_recruitment` | Liaison (→ Recrutement) | parcours d'intégration des nouvelles recrues | P3 |
| Recrutement | `recruitment_job_boards` | Fonction | publication sur les sites d'emploi et page carrières | P2 |
|  | `recruitment_hr` | Liaison (→ Dossiers RH) | le candidat retenu devient salarié en un clic | P1 |
| SST | `ohs_mobile_inspection` | Fonction | inspections sur mobile avec photos | P2 |
|  | `ohs_maintenance` | Liaison (→ Maintenance) | un danger lié à un équipement crée un ordre de travail | P3 |

## Collaboration

| Application | Add-on proposé | Type | Ce qu'il fait | Priorité |
|---|---|---|---|---|
| Courrier | `correspondence_ocr` | Liaison (→ Lecture automatique) | pré-remplit l'objet et l'expéditeur à partir du scan | P2 |
|  | `correspondence_sign` | Liaison (→ Signature) | signature électronique des réponses | P2 |
| Archives / GED | `archives_fulltext` | Fonction | recherche dans le contenu des fichiers | P1 |
|  | `archives_viewer` | Liaison (→ Lecteur) | consultation sans téléchargement | P1 |
| Tâches | `tasks_recurring` | Fonction | tâches récurrentes | P2 |
|  | `tasks_calendar` | Liaison (→ Calendrier) | les échéances dans l'agenda | P3 |
| Projets | `projects_gantt` | Fonction | Gantt avec dépendances | P1 |
|  | `projects_timesheet_billing` | Liaison (→ Ventes) | les temps passés facturés au client | P2 |
| Calendrier | `calendar_visio` | Fonction | lien de visioconférence dans l'événement | P2 |
| Messagerie interne | `chat_calls` | Fonction | appels audio et vidéo | P2 |
|  | `chat_workplaces` | Liaison (→ Espaces de travail) | voir les add-ons du noyau | P1 |
| Webmail | `webmail_contacts` | Liaison (→ Contacts) | l'historique des e-mails sur la fiche du contact | P2 |
|  | `webmail_helpdesk` | Liaison (→ Helpdesk) | un e-mail reçu devient un ticket | P2 |
| Espaces de travail | `workplaces_coediting` | Fonction | coédition des documents en direct | P3 |
|  | `workplaces_wiki` | Fonction | pages wiki | P3 |
| Workflows | `workflows_connectors` | Fonction | déclencheurs et actions vers des services externes | P2 |
|  | `workflows_sign` | Liaison (→ Signature) | étape de signature dans un circuit | P2 |
| Rendez-vous | `appointments_booking_page` | Liaison (→ Portail) | page publique de réservation avec paiement | P1 |
|  | `appointments_sms` | Liaison (→ SMS) | rappels la veille | P1 |

## Opérations et gouvernance

| Application | Add-on proposé | Type | Ce qu'il fait | Priorité |
|---|---|---|---|---|
| Maintenance | `maintenance_qr` | Fonction | QR code sur chaque équipement, qui ouvre sa fiche ou une demande | P2 |
|  | `maintenance_stock` | Liaison (→ Stock) | les pièces consommées sortent du stock | P2 |
| Interventions terrain | `field_service_mobile` | Fonction | application technicien hors ligne avec signature du client | P1 |
|  | `field_service_sales` | Liaison (→ Ventes) | l'intervention terminée est facturée | P2 |
| Helpdesk | `helpdesk_email_whatsapp` | Liaison (→ Webmail, WhatsApp) | les tickets arrivent par e-mail et WhatsApp | P1 |
|  | `helpdesk_knowledge_base` | Fonction | base de connaissances publique | P2 |
| Qualité | `quality_documents` | Liaison (→ Archives) | documents qualité versionnés et approuvés | P2 |
|  | `quality_audit` | Liaison (→ Audit interne) | les constats d'audit deviennent des non-conformités | P3 |
| Tableaux de bord | `dashboards_share` | Fonction | partage d'un tableau de bord par lien sécurisé | P3 |
| Affaires juridiques | `legal_contracts` | Liaison (→ Contrats) | un litige lié au contrat qu'il concerne | P3 |
| Audit interne | `internal_audit_questionnaires` | Fonction | questionnaires envoyés aux audités | P3 |
| Données personnelles | `privacy_web_consent` | Fonction | bandeau de consentement et registre | P2 |
|  | `privacy_portal` | Liaison (→ Portail) | demandes d'accès et d'effacement en ligne | P3 |

## Transport et logistique

| Application | Add-on proposé | Type | Ce qu'il fait | Priorité |
|---|---|---|---|---|
| Livraisons et flotte | `fleet_driver_app` | Fonction | application chauffeur avec preuve de livraison (photo, signature) | P1 |
|  | `fleet_maintenance` | Liaison (→ Maintenance) | l'entretien des véhicules dans la maintenance | P2 |
| Coursier | `courier_tracking_page` | Fonction | lien de suivi public pour le destinataire | P2 |
|  | `courier_mobile_money` | Liaison (→ Paiement mobile) | paiement à la livraison par portefeuille mobile | P2 |
| Transit | `freight_customs_edi` | Fonction | échange avec la douane (Sydonia / GUCE) | P1 |
|  | `freight_accounting` | Liaison (→ Comptabilité) | débours et facturation comptabilisés | P2 |
| Entrepôt (WMS) | `warehousing_scanners` | Fonction | terminaux de scan pour la réception et la préparation | P2 |
|  | `warehousing_freight` | Liaison (→ Transit) | réception directe des conteneurs dédouanés | P3 |
| Garage | `garage_sms_quote` | Liaison (→ SMS) | le devis est envoyé par SMS, avec accord en ligne | P2 |
|  | `garage_parts_catalog` | Fonction | catalogue de pièces constructeur | P3 |
| Location de véhicules | `vehicle_rental_online` | Liaison (→ Portail) | réservation en ligne | P2 |
|  | `vehicle_rental_photo_inspection` | Fonction | état des lieux photo sur mobile | P2 |
| Transport de voyageurs | `passenger_online_tickets` | Liaison (→ Portail, Paiement mobile) | vente de billets en ligne | P1 |
|  | `passenger_scan_app` | Fonction | contrôle des billets à l'embarquement | P2 |

## Immobilier et construction

| Application | Add-on proposé | Type | Ce qu'il fait | Priorité |
|---|---|---|---|---|
| Gestion locative | `rental_tenant_portal` | Liaison (→ Portail, Paiement mobile) | le locataire paie son loyer et signale un incident | P1 |
|  | `rental_maintenance` | Liaison (→ Maintenance) | un incident locatif devient une intervention | P3 |
| Syndic | `condominium_online_vote` | Fonction | vote en ligne en assemblée | P2 |
|  | `condominium_portal` | Liaison (→ Portail) | extranet des copropriétaires | P2 |
| Agence immobilière | `real_estate_portals` | Fonction | diffusion des annonces vers les portails | P2 |
|  | `real_estate_rental` | Liaison (→ Gestion locative) | le bien loué par l'agence passe en gestion | P2 |
| BTP | `construction_mobile_diary` | Fonction | journal de chantier mobile avec photos géolocalisées | P2 |
|  | `construction_purchases` | Liaison (→ Achats) | les matériaux commandés depuis le chantier | P2 |

## Santé

| Application | Add-on proposé | Type | Ce qu'il fait | Priorité |
|---|---|---|---|---|
| Hôpital / clinique | `hospital_insurance_billing` | Liaison (→ Courtage, Ventes) | facturation des tiers payants et des assurances | P1 |
|  | `hospital_appointments` | Liaison (→ Rendez-vous) | prise de rendez-vous des consultations | P1 |
|  | `hospital_lab_pharmacy` | Liaison (→ Laboratoire, Pharmacie) | prescriptions envoyées au labo et à la pharmacie | P2 |
| Laboratoire | `laboratory_analyzers` | Fonction | connexion aux automates (HL7 / ASTM) | P2 |
|  | `laboratory_results_portal` | Liaison (→ Portail) | le patient télécharge ses résultats | P2 |
| Pharmacie | `pharmacy_stock` | Liaison (→ Stock) | lots et péremptions dans le stock | P2 |
|  | `pharmacy_interactions` | Fonction | alerte d'interactions médicamenteuses | P3 |
| Cabinet dentaire | `dental_imaging` | Fonction | radios dans le dossier, avec le lecteur intégré | P3 |
|  | `dental_sms` | Liaison (→ SMS) | rappels de rendez-vous | P3 |
| Paramédical | `paramedical_booking` | Liaison (→ Rendez-vous) | réservation en ligne | P2 |
| Opticien | `optician_insurance` | Liaison (→ Courtage) | tiers payant des mutuelles | P3 |
| Vétérinaire | `veterinary_vaccine_sms` | Liaison (→ SMS) | rappels de vaccins | P3 |
|  | `veterinary_pos` | Liaison (→ Point de vente) | vente des produits à la caisse | P3 |
| Maison de retraite | `nursing_home_family_portal` | Liaison (→ Portail) | nouvelles et factures pour les familles | P3 |

## Éducation, culture, services, agriculture

| Application | Add-on proposé | Type | Ce qu'il fait | Priorité |
|---|---|---|---|---|
| École | `school_parent_portal` | Liaison (→ Portail, Paiement mobile) | notes, absences et paiement des frais | P1 |
|  | `school_timetable` | Fonction | emploi du temps des classes et des salles | P2 |
| Université | `university_admissions` | Liaison (→ Portail) | candidatures en ligne | P2 |
|  | `university_elearning` | Liaison (→ E-learning) | les cours en ligne par unité d'enseignement | P3 |
| E-learning | `elearning_video` | Liaison (→ Lecteur) | vidéos avec suivi de lecture | P2 |
|  | `elearning_virtual_class` | Fonction | classes virtuelles | P3 |
| Centre de formation | `training_center_catalog` | Liaison (→ Portail) | catalogue public avec inscription | P2 |
|  | `training_center_sign` | Liaison (→ Signature) | émargement électronique | P2 |
| Bibliothèque | `library_opac` | Liaison (→ Portail) | catalogue public en ligne | P2 |
|  | `library_z3950` | Fonction | import de notices | P3 |
| Musée | `museum_online_collection` | Liaison (→ Portail) | collection en ligne | P3 |
|  | `museum_ticketing` | Liaison (→ Événements) | billetterie des expositions | P3 |
| Archives historiques | `historical_archives_ead` | Fonction | import et export EAD / EAC, OAI-PMH | P2 |
|  | `historical_archives_viewer` | Liaison (→ Lecteur) | consultation des numérisations | P1 |
| Hôtel | `hotel_channel_manager` | Fonction | synchronisation avec Booking et Expedia | P1 |
|  | `hotel_pos` | Liaison (→ Point de vente, Restaurant) | les consommations portées sur la note de la chambre | P2 |
| Événements | `events_online_tickets` | Liaison (→ Portail, Paiement mobile) | billetterie en ligne | P1 |
|  | `events_scan_app` | Fonction | scan des billets à l'entrée | P2 |
| Salle de sport | `gym_member_app` | Liaison (→ Portail) | réservation des cours | P2 |
|  | `gym_subscriptions` | Liaison (→ Abonnements) | les formules gérées en abonnement | P3 |
| Salon de beauté | `beauty_booking` | Liaison (→ Rendez-vous, SMS) | réservation en ligne et rappels | P2 |
| Cinéma et théâtre | `cinema_online_seats` | Liaison (→ Portail) | choix de la place en ligne | P2 |
| Parc de loisirs | `leisure_park_online` | Liaison (→ Portail) | billets datés en ligne | P3 |
| Pressing | `laundry_sms_ready` | Liaison (→ SMS) | SMS « prêt à retirer » | P3 |
|  | `laundry_courier` | Liaison (→ Coursier) | collecte et livraison | P3 |
| Atelier de réparation | `repair_shop_tracking` | Liaison (→ SMS, Portail) | suivi de la réparation | P3 |
| Pompes funèbres | `funeral_notices` | Liaison (→ Portail) | avis de décès en ligne | P3 |
| Agence de voyages | `travel_gds` | Fonction | connexion à Amadeus | P2 |
|  | `travel_itinerary` | Liaison (→ Portail) | itinéraire client en ligne | P3 |
| Club sportif | `sports_club_member_app` | Liaison (→ Portail, Paiement mobile) | licences et cotisations en ligne | P3 |
| Exploitation agricole | `farming_maps_weather` | Fonction | carte des parcelles et météo | P2 |
|  | `farming_stock` | Liaison (→ Stock) | intrants et récoltes en stock | P2 |
| Élevage | `livestock_rfid` | Fonction | identification RFID | P3 |
|  | `livestock_veterinary` | Liaison (→ Vétérinaire) | les soins vétérinaires dans le dossier de l'animal | P3 |
| Pêche et aquaculture | `fishery_sensors` | Fonction | capteurs de qualité d'eau | P3 |
| Mines et carrières | `mining_weighbridge` | Fonction | pont-bascule connecté | P3 |
|  | `mining_ohs` | Liaison (→ SST) | les incidents de tir dans la SST | P3 |

## Plan proposé

| Vague | Add-ons | Effet |
|---|---|---|
| 1 | `viewer`, `chat_workplaces` (déjà demandés), `payments_mobile_money`, `notifications_sms_whatsapp` | débloque les P1 de plus de 30 applications |
| 2 | `portal`, puis les liaisons portail en P1 (école, location, billetterie, rendez-vous, voyageurs) | ouvre Omni aux clients et usagers |
| 3 | liaisons de gestion : `sales_stock`, `purchases_stock`, `accounting_sales_purchases`, `attendance_payroll`, `recruitment_hr`, `payroll_bank_transfer` | les applications de gestion travaillent ensemble |
| 4 | applications mobiles hors ligne : `pos_offline`, `field_service_mobile`, `fleet_driver_app`, `microfinance_agent_app` | le terrain sans réseau |

Chaque add-on suit le même modèle que ceux qui existent :
- un manifeste qui déclare les applications requises ;
- les abonnements aux événements ;
- des tests ;
- une fiche dans le marketplace, dans la catégorie « Extensions ».
