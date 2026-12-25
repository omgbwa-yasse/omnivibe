# 64 Transport de voyageurs — Référentiel métier

## 1. Normes et références

| Référence | Élément | Couverture | Champ, fonction ou exclusion |
|---|---|---|---|
| Réglementation du transport routier (pays) | Liste des passagers et de l'équipage à bord | Oui | `services.manifest` (R01) |
| Réglementation (pays) | Tarifs homologués | Oui | `Fare.approved_ref` |
| Temps de conduite et de repos | Conduite journalière et continue | Paramétrable | P13, P14, `TripCrew`, RG10, R05 |
| Permis de conduire | Catégorie D (transport de personnes) | Paramétrable | P15, `CrewMember.licence_category` |
| Assurance et contrôle technique | Validité au départ | Paramétrable | `BusDocument`, P25, RG12 |
| Identité du voyageur | Pièce d'identité | Paramétrable | P10, RG09 |
| Données personnelles (125) | Voyageurs, destinataires de colis | Oui | Champs sensibles dans 06 |

## 2. Logiciels de référence

| Fonction | Logiciels de billetterie d'autocars | Omni 64 v0.2 |
|---|---|---|
| Vente par segment et choix de la place | Oui | Retenu (RG01) |
| Réservation téléphonique temporaire | Oui | Retenu (`SeatHold`, RG13) |
| Tarifs réduits | Oui | Retenu (`PassengerType`) |
| Horaires-types | Oui | Retenu (`Timetable`, RG11) |
| Embarquement par scan | Oui | Retenu (`scan`) |
| Bagages et excédents | Oui | Retenu (`Baggage`, RG14) |
| Colis de gare à gare | Oui (réseaux africains) | Retenu, avec suivi et frais de garde |
| Caisse d'agence | Oui | Retenu (`CashRemittance`, RG15) |
| Équipages | Variable | Retenu (RG10) |
| Yield management | Grands réseaux | Écarté |

## 3. Glossaire

| Terme | Nom technique |
|---|---|
| Gare, agence | `Station` |
| Ligne, arrêt | `Line`, `LineStop` |
| Tarif | `Fare` |
| Horaire-type | `Timetable` |
| Classe de voyage | `TravelClass` |
| Plan de places | `SeatLayout` |
| Bus, document du bus | `Bus`, `BusDocument` |
| Chauffeur, hôtesse | `CrewMember` |
| Équipage d'un départ | `TripCrew` |
| Départ | `Trip` |
| Incident de route, frais de voyage | `TripIncident`, `TripExpense` |
| Type de voyageur | `PassengerType` |
| Place réservée | `SeatHold` |
| Billet | `Ticket` |
| Bagage | `Baggage` |
| Colis, suivi | `Parcel`, `ParcelEvent` |
| Versement d'agence | `CashRemittance` |
| Réclamation | `Complaint` |

## 4. Sous-domaines

| SD | Sous-domaine | Objets | Fonctions clés |
|---|---|---|---|
| SD01 | Réseau | Station, Line, LineStop, Fare, Timetable, PassengerType | RG03, RG11, RG17 |
| SD02 | Flotte | TravelClass, SeatLayout, Bus, BusDocument | RG12, RG19 |
| SD03 | Équipages | CrewMember, TripCrew | RG10, R05 |
| SD04 | Voyages | Trip, TripIncident, TripExpense | RG05, RG06, R01, R03 |
| SD05 | Ventes | SeatHold, Ticket, Baggage | RG01, RG02, RG04, RG09, RG13, RG14 |
| SD06 | Colis | Parcel, ParcelEvent | RG07, RG08, RG16 |
| SD07 | Caisse et relation client | CashRemittance, Complaint | RG15, RG18, R04 |

## 5. Test de profondeur
- [x] D01–D18 couvertes (D03 métadonnées, D09 opérations de masse : socle ; D15 publication : add-on).
- [x] Chaque sous-domaine : référentiel ou paramètre, cycle de vie, rapport.
- [x] 22 classes (8 en v0.1).
