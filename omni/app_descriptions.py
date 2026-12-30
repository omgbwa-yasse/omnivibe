# ruff: noqa: E501  (one text per line)
"""French presentations of the applications whose documents have none (or an English one), for the marketplace.

Only for these: the other applications are presented by their own README. Each text says what the code of the
application does today; update it with the application, or give the application a README and delete its line.
"""

DESCRIPTIONS: dict[str, str] = {
    "accounting": "Comptabilité en partie double pour tout pays : plan de comptes, journaux, exercices et périodes, écritures (saisie, validation, extourne), lettrage, clôtures, devises et états financiers. Le référentiel (SYSCOHADA révisé, PCG, IFRS…) vient du pack pays de l'entité ; sans pack, le plan de comptes est libre.",
    # ── Applications ─────────────────────────────────────────────────────────────────────────
    "appointments": "Prise de rendez-vous : services réservables, prestataires (personnes ou salles), disponibilités de la semaine et réservations.",
    "associations": "Gestion de tous les types d'associations (professionnelles, de quartier, de ressortissants, amicales, ONG…) et des partis politiques : statuts, sections, adhérents et cartes, cotisations et arriérés, réunions, élections et mandats, solidarité, activités, livre de caisse et formalités légales.",
    "bakery": "Boulangerie et production alimentaire : recettes avec leur rendement, ordres de production par jour, lots et dates limites, pertes et invendus. La production sort les ingrédients du stock et y entre les produits finis.",
    "beauty_salon": "Salon de beauté et spa : prestations liées aux services réservables, équipe et taux de commission, forfaits prépayés de plusieurs séances, visites et commissions.",
    "budgets": "Budgets par exercice : budget initial et budgets modificatifs, vote, suivi du réalisé à partir de la comptabilité et, si besoin, d'une section analytique.",
    "car_dealer": "Concession automobile : véhicules neufs et d'occasion suivis par numéro de châssis, essais, reprises, financements et ventes.",
    "catering": "Traiteur : devis d'événement par convive, menus, location de matériel (vaisselle, tentes…) selon les disponibilités, fiche de production, livraison et retour du matériel.",
    "cinema": "Cinéma et salle de spectacle : salles avec leur plan de sièges, films, pièces et concerts, séances, vente des places, et confiserie par le point de vente.",
    "contracts": "Contrats de toute nature : types de contrats, parties, durée, renouvellement, avenants et alertes d'échéance.",
    "elearning": "Formation en ligne : cours, modules et leçons, questionnaires corrigés automatiquement, devoirs à rendre et suivi de la progression.",
    "events": "Événementiel : événements, types de billets avec leurs quotas, billets à code unique et contrôle à l'entrée, prestataires et matériel loué.",
    "fixed_assets": "Immobilisations : registre des biens, plans d'amortissement et sorties, avec les écritures passées dans la comptabilité.",
    "forms": "Formulaires pour collecter des demandes et des réponses : champs de tous types, pages, conditions d'affichage et suivi des réponses reçues.",
    "fuel_station": "Station-service : cuves suivies en stock, pompes et pistolets, équipes avec relevé des index, jaugeages et livraisons de carburant.",
    "funeral": "Pompes funèbres : dossiers des défunts, contact de la famille, catalogue des prestations (cercueil, transport, soins, morgue…), cérémonies et contrats de prévoyance.",
    "gym": "Salle de sport : cartes et journal des accès, coachs, cours collectifs et réservations. L'accès dépend de l'abonnement ou de l'adhésion en cours.",
    "hardware_store": "Quincaillerie et matériaux : unités de vente (sac, tonne, mètre…) converties en unité de stock, prix par quantité au détail et en gros, comptes clients avec plafond de crédit.",
    "hotel": "Hôtel : types de chambres et tarifs, chambres et état du ménage, réservations, arrivées et départs, séjours avec leurs consommations.",
    "laundry": "Pressing et blanchisserie : tarifs par type d'article, dépôts avec articles étiquetés, suivi dans l'atelier, retraits et réclamations.",
    "leisure_park": "Parc de loisirs : billets datés avec code, attractions avec capacité et taille minimale, files d'attente virtuelles par créneau et passes annuels.",
    "memberships": "Adhésions et cotisations d'un club : catégories, membres avec numéro de carte et cotisations par période.",
    "payments": "Paiements reçus et versés : modes de paiement, confirmation, règlement d'un ou de plusieurs documents, reçus numérotés, remboursements, annulations et lots de paiements.",
    "pos": "Point de vente : caisses, ouverture et clôture avec contrôle de l'écart, tickets et paiements par mode. Chaque ticket devient une facture et sort les produits du stock.",
    "projects": "Projets : équipe, jalons, tâches, budget et dépenses, avancement et clôture contrôlée.",
    "purchases": "Achats : commandes aux fournisseurs et réceptions, même partielles, qui entrent dans le stock.",
    "repair_shop": "Atelier de réparation (téléphones, électronique, électroménager) : fiches de réparation, diagnostic et devis, accord du client, pièces prises en stock, main-d'œuvre, livraison et garantie.",
    "restaurant": "Restaurant : salles et tables, cartes et menus, recettes avec coût matière, commandes par table et écran de cuisine.",
    "sales": "Ventes : devis, factures et avoirs réunis dans un même suivi, du brouillon au règlement.",
    "school": "École : années scolaires, niveaux, classes, matières, élèves et inscriptions, évaluations, notes, bulletins et frais de scolarité facturés par les Ventes.",
    "shop": "Boutique : déclinaisons de produits (taille, couleur…), promotions, catalogue des fournisseurs et ventes à la caisse.",
    "sports_club": "Club sportif et fédération : saisons, catégories d'âge, licences, équipes, compétitions, matchs, résultats et classements.",
    "stock": "Stock : entrepôts, lots avec date de péremption, quantités disponibles, mouvements tracés, seuils de réapprovisionnement et inventaires.",
    "subscriptions": "Abonnements : formules avec période d'essai, facturation à chaque période par les Ventes, renouvellement automatique et résiliation.",
    "training_center": "Centre de formation : catalogue, formateurs, sessions, inscriptions avec liste d'attente, présences par jour, évaluations et attestations.",
    "travel_agency": "Agence de voyage : dossiers clients, voyageurs, réservations (vol, hôtel, transfert, visa, assurance) avec coût et prix de vente, forfaits types et billets émis.",
    "university": "Université au format LMD : facultés, programmes, semestres, unités d'enseignement avec crédits ECTS, inscriptions pédagogiques, sessions d'examen, rattrapages et résultats.",
    "visitors": "Accueil des visiteurs : arrivée, badge et départ, hôte prévenu, liste des personnes présentes en cas d'évacuation, refus d'accès et effacement des données après la durée de conservation.",
    "website": "Site web construit par blocs, sans code : pages, menus et thème, avec des extensions qui relient le site aux autres applications (boutique, réservations, formulaires…).",
    "wholesale": "Grossiste et distribution : listes de prix par client, commerciaux, tournées de livraison avec stock du véhicule, ventes en tournée et retours.",
    # ── Add-ons ──────────────────────────────────────────────────────────────────────────────
    "accounting_analysis": "Analyse financière : importe la balance d'un client ou d'une autre entité et l'analyse comme la comptabilité de l'entité.",
    "accounting_sycebnl": "Comptabilité des entités à but non lucratif (SYCEBNL) : fonds affectés et subventions avec leur emploi, et système minimal de trésorerie.",
    "associations_analytics": "Indicateurs d'une association par période : adhérents, cotisations à jour, participation aux réunions, aides versées et dépenses des projets.",
    "associations_commissions": "Commissions d'une association : mandat, période d'activité et membres avec leur rôle.",
    "associations_crm": "Suivi de la relation avec les adhérents : appels et échanges, notes, résultat et prochaine action prévue.",
    "associations_documents": "Bibliothèque de l'association : statuts, procès-verbaux, rapports, décisions et attestations, avec version, approbation et choix de les rendre publics.",
    "associations_elections": "Scrutins en ligne pour les élections de l'association : dates d'ouverture et de clôture, vote secret et double authentification.",
    "associations_forum": "Forum de l'association ou d'une section : sujets, sujets épinglés et clôture des discussions.",
    "associations_funding": "Campagnes de collecte de l'association : objectif, montant collecté, dons et donateurs, numéros de reçu.",
    "associations_mobile": "Appareils mobiles des adhérents : enregistrement, activation et dernière connexion.",
    "associations_partners": "Partenaires et sponsors de l'association : engagement et contribution de chacun.",
    "associations_party": "Partis politiques : représentations par niveau (nationale, régionale, locale, comité de base, cellule) et mandats de leurs responsables.",
    "associations_party_forum": "Forum politique du parti ou d'une représentation, relié aux canaux de la messagerie interne.",
    "associations_portal": "Portail des adhérents : cotisations, profil, activités, réunions, bénévolat, votes et demandes d'aide. Des adhérents peuvent aussi y gérer l'association selon leur profil, et déléguer leurs droits.",
    "associations_projects": "Relie les projets de l'application Projets à une association ou à une section.",
    "associations_rules": "Règles locales par pays et par type d'association : référence légale, délai de convocation, nombre de procurations et devise des cotisations.",
    "associations_tasks": "Relie les tâches de l'application Tâches à une association ou à une section.",
    "associations_volunteers": "Bénévoles et missions : compétences, disponibilités, lieu, dates et nombre de places.",
    "bookstore": "Librairie et papeterie : catalogue de livres (ISBN, auteurs, éditeurs, collections, niveaux scolaires) et listes de fournitures vendues en un seul lot.",
    "budgets_control": "Contrôle de gestion : seuils d'écart et alertes, rentabilité par produit, par client et par section analytique.",
    "church_discipline": "Discipline de l'église : comité, dossiers confidentiels, audition, récusation, décision, appel et plan de restauration.",
    "church_evangelism": "Évangélisation : campagnes, zones, équipes, sorties et personnes rencontrées, qui deviennent des visiteurs de l'église.",
    "church_sunday_school": "École du dimanche : classes par âge, moniteurs, enfants et alertes de santé, personnes autorisées à venir les chercher, leçons, arrivées et départs sécurisés.",
    "church_volunteers": "Bénévoles de l'église : postes, qualifications, indisponibilités, planning de service par culte, confirmations et échanges.",
    "correspondence_routing": "Associe un type de courrier (par exemple « Recrutement ») à un circuit de l'application Workflows, d'étape en étape et de bureau en bureau.",
    "forms_contacts": "Rattache chaque réponse de formulaire au contact correspondant et crée ce contact s'il n'existe pas, seulement avec le consentement de la personne si vous le demandez.",
    "forms_workflows": "Démarre un circuit de l'application Workflows à chaque réponse d'un formulaire, avec les réponses comme données.",
    "internal_audit_analytics": "Tests automatiques sur les écritures comptables d'une période : doublons, paiements fractionnés, écritures hors période ou de week-end, montants ronds, loi de Benford…",
    "member_cards": "Cartes de membre avec un seul moteur pour l'Église, les Associations, les Adhésions et le personnel enregistré dans les Contacts.",
    "sales_retail": "Commerce de détail : conditionnements (unité, paquet, carton) avec leur prix, ventes à crédit plafonnées par client, précommandes avec acompte et retours aux fournisseurs.",
    "treasury_accounting_link": "Passe automatiquement l'écriture comptable de chaque mouvement de trésorerie, dans le journal de banque ou de caisse.",
    "website_appointments": "Bloc de prise de rendez-vous : le visiteur choisit un service, un prestataire et un jour, puis réserve un créneau libre.",
    "website_cinema": "Programme et réservation de places de cinéma : séances à venir, choix des sièges, et libération des places non payées à temps.",
    "website_crm": "Crée une piste dans le CRM à partir des formulaires du site, notée, attribuée et contrôlée contre les doublons.",
    "website_events": "Affiche les événements à venir et leur calendrier, et vend les billets en ligne dans la limite des places.",
    "website_forms": "Affiche dans une page du site un formulaire publié de l'application Formulaires.",
    "website_gym": "Planning des cours collectifs et réservation par les membres, avec liste d'attente quand le cours est complet.",
    "website_helpdesk": "Formulaire d'assistance : le visiteur décrit son problème, un ticket est ouvert et son numéro lui est donné.",
    "website_hotel": "Réservation de chambres en ligne : dates, nombre de personnes, chambres libres et prix du séjour.",
    "website_jobs": "Affiche les offres d'emploi publiées et ouvre la page de candidature.",
    "website_library": "Catalogue public de la bibliothèque : recherche, notices, nouveautés, exemplaires disponibles et cotes.",
    "website_marketing": "Inscription à une lettre d'information, avec consentement obligatoire et daté.",
    "website_memberships": "Adhésion en ligne : catégories avec leur cotisation et inscription du visiteur.",
    "website_payments": "Paiement en ligne par mobile money : commandes, dons et paiements libres.",
    "website_portal": "Entrée de l'espace client : connexion par un code reçu par e-mail ou SMS, puis commandes, réservations, rendez-vous, tickets et factures à payer.",
    "website_real_estate": "Annonces de l'agence immobilière, filtrées par type et par ville, avec demande de visite.",
    "website_rental": "Location de véhicules en ligne : dates, catégories disponibles, prix et réservation.",
    "website_restaurant": "Carte du restaurant avec commande en ligne, à emporter ou en livraison, et réservation de table.",
    "website_shop": "Boutique en ligne : catalogue, panier, commande avec retrait ou livraison, et suivi de la commande.",
    "website_trainings": "Sessions de formation à venir avec dates, lieu, prix et places restantes, et inscription en ligne.",
    "website_travel": "Forfaits de l'agence de voyage et demande de réservation, qui ouvre un dossier de voyage.",
}

