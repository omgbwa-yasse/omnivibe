# 38 Qualité — Fonctionnalités

## Arbre
| Code | Fonctionnalité | Priorité |
|------|----------------|----------|
| F01 | Cartographie des processus (pilote, unité, type, finalité) | Doit |
| F02 | Objectifs qualité et mesures périodiques | Doit |
| F03 | Déclarer une non-conformité ou une réclamation | Doit |
| F04 | Qualifier et analyser (correction, traitement, cause racine) | Doit |
| F05 | Plan d'actions correctives / préventives / d'amélioration | Doit |
| F06 | Réaliser une action | Doit |
| F07 | Vérifier l'efficacité et clore | Doit |
| F08 | Annuler une NC (motif) | Doit |
| F09 | Revue de direction (entrées calculées, décisions → actions) | Devrait |
| F10 | Relances des actions en retard | Devrait |
| F11 | Rapports et indicateurs | Doit |

## Fiches (extraits ; règles ci-dessous)

### F03 — Déclarer
**Acteurs** : tout détenteur de `quality.declare`. **Champs** : titre, description, source (interne, client, fournisseur, audit, autre), catégorie, processus, gravité (mineure, majeure, critique ; défaut = gravité de la catégorie), date de constat, client (si source client), correction immédiate. **Résultat** : numéro `NC-{YYYY}-{SEQ:4}` (P01), état « Déclarée », responsable = pilote du processus (RG07), notification N01 au responsable. **Critère** : quand Alice déclare une NC majeure sur le processus « Achats », le pilote de ce processus est notifié et la NC porte le numéro NC-2026-0001.

### F04 — Analyser
**Acteurs** : responsable de la NC ou `quality.manage`. Démarrer l'analyse (« Déclarée » → « En analyse ») ; saisir correction, traitement du produit, méthode (5 pourquoi, Ishikawa, autre), 5 M concernés, cause racine. **RG02** : à partir de la gravité P03 (défaut : majeure), la cause racine est obligatoire pour passer au plan d'actions.

### F05 — Plan d'actions
Ajouter des actions (type, titre, responsable, échéance ; défaut = aujourd'hui + P04 jours). La NC passe « En traitement » à la première action. Une action peut exister sans NC (préventive, amélioration, décision de revue). P05 : une tâche (12) par action.

### F06 — Réaliser
Le responsable de l'action démarre puis déclare « Réalisée » avec un compte rendu (obligatoire). La tâche liée est terminée.

### F07 — Vérifier et clore
**Acteurs** : `quality.verify`, **différent du responsable de l'action** (RG04, séparation des tâches). Verdict efficace / non efficace + commentaire obligatoire. Une action non efficace rouvre la NC en « En traitement » : il faut une nouvelle action. La NC passe « À vérifier » quand toutes ses actions sont réalisées ou annulées et qu'au moins une n'est pas annulée (RG03), puis « Close » quand toutes les actions réalisées sont jugées efficaces (RG05). Une NC mineure sans action peut être close directement avec la correction si P06 = oui.

### F08 — Annuler
Responsable qualité (`quality.manage`), motif obligatoire, NC non close ; ses actions ouvertes sont annulées. Rien n'est supprimé (§10.2.2).

### F09 — Revue de direction
`quality.review` prépare une revue (date, participants, période couverte). Les éléments d'entrée sont calculés (NC par source et état, réclamations, actions en retard, taux d'efficacité, résultats des objectifs) et **figés** quand la revue est déclarée « Tenue » ; les décisions saisies créent des actions d'amélioration.

### F10 — Relances
Chaque jour, une notification N03 au responsable de chaque action en retard (une fois par jour au plus tous les P07 jours).

## Règles de gestion
| Code | Règle | Paramètre |
|------|-------|-----------|
| RG01 | Numéro sans trou, annuel | P01, P02 |
| RG02 | Cause racine obligatoire à partir de la gravité P03 | P03 |
| RG03 | « À vérifier » quand toutes les actions sont terminées, au moins une réalisée | — |
| RG04 | Le vérificateur n'est pas le responsable de l'action | — |
| RG05 | Clôture quand toutes les actions réalisées sont efficaces ; une non efficace rouvre | — |
| RG06 | Motif obligatoire pour annuler ; NC close non modifiable | — |
| RG07 | Responsable par défaut = pilote du processus, sinon le déclarant | — |
| RG08 | Échéance par défaut = aujourd'hui + P04 jours | P04 |
| RG09 | Visibilité : déclarant, responsables (NC et actions), pilote du processus, `quality.view` sur l'unité du processus | — |
| RG10 | Entrées de revue figées à la tenue | — |
| RG11 | Objectif atteint selon le sens (≥ cible si « plus », ≤ si « moins ») | — |

## Notifications
| Code | Événement | Destinataires |
|------|-----------|---------------|
| N01 | quality.nc_declared | Responsable de la NC |
| N02 | quality.action_assigned | Responsable de l'action |
| N03 | quality.action_overdue | Responsable de l'action |
| N04 | quality.nc_to_verify | Détenteurs de `quality.verify` |
| N05 | quality.nc_closed | Déclarant |

## Rapports
| Code | Rapport | Mesure |
|------|---------|--------|
| R01 | Tableau des NC | Ouvertes par état, gravité, source ; créées sur la période ; délai moyen de clôture |
| R02 | Actions | En retard, réalisées, taux d'efficacité |
| R03 | Objectifs | Dernière mesure vs cible par processus |
| R04 | Réclamations | Nombre, délai moyen de réponse |

## Droits par défaut
| Action | Employé | Pilote | Resp. qualité | Vérificateur | Direction |
|--------|---------|--------|---------------|--------------|-----------|
| `quality.declare` | ✓ | ✓ | ✓ | ✓ | ✓ |
| `quality.view` | — | unité | entité | entité | entité |
| `quality.handle` (analyser, planifier) | — | ✓ | ✓ | — | — |
| `quality.manage` (tout, annuler, processus, objectifs) | — | — | ✓ | — | — |
| `quality.verify` | — | — | ✓ | ✓ | — |
| `quality.review` | — | — | ✓ | — | ✓ |
| `quality.report` | — | — | ✓ | ✓ | ✓ |
| `quality.admin` | — | — | ✓ | — | — |
