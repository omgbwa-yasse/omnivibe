# 78 Planning d'équipes — Étape 2 : fonctionnalités

## 2.1 Arbre

| F | Fonctionnalité | MoSCoW | Cible |
|---|----------------|--------|-------|
| F01 | Modèles de quarts | Doit | MVP |
| F02 | Postes de travail et équipes | Doit | MVP |
| F03 | Cycles de rotation | Doit | MVP |
| F04 | Besoins de couverture | Doit | MVP |
| F05 | Créer un planning | Doit | MVP |
| F06 | Affecter, modifier, annuler un quart | Doit | MVP |
| F07 | Générer depuis un cycle | Doit | MVP |
| F08 | Copier une semaine | Devrait | MVP |
| F09 | Contrôler la conformité | Doit | MVP |
| F10 | Publier, verrouiller, rouvrir | Doit | MVP |
| F11 | Échanges et remplacements | Doit | MVP |
| F12 | Mon planning (libre-service) | Doit | MVP |
| F13 | Couverture et rapports | Doit | MVP |
| F14 | Export CSV, iCalendar, impression | Devrait | MVP |
| F15 | Import CSV des quarts | Devrait | MVP |
| F16 | Réactions aux évènements RH | Doit | MVP |
| F17 | Valeurs par défaut | Doit | MVP |
| F18 | Bourse aux quarts | Ne fera pas | Add-on `shifts_marketplace` |
| F19 | Optimisation automatique | Ne fera pas | Add-on `shifts_auto` |

## 2.2 Grille standard (objets Shift, Roster, références)