DESCRIPTIONS.update({
    "archives_antivirus_clamav": "Analyse antivirus (ClamAV) de chaque fichier déposé dans l'Archivage, avant son enregistrement. Un fichier infecté est refusé avec le nom du virus.",
    "archives_storage_box": "Enregistre les fichiers de l'Archivage sur Box. Les identifiants de connexion sont chiffrés.",
    "archives_storage_dropbox": "Enregistre les fichiers de l'Archivage sur Dropbox. Les identifiants de connexion sont chiffrés.",
    "archives_storage_gdrive": "Enregistre les fichiers de l'Archivage sur Google Drive. Les identifiants de connexion sont chiffrés.",
    "archives_storage_onedrive": "Enregistre les fichiers de l'Archivage sur OneDrive. Les identifiants de connexion sont chiffrés.",
    "archives_storage_s3": "Enregistre les fichiers de l'Archivage sur Amazon S3 ou un service compatible (MinIO, Wasabi, Scaleway, OVHcloud…). Les identifiants de connexion sont chiffrés.",
    "archives_storage_smb": "Enregistre les fichiers sur un NAS (Synology, QNAP, TrueNAS…) ou un partage Windows, avec copies possibles sur plusieurs NAS. Les identifiants de connexion sont chiffrés.",
    "archives_storage_webdav": "Enregistre les fichiers de l'Archivage sur un serveur WebDAV. Les identifiants de connexion sont chiffrés.",
    "compliance_aml": "Règles de lutte contre le blanchiment et le financement du terrorisme : niveau d'identification du client, contrôle des noms et des opérations, alertes. Utilisé par le Transfert d'argent et la Microfinance.",
    "compliance_finance": "Règles prudentielles de la microfinance : classement des créances, provisions, taux effectif global, taux d'usure et ratios, à régler selon la réglementation en vigueur.",
    "historical_archives_ead": "Échange des notices des archives historiques aux normes du métier : entrepôt public OAI-PMH, fermé par défaut, et import de fichiers EAD 2002 après simulation.",
    "pack_cm": "Pack pays Cameroun : plan comptable SYSCOHADA révisé, franc CFA (XAF) et TVA à 19,25 %.",
    "pack_fr": "Pack pays France : plan comptable général (PCG) et euro.",
    "passenger_online_tickets": "Vente de billets de car en ligne : départs à venir avec les places libres, choix de la montée et de la descente, place tenue le temps du paiement, puis billet envoyé au voyageur.",
})

