# 12 Tâches — Étape 2 : spécification fonctionnelle détaillée

Statut : **rédigé a posteriori** (29/11/2026), à partir du code livré et de `07-tracabilite.md`.

## 2.1 Arbre des fonctionnalités

```
Tâches
├── F01 Créer une tâche                       A01
├── F02 Créer une sous-tâche                  A02
├── F03 Affecter, réaffecter                  A03
├── F04 Modifier                              A04
├── F05 Faire avancer : démarrer, terminer    A05, A06
├── F06 Annuler, rouvrir                      A07, A08
├── F07 Listes et tableau                     A09
├── F08 Fiche et historique                   A10
└── F09 Tâches créées par d'autres modules    add-on « Tâches de traitement »
```

## 2.2 Grille des fonctionnalités standard

| Fonction standard | Retenue | Remarque |
|-------------------|---------|----------|
| Créer, modifier, consulter | Oui | F01, F04, F08 |
| Supprimer | Non | Annuler (F06) ; `DELETE` → 405 |
| Sous-tâches | Oui | Un seul niveau |
| Affectation | Oui | À une personne ou à une unité |
| Priorités, échéances | Oui | Basse, normale, haute, urgente |
| Tableau (kanban) | Oui | Sans glisser-déposer au MVP |
| Récurrence, suivi du temps | Non | Add-ons facultatifs prévus |
| Rappels | Non | Attendent le module 5 |

## 2.3 Fiches détaillées

### F01 — Créer une tâche
- **Acteur** : `tasks.add_task`.
- **Saisie** : titre (obligatoire), description, priorité, échéance, personne ou unité affectée.
- **Résultat** : état « à faire », `task.created` (et `task.assigned` si affectée).

### F02 — Sous-tâche
- Rattachée à une tâche qui n'est pas elle-même une sous-tâche (un niveau).

### F03 — Affecter, réaffecter
- **Acteur** : `tasks.assign_task` pour affecter à autrui ; chacun peut s'affecter une tâche visible. `task.assigned`.

### F04 — Modifier
- **Acteur** : l'auteur, la personne affectée, ou `tasks.change_task`. L'état ne se modifie pas par `PATCH`. `task.updated`.

### F05 — Démarrer, terminer
- À faire → en cours (`task.started`) → terminée (`task.completed`). La personne affectée peut toujours faire avancer sa tâche.

### F06 — Annuler, rouvrir
- Annuler : depuis à faire ou en cours ; l'auteur peut annuler sa propre tâche (`task.cancelled`). Rouvrir : une tâche terminée ou annulée revient à « à faire » (`task.reopened`).

### F07 — Listes et tableau
- Portées : mes tâches, mon unité, toutes (selon droits) ; filtres état, recherche ; vue tableau par état. Les boutons de chaque carte suivent `allowed_actions`.

### F08 — Fiche et historique
- Actions selon `allowed_actions` ; lien vers l'objet source (ex. courrier) ; historique.

### F09 — Tâches créées par d'autres modules
- Add-on « Tâches de traitement » : l'imputation d'un courrier crée une tâche pour l'unité ; la réimputation la déplace ; la réponse, la clôture ou le classement la terminent. Une erreur de l'add-on n'empêche jamais le traitement du courrier.

## 2.4 Règles de gestion

| Code | Règle |
|------|-------|
| RG01 | Titre obligatoire. |
| RG02 | Sous-tâches sur un seul niveau. |
| RG03 | Transitions : à faire → en cours → terminée ; annulation depuis à faire ou en cours ; réouverture depuis terminée ou annulée. |
| RG04 | La personne affectée et l'auteur gardent la main sur leurs tâches, même sans `change_task`. |
| RG05 | Pas de suppression. |
| RG06 | Le lien vers un objet d'un autre module est textuel (type + identifiant), sans dépendance. |

## 2.5 Notifications

Aucune au MVP (affectation, échéance proche : module 5).

## 2.6 Rapports et indicateurs

Compteurs par état dans le tableau. Pas d'autre rapport.

## 2.7 Droits par défaut

| Poste (démonstration) | Droits |
|-----------------------|--------|
| Secrétaire général | Tous |
| Chefs de service | `view_task`, `assign_task`, `change_task` — périmètre unité |
| Agent du courrier | aucun droit de consultation : il voit ses propres tâches |
| Maire | `view_task` |
| Tous les postes | `add_task` sur l'entité |