| # | Décision |
|---|----------|
| S01 Création | Quart : employé, date, modèle (ou heures libres), poste facultatif, type (travail, astreinte). Planning : unité, dates |
| S02 Modification | Libre en brouillon ; après publication, tracée (ShiftChange) et notifiée ; interdite une fois verrouillé |
| S03 Duplication | Copie d'une semaine sur une autre (F08) |
| S04 Archivage | Modèles, postes, équipes, cycles : archivés si utilisés |
| S05 Suppression | Quart en brouillon supprimé ; publié : annulé (statut) ; références utilisées : refus (T6) |
| S06 Numérotation | Non : un quart n'a pas de valeur légale propre |
| S07 Listes | Grille semaine employé × jour ; liste des échanges ; couverture par jour |
| S08 Vues enregistrées | Non au MVP (filtres dans l'URL) |
| S09 Recherche | Par employé, équipe, poste |
| S10 Actions groupées | Génération, copie, publication |
| S11 Import | CSV `matricule;date;code_quart[;poste]` avec simulation (F15) |
| S12 Export | CSV, iCalendar |
| S13 Pièces jointes | Non |
| S14 Discussion | Note sur le quart et sur l'échange |
| S15 Historique | ShiftChange après publication + journal d'audit |
| S16 Activités | Non |
| S17 Notifications | N01–N05 |
| S18 Impression | Page imprimable du planning de la semaine |
| S19 Étiquettes | Couleur du modèle de quart |
| S20 Champs personnalisés | Omni Studio |
| S21 Validation | Publication par le planificateur ; échanges approuvés par le responsable |
| S22 Multi-entité | Cloisonnement strict |
| S23 Multilingue | Libellés traduisibles de l'interface |
| S24 Portail | Libre-service employé (F12) |
| S25 Rapports | R01–R05 |
| S26 Tâches planifiées | Rappel des plannings non publiés à J-P12 (`shifts_daily`) |
| S27 API | REST + évènements |
| S28 MCP | `list_my_shifts` (lecture) |
| S29 Données personnelles | Quarts conservés P13 années puis purgés |
| S30 Hors-ligne | Non |
| S31 Accessibilité | Grille en tableau HTML, en-têtes, couleurs doublées d'un libellé |
| S32 Type configurable | `ShiftType` |
| S33 Profil de métadonnées | Non |
| S34 Emplacement | Non |
| S35 Mouvements tracés | `SwapRequest`, `ShiftChange` |
| S36 Panier | Non |
| S37 Garde-fou | Références utilisées non supprimables |
| S38 Versions | Historique des modifications publiées |
| S39 Signature | Non |
| S40 Interopérabilité | iCalendar, CSV |
| S41 Indexation | Non |
| S42 Quotas | Horizon maximal de planification P11 |

## 2.3 Fiches

### F05 / F06 — Créer un planning et affecter des quarts
**Acteurs** : planificateur (`shifts.plan`). **Préconditions** : unité active, au moins un modèle de quart.
1. Le planificateur crée un planning pour une unité et une plage (≤ P11 jours).
2. Il ajoute des quarts : employé de l'unité (ou membre d'une équipe de l'unité), date, modèle ou heures.
3. Chaque ajout est contrôlé (F09) ; un contrôle bloquant refuse l'ajout, un avertissement est renvoyé.
**Règles** : RG01–RG04, RG09. **Évènement** : aucun avant publication.
**Acceptation** : étant donné un employé qui a déjà un quart de 08:00 à 16:00, quand on ajoute un quart de 14:00 à 22:00 le même jour, alors l'ajout est refusé (chevauchement).

### F07 — Générer depuis un cycle
Pour une équipe et un cycle : chaque membre reçoit, pour chaque jour de la plage, le quart du jour du cycle (`(date − début du cycle + décalage du membre) mod longueur`). Les jours de repos ne créent rien. Les jours où l'employé a déjà un quart sont sautés et comptés. Les violations bloquantes sont listées, la génération continue pour les autres.
**Acceptation** : un cycle 2 jours travaillés / 2 jours de repos sur 8 jours crée 4 quarts par membre.

### F09 — Contrôler la conformité
Contrôles sur le quart et sa semaine (lundi–dimanche) :
- RG01 chevauchement (toujours bloquant) ;
- RG05 repos quotidien < P05 heures entre deux quarts ;
- RG06 aucun repos de P06 heures consécutives dans la semaine ;
- RG07 durée d'un jour > P07 heures ;
- RG08 durée de la semaine > P08 heures ;
- RG09 absence approuvée connue (si 33 actif) ;
- RG11 qualification manquante (si 129 actif).
Les règles RG05–RG08 sont bloquantes si P10 = oui, sinon avertissements. Les astreintes ne comptent pas dans les durées.

### F10 — Publier, verrouiller, rouvrir
Publier (`shifts.publish`) : refusé s'il reste une violation bloquante ; notifie chaque employé (N01) ; émet `shifts.published` avec les quarts. Après publication, toute modification crée un `ShiftChange` et notifie l'employé (N02). Verrouiller (`shifts.lock`) : plus aucune modification ; émet `shifts.locked` avec les heures par employé (prévu pour 32 Paie). Rouvrir un planning verrouillé exige `shifts.admin` et un motif.

### F11 — Échanges et remplacements
1. L'employé demande à céder son quart à un collègue (remplacement) ou à l'échanger contre un quart du collègue.
2. Le collègue accepte ou refuse (N03).
3. Le responsable approuve ou refuse (N04) ; à l'approbation, les quarts changent de titulaire après contrôle F09 ; historique créé.
**Règles** : RG12 seul un quart publié et futur s'échange ; RG13 personne n'approuve un échange qui le concerne (SoD1).

### F12 — Mon planning
L'employé voit ses quarts publiés des P11 prochains jours, ses demandes d'échange et son lien iCalendar personnel.

### F13 — Couverture et rapports
Couverture d'un jour = quarts planifiés par poste et modèle / besoin. R01 couverture, R02 heures planifiées par employé, R03 heures sup. prévues (au-delà de P04 par semaine), R04 violations, R05 heures de nuit.

### F16 — Évènements RH
`hr.exit_confirmed` : quarts futurs de l'employé annulés et responsables notifiés. `hr.contract_suspended` : quarts de la période de suspension annulés.

## 2.4 Règles de gestion

| Code | Règle | Paramètre |
|------|-------|-----------|
| RG01 | Pas de chevauchement de quarts pour un employé | — |
| RG02 | Un quart qui finit avant son début finit le lendemain ; il appartient au jour de son début | — |
| RG03 | Employé de l'unité du planning ou membre d'une équipe de l'unité, contrat en vigueur à la date | — |
| RG04 | Date du quart dans la plage du planning | — |
| RG05 | Repos quotidien minimal | P05 |
| RG06 | Repos hebdomadaire minimal | P06 |
| RG07 | Durée maximale journalière | P07 |
| RG08 | Durée maximale hebdomadaire | P08 |
| RG09 | Pas de quart sur une absence approuvée | — |
| RG10 | Heures sup. prévues = heures de travail de la semaine − P04 | P04 |
| RG11 | Qualification requise du poste | — |
| RG12 | Seul un quart publié et futur s'échange | — |
| RG13 | SoD1 : on n'approuve pas un échange qui nous concerne | — |
| RG14 | Planning verrouillé : aucune modification | — |
| RG15 | Plage d'un planning ≤ P11 jours | P11 |

## 2.5 Notifications

| Code | Évènement | Destinataires |
|------|-----------|---------------|
| N01 | Planning publié | Employés planifiés |
| N02 | Quart publié modifié ou annulé | Employé concerné |
| N03 | Demande d'échange reçue | Collègue |
| N04 | Échange accepté par le collègue | Responsables de l'unité |
| N05 | Échange approuvé ou refusé | Demandeur et collègue |

## 2.6 Rapports

R01 couverture, R02 heures par employé, R03 heures sup. prévues, R04 violations, R05 heures de nuit — filtres : unité, dates.

## 2.7 Droits

| Action | Employé | Chef d'équipe | Planificateur | Responsable RH | Admin |
|--------|---------|---------------|---------------|----------------|-------|
| Voir son planning, demander un échange | ✓ | ✓ | ✓ | ✓ | ✓ |
| Voir le planning de l'unité (`shifts.view`) | — | ✓ | ✓ | ✓ | ✓ |
| Planifier (`shifts.plan`) | — | — | ✓ | ✓ | — |
| Publier (`shifts.publish`) | — | — | ✓ | ✓ | — |
| Approuver un échange (`shifts.approve`) | — | ✓ | ✓ | ✓ | — |
| Verrouiller (`shifts.lock`) | — | — | — | ✓ | — |
| Référentiels (`shifts.manage_reference`) | — | — | — | — | ✓ |
| Rapports (`shifts.report`) | — | ✓ | ✓ | ✓ | ✓ |
| Rouvrir un verrouillé (`shifts.admin`) | — | — | — | — | ✓ |

Périmètre : unité pour chef d'équipe et planificateur, entité pour RH et admin.
