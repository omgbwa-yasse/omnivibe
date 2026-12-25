# 63 Location de véhicules — Spécification fonctionnelle (v0.2)

## 1. Arbre des fonctionnalités

| Code | Fonctionnalité | MoSCoW | Cible |
|---|---|---|---|
| F01 | Agences et allers simples | Doit | v0.2 |
| F02 | Catégories, saisons, dégressivité | Doit | v0.1 / v0.2 |
| F03 | Options et assurances (rachat de franchise) | Doit | v0.2 |
| F04 | Devis de location | Doit | v0.2 |
| F05 | Conducteurs et liste de refus | Doit | v0.2 |
| F06 | Réservation, confirmation, non-présentation | Doit | v0.1 |
| F07 | Contrat (conversion ou direct), conducteurs additionnels | Doit | v0.1 / v0.2 |
| F08 | Départ : état des lieux signé, documents, caution | Doit | v0.1 / v0.2 |
| F09 | Retour : prix final, dommages, facture | Doit | v0.1 / v0.2 |
| F10 | Prolongation | Doit | v0.2 |
| F11 | Dommages (barème, refacturation dans la franchise, renonciation, réparation) | Doit | v0.2 |
| F12 | Caution : restitution, retenue, restitution automatique | Doit | v0.2 |
| F13 | Contraventions | Doit | v0.2 |
| F14 | Transferts entre agences | Devrait | v0.2 |
| F15 | Immobilisations et lien avec le garage (49) | Doit | v0.2 |
| F16 | Sinistres | Devrait | v0.2 |
| F17 | Documents des véhicules | Doit | v0.2 |
| F18 | Pilotage : indicateurs, R01–R04, tâche quotidienne | Doit | v0.2 |
| F19 | Réservation en ligne | Pourrait | Add-on `rental_online` |
| F20 | Télématique | Pourrait | Add-on `rental_gps` |

## 2. Grille des fonctionnalités standard (objets principaux)

| # | Réservation | Contrat | Véhicule | Dommage / caution / contravention |
|---|---|---|---|---|
| S01 Création | Client, catégorie, dates ; véhicule facultatif | Conversion ou direct | Plaque, catégorie | Dommage : manuel ou au retour ; caution : au départ ; contravention : saisie |
| S02 Modification | Tant qu'en attente | Brouillon seulement ; puis actions | Champs descriptifs | Selon l'état |
| S04/S05 Archivage | Archivage ; jamais supprimé après usage (T6) | idem | Réforme | idem |
| S06 Numérotation | P01 | P02 | — | — |
| S07 Listes | Filtres état, client, véhicule, agence | idem | état, catégorie, agence | état |
| S12 Export | Socle | Socle | Socle | Socle |
| S13 Pièces jointes | Socle | Photos, permis | Documents | PV, photos |
| S15 Historique | Journal d'audit à chaque transition | idem | idem | idem |
| S17 Notifications | N01 | N02, N03 | N04, N06 | N05 |
| S21 Validation | Confirmation | Départ, retour | — | Décision tracée |
| S22 Multi-entité | Cloisonné | Cloisonné | Cloisonné | Cloisonné |
| S26 Tâches planifiées | Expiration (P15) | Retards (P17) | Entretien dû | Restitution des cautions (P08) |
| S27 API / événements | Oui | Oui | Oui | Oui |
| S29 Données personnelles | — | Conducteur | — | — |
| S35 Mouvements tracés | — | Départ / retour | Transferts, immobilisations | — |
| S37 Garde-fou | Archive, pas de suppression | idem | idem | idem |

## 3. Fiches

### F04 — Devis de location
**Acteurs** : agent de comptoir. **Déroulement** : catégorie, dates, options, agences → `services.quote` renvoie jours, location, options, frais d'aller simple, total, caution, franchise. **Règles** : RG03, RG08, RG09, RG10.
**Critères** : étant donné une haute saison à 120 % sur les 2 premiers jours, quand on loue 3 jours une catégorie à 25 000, alors la location vaut 85 000. Étant donné 7 jours, alors −10 % (dégressivité livrée).

