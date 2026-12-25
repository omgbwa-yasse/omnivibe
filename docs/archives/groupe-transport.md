# Groupe Transport et logistique — approfondissement de 49, 63, 64, 65, 92, 93

Statut : **cadrage validé** le 22/12/2026 ; 49 Garage v0.2 (24 classes), 63 Location v0.2 (22), 64 Voyageurs v0.2 (22), 65 Transit v0.2 (24), 92 Entrepôt v0.2 (23), 93 Coursier v0.2 (17) livrés ; tests en cours.

État de départ : les six modules existent en v0.1 sur le kit vertical (`omni/vertical.py`, écrans génériques `/apps`), avec 3 à 9 classes, 5 à 7 tests et une documentation partielle (01, 05, 06, api). Ils sont activés et ont une démo (`seed_transport_demo`). Le skill les classe comme **sommaires** : il faut les porter au niveau d'un domaine complet (20 à 60 classes, référentiels, paramètres, documentation 01b → 07, recette).

Méthode : celle de la microfinance v0.2.0. Chaque module garde son nom, ses données et ses URL. Une migration 0002 complète la v0.1 et reprend ses données ; aucune donnée n'est perdue.

Ordre proposé : **49 Garage → 63 Location → 64 Voyageurs → 65 Transit → 92 Entrepôt → 93 Coursier**. Le garage d'abord, parce que la location et le transport de voyageurs lui envoient leurs véhicules en entretien.

## 1. Cadrage

| # | | 49 Garage (`garage`) | 63 Location de véhicules (`vehicle_rental`) | 64 Transport de voyageurs (`passenger_transport`) |
|---|---|---|---|---|
| 1 | Type | Vertical | Vertical | Vertical |
| 2 | Problème | Atelier sans suivi : devis oubliés, pièces non facturées, garanties perdues | Véhicules indisponibles sans raison connue, dommages non refacturés, cautions mal suivies | Surréservation, caisses d'agence non rapprochées, colis égarés |
| 3 | Objectifs | 100 % des pièces sorties facturées ; taux d'occupation des ponts suivi ; aucune promesse dépassée sans alerte | Taux d'utilisation par catégorie ; dommages refacturés sous 48 h ; cautions restituées ou retenues avec motif | Aucune place vendue deux fois ; manifeste complet avant départ ; écart de caisse par agence et par jour |
| 4 | Utilisateurs | Réceptionnaire, chef d'atelier, mécaniciens, magasinier, caissier, client (devis à accepter) | Agent de comptoir, gestionnaire de flotte, convoyeur, client | Guichetier, chef d'agence, chauffeur, contrôleur, agent colis, voyageur |
| 5 | Requiert | 9 Contacts, 17 Ventes, 19 Stock | 9 Contacts, 17 Ventes, 21 Contrats | 9 Contacts, 17 Ventes, 20 Caisse |
| 6 | Add-ons | `garage_insurance` (expertise et franchise), `garage_appointments` (via 11) | `rental_online` (réservation publique), `rental_gps` (via 36 Flotte) | `passenger_online` (vente en ligne et billet électronique), `passenger_fleet` (entretien via 49) |
| 7 | Contraintes | VIN ISO 3779 ; devis obligatoire au-delà d'un seuil ; garantie des pièces et de la main-d'œuvre | Âge et ancienneté du permis ; assurance en cours de validité ; contravention refacturée avec preuve | Liste des passagers exigée au départ (contrôle routier) ; poids des bagages et colis ; tarifs homologués selon le pays (paramètre) |
| 8 | MVP | Réception (check-in photo, kilométrage, carburant, dommages) ; devis versionné et accepté (signature) ; ordre de réparation par opérations (temps barème, temps passé par mécanicien) ; ponts et planning ; réservation et sortie de pièces ; sous-traitance ; contrôle qualité avant livraison ; facture et garantie ; rappel d'entretien (km et date) ; véhicules de courtoisie | Catégories et grilles tarifaires (saison, durée, kilométrage, options, assurances) ; réservation, contrat, départ et retour avec états des lieux photo ; dommages et franchise ; caution (blocage et restitution) ; carburant et kilomètres supplémentaires ; contraventions ; transferts entre agences ; immobilisations (entretien, sinistre) | Réseau (gares, lignes, arrêts, horaires-type) ; tarifs par tronçon et classe ; plan des places par car ; vente au guichet avec choix de la place ; billet nominatif et code-barres ; embarquement par scan ; manifeste ; bagages en soute ; colis avec code de retrait ; caisse d'agence et versement ; chauffeurs et temps de conduite |
| 8b | Hors MVP | Diagnostic OBD, carrosserie avec expertise assurance (add-on) | Réservation en ligne, GPS | Vente en ligne, yield management |
| 9 | Volumes | 10 à 80 OR par jour et par atelier | 20 à 500 véhicules par agence | 50 à 2 000 billets par jour et par agence |