# Features of the applications whose specification has no « Fonctionnalité » table, from their business rules.
FEATURES: dict[str, list[str]] = {
    "appointments": [
        "Services réservables avec durée et prix", "Prestataires et disponibilités de la semaine",
        "Recherche des créneaux libres", "Contrôle des chevauchements et du délai minimal de réservation",
        "Confirmation, réalisation et annulation des rendez-vous"],
    "bakery": [
        "Recettes avec rendement et durée de conservation", "Calcul des ingrédients nécessaires à la production",
        "Ordres de production : sortie des ingrédients et entrée du produit fini en stock",
        "Lots avec date limite calculée", "Enregistrement des pertes et invendus avec leur motif",
        "Rapport du jour : produit, vendu, perdu et taux de perte"],
    "beauty_salon": [
        "Prestations réservables par l'application Rendez-vous", "Équipe avec taux de commission",
        "Forfaits prépayés de plusieurs séances, avec durée de validité", "Séance déduite du forfait du client",
        "Calcul des commissions par personne et par période"],
    "budgets": [
        "Lignes de dépenses et de recettes rattachées aux comptes", "Soumission, vote ou rejet par une autre personne",
        "Suivi du crédit, de l'engagé, du réalisé et du disponible", "Engagements avec contrôle du dépassement",
        "Virements de crédits entre lignes, soumis à approbation", "Budget modificatif",
        "Alerte quand une ligne atteint un seuil de consommation"],
    "car_dealer": [
        "Véhicules neufs et d'occasion par numéro de châssis", "Essais sur route avec contrôle du permis et des chevauchements",
        "Estimation et reprise d'un véhicule", "Réservation d'un véhicule en stock",
        "Financement : apport, reprise et mensualité calculée", "Livraison, facture et sortie du stock"],
    "catering": [
        "Devis par convive avec menus et matériel", "Contrôle de la disponibilité du matériel à la date de l'événement",
        "Facture d'acompte à l'acceptation, puis facture du solde", "Fiche de production par plat",
        "Livraison et retour du matériel, manquants facturés"],
    "cinema": [
        "Salles avec plan des sièges et rangs premium", "Films, pièces et concerts",
        "Séances sans chevauchement, temps de nettoyage compris", "Vente d'un siège une seule fois par séance",
        "Billets et confiserie encaissés à la caisse", "Taux de remplissage"],
    "collections": [
        "Balance âgée des créances clients", "Dossier de recouvrement par client",
        "Scénarios de relance par étapes : courriel, SMS, courrier, appel", "Promesses de paiement et échéanciers",
        "Litiges qui suspendent les relances", "Intérêts de retard et indemnité forfaitaire",
        "Passage au contentieux", "Délai moyen de paiement des clients"],
    "contracts": [
        "Types de contrats avec durée et préavis", "Signature avec numéro attribué", "Avenants sur la durée ou le montant",
        "Renouvellement manuel ou tacite", "Suivi de la consommation d'un contrat prépayé",
        "Résiliation avec motif", "Contrats arrivant à échéance"],
    "elearning": [
        "Cours publiés avec leçons", "Questionnaires corrigés automatiquement, avec nombre d'essais limité",
        "Devoirs à rendre, notés et commentés", "Contrôle des remises en retard", "Progression de chaque apprenant",
        "Fin du cours validée par les leçons et la note minimale"],
    "events": [
        "Événements avec lieu, dates et capacité", "Types de billets avec quota et période de vente",
        "Billets à code unique et contrôle à l'entrée", "Prestataires et leur coût",
        "Location de matériel selon le stock disponible", "Annulation avec avoirs sur les billets payés",
        "Résultat de l'événement"],
    "fixed_assets": [
        "Registre des biens avec numéro d'inventaire, lieu et responsable", "Biens à composants",
        "Amortissement linéaire ou dégressif", "Écritures d'amortissement dans la comptabilité",
        "Cession et mise au rebut avec calcul du résultat", "Réévaluation",
        "Inventaire physique : trouvé, abîmé ou manquant"],
    "fuel_station": [
        "Cuves avec niveau d'alerte", "Pompes et pistolets avec leur index", "Équipes : relevés d'ouverture et de clôture",
        "Calcul des litres vendus et du montant dû", "Écart de caisse par équipe", "Livraisons de carburant",
        "Jaugeage et alerte en cas d'écart anormal"],
    "funeral": [
        "Dossier du défunt et contact de la famille", "Prestations et fournitures au catalogue",
        "Cérémonies sans chevauchement dans vos lieux", "Contrats de prévoyance déduits de la facture",
        "Facturation à la famille et clôture après règlement"],
    "gym": [
        "Cartes d'accès", "Contrôle d'accès selon l'abonnement ou l'adhésion, avec journal", "Blocage des doubles entrées",
        "Coachs et cours collectifs", "Réservation avec liste d'attente automatique"],
    "hardware_store": [
        "Vente au sac, à la tonne, au mètre… avec conversion", "Prix dégressifs selon la quantité",
        "Comptes clients avec plafond de crédit", "Blocage du crédit en cas de factures en retard",
        "Remboursements imputés aux factures les plus anciennes"],
    "hotel": [
        "Types de chambres, capacité et tarifs", "Réservations sans surréservation",
        "Arrivée avec attribution d'une chambre propre", "Consommations ajoutées à la note du séjour",
        "Départ : facture des nuits, de la taxe de séjour et des extras", "Suivi du ménage par chambre"],
    "laundry": [
        "Tarifs par article et traitement, normal ou express", "Dépôt numéroté avec étiquette par article",
        "Date de retrait calculée", "Suivi dans l'atelier : reçu, lavage, repassage, prêt",
        "Retrait avec facture et acompte déduit", "Dépôts abandonnés", "Réclamations et dédommagements"],
    "leisure_park": [
        "Billets datés avec code unique, vendus à la caisse", "Contrôle des entrées avec journal",
        "Passes annuels par abonnement", "Attractions avec capacité et taille minimale",
        "File d'attente virtuelle avec créneau et temps d'attente estimé"],
    "memberships": [
        "Catégories de membres avec limites d'âge", "Numéro de carte et fiche de membre",
        "Cotisations par période", "Membres à jour ou en retard, avec délai de grâce"],
    "payments": [
        "Modes de paiement avec frais et limites", "Confirmation des paiements reçus et versés",
        "Un paiement pour un ou plusieurs documents", "Reçus numérotés en PDF",
        "Remboursement et annulation avec motif", "Plafond des paiements en espèces",
        "Lots de paiements confirmés ensemble", "Indicateurs du jour"],
    "pos": [
        "Caisses reliées à un entrepôt", "Ouverture avec fond de caisse", "Ticket avec plusieurs modes de paiement et rendu de monnaie",
        "Vente à crédit pour un client identifié", "Sortie de stock et facture automatiques",
        "Clôture avec comptage et écart justifié"],
    "projects": [
        "Équipe du projet avec rôles", "Jalons à venir, atteints ou manqués", "Tâches liées à l'application Tâches",
        "Budget, dépenses et écart", "Avancement et jalons en retard", "Clôture refusée s'il reste des tâches ouvertes"],
    "purchases": [
        "Commandes aux fournisseurs", "Prix et délais par fournisseur", "Réception totale ou partielle",
        "Entrée en stock au prix de la commande", "Suivi du reste à recevoir"],
    "repair_shop": [
        "Réception numérotée avec état et accessoires de l'appareil", "Diagnostic et devis",
        "Accord du client avant toute réparation", "Pièces prises dans le stock", "Garantie après réparation, reconnue au numéro de série",
        "Restitution avec facture ou frais de diagnostic"],
    "restaurant": [
        "Plan des salles et des tables", "Cartes et disponibilité des plats", "Commandes sur place ou à emporter",
        "Envoi en cuisine et écran de suivi", "Recettes qui sortent les ingrédients du stock",
        "Coût matière et marge par plat", "Encaissement au point de vente"],
    "sales": [
        "Devis, factures et avoirs", "Remises et taxes par ligne", "Règlements partiels ou complets",
        "Facture verrouillée après validation", "Avoir limité au montant de la facture", "Suivi du reste à payer"],
    "school": [
        "Années scolaires, niveaux, classes et matières", "Inscriptions dans la limite de la capacité",
        "Évaluations et notes", "Bulletins avec moyenne et rang", "Frais de scolarité facturés aux parents",
        "Présences et absences", "Passage en classe supérieure ou redoublement"],
    "shop": [
        "Déclinaisons par taille, couleur…", "Promotions avec dates et quantité minimale", "Points de fidélité",
        "Ventes à la caisse avec sortie de stock", "Alertes de réapprovisionnement"],
    "sports_club": [
        "Saisons et catégories d'âge", "Licences réservées aux membres à jour", "Équipes et joueurs par catégorie",
        "Calendrier des matchs", "Résultats et classement automatique"],
    "stock": [
        "Plusieurs entrepôts et transferts", "Lots avec date de péremption, vente des lots périmés bloquée",
        "Réceptions, sorties, retours et pertes tracés", "Coût moyen mis à jour à chaque entrée",
        "Seuils de réapprovisionnement avec alerte", "Inventaire physique et ajustements"],
    "subscriptions": [
        "Formules avec prix, durée et période d'essai", "Facture à chaque période", "Renouvellement automatique ou suspension",
        "Résiliation avec accès conservé jusqu'à la fin de la période payée"],
    "training_center": [
        "Catalogue de formations avec objectifs et prix", "Formateurs et sessions",
        "Inscriptions facturées, avec liste d'attente", "Démarrage selon le nombre minimal de participants",
        "Présences par jour", "Attestations selon la présence et la note"],
    "travel_agency": [
        "Dossiers clients et voyageurs", "Vols, hôtels, transferts, visas et assurances", "Forfaits types",
        "Marge par réservation, avec seuil minimal", "Facture au client et commande à chaque fournisseur",
        "Annulation avec avoir"],
    "university": [
        "Facultés, programmes et unités d'enseignement avec crédits", "Inscriptions administratives et pédagogiques",
        "Contrôle continu et examens", "Sessions normales et rattrapage", "Compensation et capitalisation des crédits",
        "Diplômes avec mention"],
    "visitors": [
        "Enregistrement de l'arrivée, du badge et du départ", "Hôte prévenu de l'arrivée", "Refus d'accès avec motif",
        "Liste imprimable des personnes présentes pour une évacuation", "Registre filtrable et export",
        "Effacement des données personnelles après la durée de conservation"],
    "wholesale": [
        "Listes de prix par client et par quantité", "Commerciaux avec commission", "Tournées : chargement du véhicule",
        "Ventes en tournée facturées", "Retour du reste au dépôt à la clôture", "Retours clients avec avoir et remise en stock"],
}

