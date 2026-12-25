# 63 Location de véhicules — Référentiel métier, normes et sous-domaines

## 1. Normes et références

| Référence | Élément | Couverture | Champ, fonction ou exclusion |
|---|---|---|---|
| ACRISS (codes SIPP à 4 lettres) | Catégorie, type, transmission, carburant/clim | Oui | `Category.acriss` (texte libre contrôlé par l'administrateur) |
| ISO 3779 (VIN) | Identifiant du véhicule | Oui | `FleetVehicle.vin` |
| Code de la route (pays) | Permis valide, âge minimal | Oui | RG02, `Category.min_driver_age` |
| Pratique de la profession | Ancienneté du permis | Paramétrable | P06, `Category.min_licence_years`, RG11 |
| Assurance obligatoire et contrôle technique | Validité jusqu'au retour | Paramétrable | `VehicleDocument`, P07, RG12 |
| Pratique de la profession | Franchise et rachat de franchise (CDW/SCDW) | Oui | `Category.excess`, `Extra.excess_after`, RG14, P11 |
| Pratique de la profession | Caution | Oui | `Deposit`, RG13, P08, P09 |
| Code de la route | Contravention : désignation du conducteur ou refacturation | Oui | `TrafficFine`, RG16, P10 |
| Données personnelles (125) | Conducteurs : identité, permis, pièce d'identité | Oui | `Driver` (champs sensibles dans 06) |

## 2. Logiciels de référence

| Fonction | Logiciels de location du marché | Omni 63 v0.2 |
|---|---|---|
| Planning de flotte par catégorie | Oui | Retenu (RG01, R04) |
| Tarifs par saison et par durée | Oui | Retenu (`Season`, `DurationBand`) |
| Options, assurances, rachat de franchise | Oui | Retenu (`Extra`) |
| Aller simple entre agences | Oui | Retenu (`BranchRoute`) |
| État des lieux signé, photos | Oui | Retenu (signature) ; photos via les pièces jointes du socle |
| Dommages et barème | Oui | Retenu (`DamageType`, `Damage`) |
| Caution | Oui | Retenu |
| Contraventions | Variable | Retenu |
| Transferts et convoyage | Oui | Retenu (`Transfer`) |
| Entretien et immobilisations | Souvent externe | Retenu, relié au garage 49 |
| Revenue management | Grands loueurs | Écarté (hors périmètre) |

## 3. Glossaire

| Terme | Nom technique |
|---|---|
| Agence | `Branch` |
| Aller simple autorisé | `BranchRoute` |
| Catégorie (code ACRISS) | `Category` |
| Saison | `Season` |
| Dégressivité | `DurationBand` |
| Option, assurance | `Extra` |
| Barème des dommages | `DamageType` |
| Véhicule de flotte | `FleetVehicle` |
| Document du véhicule (assurance, CT, carte grise) | `VehicleDocument` |
| Conducteur | `Driver` |
| Réservation | `Reservation` |
| Contrat de location | `Agreement` |
| Conducteur additionnel | `AdditionalDriver` |
| Option vendue | `RentalExtra` |
| Prolongation | `Extension` |
| État des lieux | `Inspection` |
| Dommage | `Damage` |
| Caution | `Deposit` |
| Contravention | `TrafficFine` |
| Transfert (convoyage) | `Transfer` |
| Immobilisation | `Downtime` |
| Sinistre | `Incident` |

## 4. Liste de profondeur

| # | Dimension | Couverture |
|---|---|---|
| D01 | Référentiels | Agences, allers simples, catégories, saisons, dégressivité, options, barème des dommages |
| D02 | Types configurables | Catégorie (tarif, franchise, caution, conditions du conducteur) ; option (tarification, plafond, franchise) |
| D03 | Métadonnées | Exclu : champs personnalisés via Omni Studio (81) |
| D04 | Entrée | Réservation (comptoir, téléphone, partenaire, en ligne via add-on) ; contrat direct |
| D05 | Vie | Confirmation, conversion, prolongation, conducteurs additionnels |
| D06 | Physique | Véhicules par agence, transferts, kilométrage, carburant |
| D07 | Numérique | Pièces jointes du socle (photos des états des lieux, PV) |
| D08 | Mouvements | Départ et retour, transferts, immobilisations |
| D09 | Opérations de masse | Actions groupées du socle sur les listes |
| D10 | Sortie | Retour facturé, caution restituée ou retenue, véhicule réformé |
| D11 | Conformité | Permis, âge, ancienneté, assurance, CT, franchise, contraventions, données personnelles |
| D12 | Organisation | Cloisonnement par entité ; agences |
| D13 | Collaboration | Commentaires et historique du socle |
| D14 | Interopérabilité | API REST, événements, interface du garage |
| D15 | Publication | Add-on `rental_online` |
| D16 | Recherche et IA | Recherche du socle |
| D17 | Pilotage | 11 indicateurs, R01–R04 |
| D18 | Exploitation | Valeurs par défaut idempotentes, tâche `vehicle_rental_daily`, migration de reprise |

## 5. Sous-domaines

| SD | Sous-domaine | Objets | Fonctions clés |
|---|---|---|---|
| SD01 | Réseau et tarifs | Branch, BranchRoute, Category, Season, DurationBand, Extra, DamageType | Devis (F04), RG08–RG10 |
| SD02 | Flotte | FleetVehicle, VehicleDocument, Transfer, Downtime | Disponibilité RG01, documents RG12, transferts RG17, immobilisations RG18 |
| SD03 | Conducteurs | Driver | RG02, RG11, liste de refus |
| SD04 | Réservations et contrats | Reservation, Agreement, AdditionalDriver, RentalExtra, Extension | Confirmation, conversion, départ, retour, prolongation RG15 |
| SD05 | Départ, retour, dommages, caution | Inspection, Damage, Deposit | RG03–RG06, RG13, RG14 |
| SD06 | Après location | TrafficFine, Incident | RG16, sinistres |

## 6. Test de profondeur

- [x] D01–D18 couvertes ou exclues avec raison.
- [x] Chaque sous-domaine a un référentiel ou paramètre, un cycle de vie, un rapport ou un export.
- [x] Matrice de conformité sans élément sans décision.
- [x] 22 classes (5 en v0.1).