| # | | 65 Transit / logistique (`freight_forwarding`) | 92 Entrepôt pour tiers (`warehousing`) | 93 Coursier (`courier`) |
|---|---|---|---|---|
| 1 | Type | Vertical | Vertical | Vertical |
| 2 | Problème | Surestaries subies faute de suivi ; débours non refacturés ; client sans visibilité | Écarts de stock client, emplacements perdus, facturation du stockage approximative | Courses non affectées, espèces des livraisons non reversées, preuve de livraison absente |
| 3 | Objectifs | Aucun conteneur en surestarie sans alerte ; 100 % des débours refacturés ; marge par dossier | Exactitude d'inventaire ≥ 99,5 % ; facturation mensuelle automatique ; FEFO respecté | Délai d'affectation et de livraison mesurés ; espèces reversées le jour même ; preuve photo ou signature |
| 4 | Utilisateurs | Déclarant, chef de dossier, comptable, client (suivi) | Réceptionnaire, cariste, préparateur, client déposant (portail) | Dispatcher, livreur, client expéditeur, destinataire |
| 5 | Requiert | 9 Contacts, 17 Ventes | 9 Contacts, 17 Ventes | 9 Contacts, 17 Ventes |
| 6 | Add-ons | `freight_customs_edi` (échange avec le système douanier national), `freight_tracking_api` | `wms_portal` (portail client), `wms_barcode` | `courier_app` (application livreur hors ligne), `courier_api` (marchands) |
| 7 | Contraintes | Incoterms 2020 ; SH (Système harmonisé) ; régimes douaniers ; ISO 6346 (conteneurs) ; franchises de surestaries et magasinage par compagnie et terminal | GS1 (GTIN, SSCC) ; FEFO / FIFO ; responsabilité du dépositaire | Contre-remboursement : plafond d'espèces par livreur ; données personnelles du destinataire (125) |
| 8 | MVP | Dossier import / export / transit par mode (maritime, aérien, routier) ; documents (BL, LTA, CMR, facture, certificat d'origine) avec liste obligatoire par régime ; conteneurs et franchises (surestaries, magasinage, détention) calculées ; déclaration et liquidation des droits ; débours et prestations ; cotation et devis ; suivi visible du client ; facture et marge | Contrats et grilles (stockage par palette ou m², manutention, préparation) ; emplacements hiérarchiques (zone, allée, rack, niveau) ; ASN (avis d'arrivée) ; réception avec contrôle et étiquette SSCC ; rangement guidé ; commandes avec réservation FEFO ; préparation par vagues ; expédition ; inventaires tournants ; facturation mensuelle | Zones et grilles (distance, poids, urgence) ; commande avec plusieurs arrêts ; affectation (manuelle ou au plus proche disponible) ; statuts horodatés ; preuve de livraison ; contre-remboursement et remise des espèces ; tournées ; rémunération des livreurs ; incidents et retours |
| 8b | Hors MVP | EDI douane (add-on), groupage LCL avancé | Portail client, transport aval | Optimisation de tournées, application native |
| 9 | Volumes | 20 à 500 dossiers ouverts | 1 000 à 50 000 emplacements | 100 à 5 000 courses par jour |

## 2. Profondeur visée (classes)