### F06 — Réserver et confirmer
**Déroulement** : la réservation est créée « En attente » ; la confirmation affecte un véhicule libre de la catégorie, ceux de l'agence de départ d'abord, et vérifie le conducteur s'il est connu. Sans confirmation dans le délai P15, la tâche quotidienne l'annule. **Règles** : RG01, RG11. **Événement** : `vehicle_rental.reservation.confirmed`.
**Critères** : étant donné un véhicule réservé, quand une seconde réservation chevauche, alors refus RG01. Étant donné une immobilisation ouverte, alors le véhicule n'est pas proposé.

### F07 — Contrat
**Déroulement** : « Convertir » crée le contrat avec le conducteur (fiche existante ou créée à partir du permis saisi) et les options de la réservation. Conducteurs additionnels : mêmes contrôles. **Règles** : RG01, RG02, RG10, RG11.

### F08 — Départ
**Déroulement** : état des lieux de départ, signature du client, « Ouvrir ». Contrôles : signé (RG05), véhicule disponible et dans l'agence de départ (RG17), assurance et contrôle technique valides jusqu'au retour (RG12, P07), entretien non dû si P14. Fixe le tarif du jour, la franchise (abaissée par un rachat de franchise) et enregistre la caution (P09). **Événement** : `vehicle_rental.agreement.opened`.

### F09 — Retour
**Déroulement** : état des lieux de retour (dommages nouveaux avec coût), « Retour ». Prix : jours (RG03, tolérance P04), location (RG08), options (RG09), aller simple (RG10), km supplémentaires (RG04), carburant (RG06, P03), dommages plafonnés par la franchise (RG14, P11). Facture postée (17). Dommages enregistrés. Véhicule disponible dans l'agence de retour. Caution à restituer dans P08 jours.
**Critères** : départ 10 000 km plein, retour 3 j + 1 h, 10 700 km, 6/8, rétroviseur 20 000 → 3 jours, 75 000 + 47 000.

### F10 — Prolonger
**Règles** : RG15 (date ultérieure, véhicule libre, permis valide, durée totale ≤ P12). Trace dans `Extension`.

### F11 — Dommages
« Facturer » dans la limite de la franchise restante ; « Renoncer » avec motif ; « Réparer » ouvre une immobilisation et un OR au garage. **Événement** : `vehicle_rental.damage.charged`.

### F12 — Caution
« Restituer » : contrat clos, aucun dommage à décider ni contravention reçue (RG13). « Retenir » : montant ≤ caution, motif obligatoire. Restitution automatique par la tâche quotidienne à l'échéance P08 si rien n'est en suspens. **Événement** : `vehicle_rental.deposit.released`.

### F13 — Contraventions
La contravention est rattachée au contrat en cours à l'heure de l'infraction (RG16). « Refacturer » : facture = amende (hors taxe) + frais de gestion P10 ; « Désigner » le conducteur ; « Payée par l'entreprise » ; « Contester ». Sans contrat à l'heure de l'infraction, la refacturation est refusée.

### F14 — Transferts
« Départ » (véhicule disponible, dans l'agence d'origine) → « En transfert » ; « Arrivée » avec kilométrage → agence de destination. **Règle** : RG17.

### F15 — Immobilisations et garage
Transition « maintenance » ou « Réparer » un dommage → `Downtime` ; si 49 est installé et P16 vrai, `garage.open_repair_order` crée l'OR (source interne, référence `vehicle_rental.downtime:<id>`). À la livraison de l'OR (`garage.order.delivered`), l'immobilisation se ferme et le véhicule redevient disponible. Clôture manuelle aussi possible (kilométrage ; prochain entretien recalculé avec P13). **Événements** : `vehicle_rental.vehicle.unavailable`, `vehicle_rental.vehicle.available`.

### F16 — Sinistres
Déclaration (rattachée au contrat en cours), transmission à l'assureur (numéro de sinistre ; PV obligatoire pour accident et vol), clôture avec montant indemnisé.

## 4. Règles de gestion

