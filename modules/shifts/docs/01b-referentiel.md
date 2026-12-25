# 78 Planning d'équipes — Étape 1b : référentiel métier

Statut : rédigé le 21/12/2026, validé avec la consigne « finalise ».

## 1. Normes et règles de référence

| Source | Élément | Couverture | Champ, fonction ou exclusion |
|--------|---------|------------|------------------------------|
| Code du travail (pack pays, CM : loi 92/007) ⚠ | Durée légale hebdomadaire | Oui | `work.legal_weekly_hours` (P04) ; heures au-delà = heures sup. prévues (RG10) |
| Code du travail ⚠ | Repos hebdomadaire minimal (24 h consécutives) | Oui | P06, contrôle `weekly_rest` (RG06) |
| Code du travail ⚠ | Repos quotidien entre deux quarts | Oui | P05, contrôle `daily_rest` (RG05) |
| Code du travail ⚠ | Durée maximale journalière | Oui | P07, contrôle `max_daily` (RG07) |
| Code du travail ⚠ | Durée maximale hebdomadaire (heures sup. comprises) | Oui | P08, contrôle `max_weekly` (RG08) |
| Code du travail ⚠ | Travail de nuit (plage) | Oui | P09 ; `Shift.night_minutes` calculé |
| Directive européenne 2003/88/CE | Repos 11 h / 24 h, 48 h max | Paramétrable | Pack FR : P05 = 11 h, P08 = 48 h |
| RFC 5545 iCalendar | Publication des quarts | Oui | Flux `.ics` par employé et par équipe |
| ISO 8601 | Semaines et dates | Oui | Semaine du lundi au dimanche, numérotation ISO dans l'écran |

⚠ Valeurs proposées par le pack pays, à faire confirmer par un juriste (marquées VERIFY).

## 2. Logiciels de référence

| Fonction | Kelio / Octime | Shiftbase / Deputy |   Planning | Décision |
|----------|----------------|--------------------|---------------|----------|
| Modèles de quarts | Oui | Oui | Oui | Retenue (`ShiftType`) |
| Besoins par poste et créneau | Oui | Oui | Partiel | Retenue (`Requirement`) + taux de couverture |
| Cycles de rotation | Oui | Partiel | Non | Retenue (`RotationCycle`) |
| Contrôles légaux | Oui | Oui | Non | Retenue, bloquant ou avertissement selon paramètre |
| Échanges entre employés | Partiel | Oui | Non | Retenue avec double accord (collègue puis responsable) |
| Bourse aux quarts | Non | Oui | Oui | Add-on `shifts_marketplace` |
| Optimisation automatique | Oui | Oui | Non | Add-on `shifts_auto` |
| Astreintes | Oui | Non | Non | Retenue (`Shift.kind = on_call`) |
| Publication et verrou | Oui | Oui | Oui | Retenue (brouillon → publié → verrouillé) |
| Valorisation (primes) | Oui | Oui | Non | Écartée : appartient à 32 Paie (heures transmises par évènement) |

## 3. Glossaire

| Terme | Définition | Nom technique |
|-------|------------|---------------|
| Modèle de quart | Plage type : début, fin, pause, couleur | `ShiftType` |
| Poste de travail | Fonction à tenir dans une unité (caisse, accueil, ligne 2) | `WorkPost` |
| Équipe | Groupe d'employés planifiés ensemble | `Team`, `TeamMember` |
| Cycle de rotation | Suite de jours (quart ou repos) répétée | `RotationCycle`, `CycleDay` |
| Besoin | Nombre de personnes attendues pour un poste, un quart, un jour de semaine | `Requirement` |
| Planning | Plage de dates d'une unité, avec son état | `Roster` |
| Quart | Affectation d'un employé à une plage un jour donné | `Shift` |
| Astreinte | Quart de disponibilité, hors temps de travail effectif | `Shift.kind = on_call` |
| Échange | Demande de céder ou d'échanger un quart | `SwapRequest` |
| Historique | Trace d'une modification d'un quart publié | `ShiftChange` |

## 4. Liste de profondeur

| # | Dimension | Couverture |
|---|-----------|------------|
| D01 | Référentiels | Modèles de quarts, postes, équipes, cycles, besoins (SD01, SD02) |
| D02 | Types configurables | `ShiftType` porte durée, pause, nuit, couleur, comptage (travail ou astreinte) |
| D03 | Métadonnées | Exclu : pas de champs variables par type au-delà de ceux du modèle de quart |
| D04 | Entrée | Saisie, génération depuis un cycle, copie d'une semaine, import CSV (SD03) |
| D05 | Vie | Modification, réaffectation, annulation, historique après publication (SD03) |
| D06 | Physique | Exclu : pas d'objet physique (les lieux sont les unités du module 1) |
| D07 | Numérique | Impression du planning (HTML imprimable), export CSV |
| D08 | Mouvements | Échanges et remplacements tracés (SD05) |
| D09 | Opérations de masse | Génération, copie de semaine, publication groupée |
| D10 | Sortie | Verrouillage, archivage des modèles ; les quarts d'un employé sorti sont annulés (évènement hr) |
| D11 | Conformité | Contrôles légaux (SD04) |
| D12 | Organisation | Cloisonnement par entité et unité (droits à portée unité) |
| D13 | Collaboration | Notifications, double accord des échanges |
| D14 | Interopérabilité | iCalendar (RFC 5545), CSV ; évènements vers 33 et 32 |
| D15 | Publication | Exclu : pas de portail public |
| D16 | Recherche et IA | Exclu au MVP (optimisation = add-on `shifts_auto`) |
| D17 | Pilotage | Couverture, heures planifiées, heures sup. prévues, violations, nuits (SD06) |
| D18 | Exploitation | Valeurs par défaut idempotentes, commande d'installation |

## 5. Sous-domaines

| SD | Sous-domaine | Objets | Fonctions |
|----|--------------|--------|-----------|
| SD01 | Référentiels | ShiftType, WorkPost, Team, TeamMember | CRUD, archivage (T6), valeurs par défaut (T11) |
| SD02 | Cycles et besoins | RotationCycle, CycleDay, Requirement | Définition, décalage par employé, besoins par jour de semaine |
| SD03 | Planning | Roster, Shift, ShiftChange | Création, génération, copie, publication, verrou, historique |
| SD04 | Conformité | (calcul) | Chevauchement, repos quotidien et hebdomadaire, durées max, absence connue, qualification |
| SD05 | Échanges | SwapRequest | Demande, accord du collègue, approbation, application |
| SD06 | Pilotage et interop | (calcul) | Couverture, heures, rapports, iCalendar, CSV, évènements |

## 6. Test de profondeur

- [x] D01–D18 couvertes ou exclues avec raison.
- [x] Chaque sous-domaine a un référentiel ou paramètre, un cycle de vie, un rapport ou un export.
- [x] Matrice de conformité sans élément sans décision.
- [x] 10 classes : domaine plus petit qu'un ERP complet, la valorisation et les pointages vivant dans 32 et 33.

## 7. Décisions

1. Dépendance au module 10 Agenda retirée : il ne consomme aucun évènement. Les quarts publiés sont exposés en iCalendar.
2. L'absence connue est lue dans 33 Présences et congés par son interface publique (`modules.attendance.interface`), seulement si le module est actif.
3. La qualification est lue dans 129 Formation seulement si son interface existe ; sinon le champ est informatif.