| Module | v0.1 | Cible | Sous-domaines ajoutés |
|---|---|---|---|
| 49 Garage | 3 | ≈ 22 | réception et état des lieux, devis versionné, opérations et barèmes de temps, ponts et planning, pointage des mécaniciens, sous-traitance, contrôle qualité, garanties, rappels d'entretien, véhicules de courtoisie, campagnes de rappel constructeur |
| 63 Location | 5 | ≈ 22 | agences et transferts, saisons et grilles, options et assurances, cautions, dommages et franchise, contraventions, carburant et km, immobilisations, conducteurs additionnels |
| 64 Voyageurs | 8 | ≈ 24 | horaires-type et calendrier, classes et plans de places, réservation de place, bagages, chauffeurs et temps de conduite, caisses d'agence et versements, réclamations, colis (statuts, entrepôt d'agence) |
| 65 Transit | 6 | ≈ 24 | modes et Incoterms, documents requis par régime, franchises par compagnie et terminal, cotation, liquidation des droits, débours avec pièces, sous-traitants (manutention, transport), alertes de surestaries |
| 92 Entrepôt | 9 | ≈ 24 | zones et types d'emplacement, ASN, contrôle qualité et litiges, SSCC, rangement guidé, vagues de préparation, colisage, inventaires tournants, grille de facturation et relevé mensuel |
| 93 Coursier | 3 | ≈ 18 | zones et grilles, arrêts multiples, preuve de livraison, remises d'espèces, tournées, rémunération, incidents et retours, marchands (comptes clients) |

## 3. Interfaces publiques (entre modules)

- **49 Garage** expose `open_repair_order(vehicle_ref, complaint, source)`. 63 et 64 l'appellent pour mettre un véhicule en entretien, et 49 émet `garage.order_delivered` pour le leur rendre.
- **63 et 64** émettent `vehicle.unavailable` / `vehicle.available`. Rien d'autre ne lie leurs flottes.
- **92 Entrepôt** reste distinct de 19 Stock : le stock d'un client tiers n'est pas celui de l'entité. Lien unique : la facture via 17.
- **93 Coursier** reste distinct de 36 Flotte (tournées de l'entité) ; il peut recevoir des colis de 64 (`parcel.handed_to_courier`).

## 4. Normes et références (extrait ; matrice complète dans chaque `01b-referentiel.md`)

| Référence | Module | Décision |
|---|---|---|
| ISO 3779 (VIN) | 49, 63 | Clé de contrôle vérifiée (déjà en v0.1) |
| ISO 6346 (conteneurs) | 65 | Chiffre de contrôle vérifié (déjà en v0.1) |
| Incoterms 2020 | 65 | Liste de valeurs livrée ; détermine qui paie le fret et l'assurance |
| Système harmonisé (SH) | 65 | Code à 6 chiffres + extension nationale, taux par pack pays |
| GS1 GTIN / SSCC | 92 | Clé de contrôle des GTIN et SSCC ; étiquettes SSCC en PDF |
| Règlementation des temps de conduite | 64 | Durées maximales en paramètres (valeurs du pays à confirmer) |

## 5. Points à confirmer (VERIFY, sans blocage du développement)

- Temps de conduite maximum et repos des chauffeurs de car au Cameroun : paramètres livrés avec une valeur prudente (4 h 30 sans pause, 9 h par jour) à faire confirmer.
- Franchises de surestaries et de magasinage au port de Douala : livrées comme exemples modifiables par compagnie et terminal, sans valeur légale.
- Plafond d'espèces détenues par un livreur (93) : paramètre, 100 000 XAF par défaut.

## 6. Livrables par module

Référentiel `01b`, spécification `02`, configuration `03`, activités `04`, états `05`, classes `06`, traçabilité `07`, `administration.md`, `utilisateur.md`, `recette/`, README, CHANGELOG ; migration 0002 avec reprise des données v0.1 ; tests (cible 20 à 30 par module, services ≥ 90 %) ; écrans `/apps` regroupés par sous-domaine ; démo `seed_transport_demo` mise à jour.