| Code | Règle | Paramètre | F |
|---|---|---|---|
| RG01 | Pas de chevauchement réservation / contrat / immobilisation sur un véhicule | — | F06, F07 |
| RG02 | Permis valide jusqu'au retour ; âge minimal de la catégorie | — | F05, F07 |
| RG03 | Jours = ⌈(durée − tolérance) / 24 h⌉, au moins 1 | P04 | F04, F09 |
| RG04 | Km supplémentaires au-delà de km/jour × jours ; compteur au retour ≥ départ | — | F09 |
| RG05 | Départ seulement avec un état des lieux signé ; état des lieux signé non modifiable | — | F08 |
| RG06 | Carburant manquant facturé par huitième | P03 | F09 |
| RG08 | Tarif du jour × coefficient de saison ; remise de la plus longue tranche atteinte | — | F02, F04 |
| RG09 | Option par jour (plafonnée) ou par location ; stock d'unités respecté | — | F03 |
| RG10 | Aller simple seulement sur un trajet autorisé ; frais facturés | — | F01 |
| RG11 | Conducteur non refusé ; ancienneté du permis ≥ catégorie ou P06 | P06 | F05 |
| RG12 | Assurance et contrôle technique valides jusqu'au retour | P07 | F08, F17 |
| RG13 | Caution : restitution si rien en suspens ; retenue motivée ≤ montant | P08, P09 | F12 |
| RG14 | Dommages refacturés dans la limite de la franchise (abaissée par l'assurance) | P11 | F09, F11 |
| RG15 | Prolongation : plus tard, véhicule libre, permis valide, durée ≤ P12 | P12 | F10 |
| RG16 | Contravention rattachée au contrat à l'heure de l'infraction ; refacturation + frais | P10 | F13 |
| RG17 | Départ et transfert depuis l'agence où se trouve le véhicule | — | F08, F14 |
| RG18 | Immobilisation : véhicule non loué ; OR au garage ; retour à la livraison ; sinistre : PV et n° assureur | P16 | F15, F16 |
| RG19 | Entretien dû au-delà du kilométrage prévu (alerte ; blocage si P14) | P13, P14 | F15 |
| RG20 | Réservation non confirmée annulée après P15 heures | P15 | F06 |
| RG21 | Retour en retard signalé chaque jour après P17 heures | P17 | F18 |

## 5. Notifications

| Code | Événement | Destinataires | Canal |
|---|---|---|---|
| N01 | `vehicle_rental.reservation.confirmed` | Client, agence | E-mail / SMS (module 15) |
| N02 | `vehicle_rental.agreement.overdue` | Chef d'agence | In-app, quotidien |
| N03 | `vehicle_rental.agreement.returned` | Client (facture) | E-mail |
| N04 | `vehicle_rental.service.due` | Gestionnaire de flotte | In-app |
| N05 | `vehicle_rental.fine.recharged`, `vehicle_rental.damage.charged` | Client | E-mail |
| N06 | `vehicle_rental.vehicle.unavailable` / `available` | Chef d'agence | In-app |

## 6. Rapports

| Code | Rapport | Fonction |
|---|---|---|
| R01 | Taux d'utilisation | `services.utilisation` |
| R02 | Chiffre par catégorie, par jour loué | `services.revenue` |
| R03 | Taux de refacturation des dommages | `services.damage_recovery` |
| R04 | Disponibilité du jour par catégorie | `services.availability` |

## 7. Droits par défaut

| Action | Agent | Chef d'agence | Gestionnaire de flotte | Administrateur |
|---|---|---|---|---|
| Réservations, contrats, états des lieux | ✓ | ✓ | — | ✓ |
| Refuser un conducteur (`refuse_driver`) | — | ✓ | — | ✓ |
| Cautions (`manage_deposit`) | — | ✓ | — | ✓ |
| Dommages (`manage_damage`) | — | ✓ | ✓ | ✓ |
| Flotte, transferts, immobilisations | — | ✓ | ✓ | ✓ |
| Contraventions, sinistres | — | ✓ | ✓ | ✓ |
| Configuration | — | — | — | ✓ |