DESCRIPTIONS.update({
    "appointments_booking_page": "Page publique de prise de rendez-vous : le client choisit le service, le prestataire, le jour et un créneau libre. Le rendez-vous est confirmé au paiement, ou tout de suite si le service est gratuit ; non payé sous 30 minutes, il est annulé et le créneau redevient libre.",
    "appointments_sms": "Messages SMS ou WhatsApp des rendez-vous : confirmation à la réservation, rappel (la veille par défaut) et avis d'annulation.",
    "events_online_tickets": "Billetterie publique des événements : types de billets en vente, places restantes et paiement par mobile money. Les billets sont émis et envoyés une fois le paiement confirmé.",
    "historical_archives_portal": "Portail public de recherche dans les archives historiques et espace lecteur : comptes, demandes, pages, actualités et mises en avant. Il est fermé par défaut et s'ouvre entité par entité.",
    "hr_org_chart": "Organigramme de l'entité dessiné à partir des unités, des postes et de leurs titulaires, avec les intérims et les postes vacants signalés.",
    "ohs_maintenance": "Relie la sécurité au travail à la Maintenance : un danger sur un équipement crée un ordre de travail correctif, un incident crée un ordre urgent.",
    "projects_portfolio": "Portefeuilles et programmes de projets, avec la santé de chaque projet (vert, orange, rouge) et ses raisons : délais, jalons, budget et risques.",
    "projects_raid": "Registre des risques et des problèmes de chaque projet : probabilité, impact, responsable, plan de traitement et échéance. Les risques critiques sont signalés.",
    "subscriptions_dunning": "Relance des factures d'abonnement impayées par e-mail ou SMS, puis suspension de l'abonnement. Le paiement le réactive.",
    "tasks_recurring": "Tâches répétées tous les jours, semaines ou mois, assignées à la même personne. Par défaut, une nouvelle tâche attend que la précédente soit terminée.",
    "treasury_bank_feeds": "Relevés bancaires reçus automatiquement ou importés au format CAMT.053, puis rapprochés dans la Trésorerie sans doublon.",
    "payroll_payslip_email": "Envoi des bulletins de paie par e-mail après la clôture, en PDF protégé par un mot de passe propre à chaque salarié.",
})
