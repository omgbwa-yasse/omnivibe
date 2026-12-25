# 12 Tâches — Étape 1 : cadrage

Statut : **validé** (« finalise », 29/11/2026). Pas de code existant à reprendre : `models.py` était vide.

## 1. Récapitulatif

| # | Information | Valeur retenue |
|---|-------------|----------------|
| 1 | Module | 12 Tâches, identifiant `tasks` |
| 2 | Type | Module transversal (Collaboration). Requis par 13 Projets, 16 Workflows et l'add-on « Tâches de traitement » de 116 |
| 3 | Problème résolu | Les suites à donner (répondre à un courrier, préparer un dossier) se perdent : personne ne sait qui fait quoi ni pour quand |
| 3 | Utilisateurs | Tout agent (ses tâches), responsable d'unité (tâches de son unité, répartition), secrétaire général (toutes les tâches de l'entité) |
| 4 | Modules requis | Aucun hors noyau (profondeur 0) |
| 5 | Add-ons | Facultatifs : récurrence, suivi du temps, Kanban avancé (glisser-déposer). Aucun obligatoire ni conditionnel (catalogue § 15) |
| 6 | Contraintes | Aucune réglementaire. Une tâche peut porter sur un objet d'un autre module (un courrier) **sans dépendance de code** : référence textuelle `source_type` + `source_id` |
| 7 | Périmètre MVP | Voir § 2 |

## 2. Périmètre MVP

**Inclus** : créer une tâche (titre, description, personne et/ou unité, échéance, priorité) ; sous-tâches (un niveau) ; prendre en charge, terminer, annuler (motif), rouvrir ; « Mes tâches », tâches de mon unité, toutes ; tableau Kanban (À faire / En cours / Terminé) avec boutons d'action ; historique ; lien vers l'objet d'origine.

**Add-on livré avec** : `correspondence_tasks` (« Tâches de traitement », facultatif) — une tâche créée pour l'unité à l'imputation d'un courrier (`mail.assigned`), réaffectée à la réimputation, terminée à la réponse, à la clôture ou au classement.

**Exclus** : récurrence, suivi du temps, glisser-déposer, commentaires (module 15 Messagerie), notifications (module 5).

## 3. Décisions prises par défaut (à corriger si besoin)

1. **Droits** : `tasks.view_task` (périmètre entité ou unité), `tasks.add_task`, `tasks.assign_task` (affecter à autrui, réaffecter), `tasks.change_task` (modifier n'importe quelle tâche visible). **La personne affectée fait toujours avancer sa propre tâche** (prendre en charge, terminer) sans droit supplémentaire ; l'auteur et l'affecté peuvent la modifier.
2. **Clé UUID** (`OmniModel`), comme 9 et 116.
3. **Pas de suppression** : on annule (avec motif) ; une tâche annulée ou terminée peut être rouverte.
4. **Création automatique par un add-on** : faite au nom du système (acteur vide dans le journal), puisque l'événement d'origine a déjà été autorisé.

## 4. Hypothèses

- H1. Une tâche est affectée à une personne, à une unité, ou aux deux. Sans personne, elle apparaît dans « Mon unité » pour les membres de l'unité.
- H2. Une tâche parente ne se termine pas tant qu'une sous-tâche est ouverte.
- H3. La personne affectée doit occuper un poste dans l'entité de la tâche.
