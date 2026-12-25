# 16 Workflows — Étape 3 : diagrammes d'états

Statut : **validé** (29/11/2026). Référence : `docs/02-activites.md`.

> **v0.2 (23/12/2026)** : ce document décrit la v0.1. L'état exact des objets de la v0.2 (17 classes, dont catégories, calendriers, délégations, liens externes, déclencheurs) est généré depuis le code dans `05-etats.md`, et les règles sont dans `02-fonctionnalites-v02.md`.

Trois objets ont un cycle de vie : la définition de circuit, la demande (instance) et l'étape (step instance). Les états sont des énumérations fermées (`TextChoices`) ; chaque transition correspond à un service et à une permission.

## 1. Définition de circuit (`WorkflowDefinition`)

```mermaid
stateDiagram-v2
  [*] --> draft: créer
  draft --> published: publier
  draft --> retired: abandonner
  published --> retired: désactiver
  retired --> [*]
  note right of published
    Version immuable : toute modification crée une nouvelle version.
  end note
```

### Transitions

| De | Vers | Déclencheur (action) | Permission | Condition | Événement |
|----|------|----------------------|------------|-----------|-----------|
| — (création) | `draft` | A01 créer | `workflows.manage_definition` | Code unique par entité | — |
| `draft` | `published` | A05 publier | `workflows.manage_definition` | Circuit valide (au moins une étape, approbateurs actifs) | `workflow.definition_published` |
| `draft` | `retired` | Abandonner | `workflows.manage_definition` | Aucune instance liée | — |
| `published` | `retired` | Désactiver | `workflows.manage_definition` | — | — |

### Transitions interdites

- `published` → `draft` : une version publiée est immuable ; on crée une nouvelle version.
- `retired` → `published` ou `draft` : une version retirée ne se réactive pas.
- Suppression d'une définition publiée ou utilisée par une instance.
- Publication d'un circuit sans étape ou avec un approbateur inactif.

## 2. Demande (`WorkflowInstance`)

```mermaid
stateDiagram-v2
  [*] --> submitted: soumettre
  submitted --> in_progress: activer l'étape 1
  submitted --> cancelled: annuler
  in_progress --> approved: dernière étape approuvée
  in_progress --> rejected: étape rejetée
  in_progress --> cancelled: annuler
  approved --> [*]
  rejected --> [*]
  cancelled --> [*]
```

### Transitions

| De | Vers | Déclencheur (action) | Permission | Condition | Événement |
|----|------|----------------------|------------|-----------|-----------|
| — (création) | `submitted` | A09 soumettre | `workflows.submit` | Valeurs valides ; demandeur ≠ approbateur | `workflow.submitted` |
| `submitted` | `in_progress` | A12 activer l'étape 1 | Système | Étape 1 activée | `workflow.step_activated` |
| `submitted` | `cancelled` | A24 annuler | `workflows.cancel` (demandeur) | Avant l'activation de l'étape 1 | `workflow.cancelled` |
| `in_progress` | `approved` | A22 approuver | `workflows.approve` (dernière étape) | Dernière étape approuvée | `workflow.approved` |
| `in_progress` | `rejected` | A19 rejeter | `workflows.approve` | Motif obligatoire | `workflow.rejected` |
| `in_progress` | `cancelled` | A24 annuler | `workflows.cancel` (demandeur) | Demande en cours | `workflow.cancelled` |

### Transitions interdites

- `approved`, `rejected` ou `cancelled` → tout autre état : les états finaux sont définitifs.
- `approved` → `rejected` et `rejected` → `approved` : une demande ne change pas de verdict.
- `in_progress` → `submitted` : pas de retour en arrière.
- `submitted` → `approved` : il faut activer puis approuver au moins une étape.
- Approbation ou rejet par le demandeur lui-même.

## 3. Étape (`WorkflowStepInstance`)

```mermaid
stateDiagram-v2
  [*] --> pending: activer l'étape
  pending --> approved: approuver
  pending --> rejected: rejeter
  pending --> cancelled: annuler la demande
  approved --> [*]
  rejected --> [*]
  cancelled --> [*]
```

### Transitions

| De | Vers | Déclencheur (action) | Permission | Condition | Événement |
|----|------|----------------------|------------|-----------|-----------|
| — (création) | `pending` | A12/A20 activer | Système | Instance `in_progress` | `workflow.step_activated` |
| `pending` | `approved` | A17 approuver | `workflows.approve` | Étape courante ; acteur ≠ demandeur | `workflow.step_approved` |
| `pending` | `rejected` | A19 rejeter | `workflows.approve` | Étape courante ; motif obligatoire | `workflow.rejected` |
| `pending` | `cancelled` | A27 annuler | `workflows.cancel` ou système | Instance annulée | `workflow.cancelled` |

### Transitions interdites

- `approved`, `rejected` ou `cancelled` → `pending` : une étape décidée ne se rouvre pas.
- `approved` → `rejected` et `rejected` → `approved` : une décision est définitive.
- Décision sur une étape qui n'est pas l'étape courante.
- Décision par un utilisateur qui n'est ni l'approbateur désigné ni un membre habilité de l'unité.
- Saut d'étape : aucune transition `pending` → `approved` pour une étape non courante.

## 4. Règles transverses

- **Versionnement** : une instance référence la version de définition utilisée à la soumission ; publier une nouvelle version ne change pas les demandes en cours.
- **Séparation des tâches** : vérifiée à la soumission et à chaque décision ; un changement d'affectation ne permet jamais au demandeur de décider.
- **Tâches** : la tâche de l'étape est un rappel ; son annulation manuelle ne change pas l'état de l'étape.
- **Rejet** : définitif en MVP ; le demandeur crée une nouvelle demande s'il veut resoumettre.
- **Journal** : chaque transition écrit une ligne d'audit avec acteur, horodatage et commentaire.
