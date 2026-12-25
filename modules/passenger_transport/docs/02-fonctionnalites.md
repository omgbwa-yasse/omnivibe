# 64 Transport de voyageurs — Spécification fonctionnelle (v0.2)

## 1. Fonctionnalités

| Code | Fonctionnalité | MoSCoW |
|---|---|---|
| F01 | Réseau : gares, lignes, arrêts, tarifs homologués | Doit |
| F02 | Horaires-types et génération des départs | Doit |
| F03 | Vente au guichet par segment, choix de la place, type de voyageur | Doit |
| F04 | Place réservée avant paiement | Devrait |
| F05 | Annulation et remboursement | Doit |
| F06 | Équipage et temps de conduite | Doit |
| F07 | Documents des bus et départ | Doit |
| F08 | Embarquement par scan, absents, manifeste | Doit |
| F09 | Bagages et excédent | Doit |
| F10 | Colis : enregistrement, chargement, arrivée, retrait par code, garde, retour | Doit |
| F11 | Versements d'agence | Doit |
| F12 | Réclamations | Devrait |
| F13 | Incidents de route et frais de voyage | Devrait |
| F14 | Bus en maintenance et garage (49) | Devrait |
| F15 | Pilotage : indicateurs, R01–R05, tâche quotidienne | Doit |

## 2. Fiches (extraits)

### F03 — Vendre un billet
Siège libre sur le segment (RG01) ; ventes fermées P02 minutes avant le départ (RG02) ; pièce d'identité si P10 (RG09) ; prix = tarif × coefficient de la classe (sinon P03 pour un bus VIP sans classe) − remise du type de voyageur (RG03, RG17) ; paiement immédiat (session de caisse ou facture payée) ; agence de vente = gare de départ.
**Critère** : Douala → Yaoundé à 5 000, bus VIP 1,5, enfant −50 % → 3 750.

### F04 — Réserver une place
La place est bloquée P12 minutes (RG13) puis libérée automatiquement ; « Vendre » la transforme en billet sur la même place.

### F06 — Équipage
Chauffeur : catégorie de permis admise (P15), permis et aptitude médicale valides le jour du départ, conduite du jour ≤ P13 (RG10). Au départ : au moins un chauffeur (P11) et durée du trajet ≤ P14 × nombre de chauffeurs.

### F07 — Départ
Assurance et contrôle technique valides (RG12, P25) ; bus en service, pas sur un autre départ au même moment. Au départ : billets non embarqués au départ de la tête de ligne → absents ; places réservées libérées ; colis chargés.

### F09 — Bagages
Franchise de la classe (sinon P17) ; excédent × P18 (RG14), payé au guichet.

### F10 — Colis
Prix = base + poids × prix/kg + valeur × assurance (RG07) ; capacité de soute ; code de retrait (RG08) ; payé avant remise (P26) ; garde gratuite P20 jours puis P21 par jour (RG16) ; relance après P22 jours ; suivi de chaque étape (`ParcelEvent`).

### F11 — Versements d'agence
Attendu = billets vendus à l'agence ce jour-là (nets des remboursements) + excédents bagages + colis enregistrés et payés ; écart = déclaré − attendu. Validation si écart ≤ P19, sinon « Contester » avec motif puis valider (RG15). Les billets sont rattachés au versement validé.

### F14 — Maintenance des bus
Refusée si le bus roule ou part dans les 24 h (sauf « forcer ») (RG19) ; OR ouvert au garage (P24) ; retour en service à la livraison de l'OR.

## 3. Règles de gestion

| Code | Règle | Paramètre |
|---|---|---|
| RG01 | Siège libre sur le segment (billets et places réservées) | — |
| RG02 | Ventes fermées avant le départ | P02 |
| RG03 | Tarif du segment ; destination après l'origine | P03 |
| RG04 | Remboursement P04 % si annulé ≥ P05 h avant | P04, P05 |
| RG05 | Embarquement : départ en cours d'embarquement, billet du départ ; absents au départ ; compteur à l'arrivée ≥ départ | — |
| RG06 | Départ annulé : remboursement intégral | — |
| RG07 | Prix et capacité de soute du colis ; colis payé avant remise | P06–P08, P26 |
| RG08 | Code de retrait | — |
| RG09 | Pièce d'identité | P10 |
| RG10 | Équipage : permis, aptitude, conduite journalière et continue | P11, P13–P15 |
| RG11 | Départs générés des horaires-types, sans doublon | P16 |
| RG12 | Documents du bus, bus en service et libre | P25 |
| RG13 | Place réservée P12 minutes | P12 |
| RG14 | Excédent de bagages | P17, P18 |
| RG15 | Écart de caisse toléré | P19 |
| RG16 | Frais de garde des colis | P20, P21 |
| RG17 | Remise par type de voyageur | — |
| RG18 | Réclamation : réponse écrite, délai P23 | P23 |
| RG19 | Maintenance d'un bus | P24 |

## 4. Notifications

| Code | Événement | Destinataires |
|---|---|---|
| N01 | `passenger_transport.ticket.sold` | Voyageur (SMS) |
| N02 | `passenger_transport.trip.delayed`, `trip.cancelled` | Voyageurs du départ |
| N03 | `passenger_transport.parcel.arrived` | Destinataire (SMS avec code) |
| N04 | `passenger_transport.parcel.uncollected` | Destinataire, expéditeur |
| N05 | `passenger_transport.cash.gap` | Chef d'agence |
| N06 | `passenger_transport.bus.unavailable` | Exploitation |

## 5. Rapports

| Code | Rapport | Fonction |
|---|---|---|
| R01 | Manifeste (passagers et équipage) | `manifest` |
| R02 | Remplissage par ligne | `load_factor` |
| R03 | Résultat d'un départ | `trip_result` |
| R04 | Écarts de caisse | `cash_gaps` |
| R05 | Temps de conduite par chauffeur | `driving_time` |

## 6. Droits par défaut

| Action | Guichetier | Agent colis | Chef d'agence | Exploitation | Administrateur |
|---|---|---|---|---|---|
| Vendre, réserver, bagages (`sell_ticket`) | ✓ | — | ✓ | — | ✓ |
| Colis (`change_parcel`) | — | ✓ | ✓ | — | ✓ |
| Embarquer, partir, arriver (`operate_trip`) | — | — | ✓ | ✓ | ✓ |
| Annuler un départ (`cancel_trip`) | — | — | ✓ | ✓ | ✓ |
| Versements (`check_cash`) | — | — | ✓ | — | ✓ |
| Réclamations (`handle_complaint`) | — | — | ✓ | — | ✓ |
| Bus (`manage_bus`) | — | — | — | ✓ | ✓ |
