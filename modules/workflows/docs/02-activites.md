# 16 Workflows — Étape 2 : diagrammes d'activités

Statut : **validé** (29/11/2026), complété pour la v0.2 le 23/12/2026 (§ 9 à 12). Références : `docs/01-cadrage.md`, `docs/02-fonctionnalites-v02.md`.

Légende : `⚡` = événement publié sur le bus après commit ; les appels à 12 Tâches passent par ses services publics (`create_task`, `complete_task`, `cancel_task`).

## 1. Concevoir et publier un circuit (A01–A05)

```mermaid
flowchart TD
  subgraph ADM["Administrateur des circuits"]
    A01["A01 Créer la définition"] --> A02["A02 Définir le formulaire"]
    A02 --> A03["A03 Ajouter les étapes"]
    A03 --> D1{"Circuit valide ?"}
    D1 -- Non --> A03
    D1 -- Oui --> A05["A05 Publier la version"]
  end
  subgraph SYS["Système"]
    A03 --> A04["A04 Vérifier approbateurs et étapes"]
    A04 --> D1
    A05 --> E1((⚡ workflow.definition_published))
  end
```

Règles : `manage_definition` est requis. Le formulaire est un schéma JSON à types fermés (texte, texte long, nombre, date, booléen, liste) ; aucune formule, aucun script. Un circuit a au moins une étape, chaque étape a exactement un approbateur (personne ou unité) actif dans l'entité, et l'ordre des étapes est contigu. Une version publiée est immuable ; la modifier crée une nouvelle version.

## 2. Soumettre une demande (A06–A10)

```mermaid
flowchart TD
  subgraph REQ["Demandeur"]
    A06["A06 Choisir un circuit actif"] --> A07["A07 Saisir le formulaire"]
    A07 --> A08["A08 Soumettre"]
  end
  subgraph SYS["Système"]
    A08 --> A09["A09 Valider les valeurs"]
    A09 --> D1{"Valeurs valides ?"}
    D1 -- Non --> A10["A10 Afficher les erreurs"] --> A07
    D1 -- Oui --> D2{"Demandeur approbateur ?"}
    D2 -- Oui --> A16["A16 Refuser : séparation des tâches"]
    D2 -- Non --> A11["A11 Attribuer la référence WF-..."]
    A11 --> E1((⚡ workflow.submitted))
    A11 --> A12["A12 Activer l'étape 1"]
    A12 --> E2((⚡ workflow.step_activated))
    A12 --> A13["A13 Créer la tâche via 12"]
  end
```

Règles : la référence `WF-AAAA-NNNN` est générée par entité et par année, sous verrou. Les valeurs sont validées côté serveur à partir du schéma ; elles sont figées après la soumission. Le demandeur ne peut pas être approbateur d'une étape de sa propre demande : la soumission est refusée si le circuit le place comme approbateur. L'étape 1 crée une tâche pour l'approbateur (`source_type = workflows.step`).

## 3. Approuver ou rejeter une étape (A11–A15)

```mermaid
flowchart TD
  subgraph APP["Approbateur"]
    A14["A14 Ouvrir la demande"] --> D1{"Étape courante ?"}
    D1 -- Non --> A15["Refuser (403)"]
    D1 -- Oui --> D2{"Décision ?"}
    D2 -- Approuver --> D3{"Demandeur ?"}
    D3 -- Oui --> A16["Refuser : séparation des tâches"]
    D3 -- Non --> A17["A17 Approuver l'étape"]
    D2 -- Rejeter --> A18["A18 Saisir le motif"]
    A18 --> D4{"Motif renseigné ?"}
    D4 -- Non --> A18
    D4 -- Oui --> A19["A19 Rejeter la demande"]
  end
  subgraph SYS["Système"]
    A17 --> E1((⚡ workflow.step_approved))
    A17 --> D5{"Dernière étape ?"}
    D5 -- Non --> A20["A20 Activer l'étape suivante"]
    A20 --> E2((⚡ workflow.step_activated))
    A20 --> A21["A21 Créer la tâche via 12"]
    D5 -- Oui --> A22["A22 Approuver la demande"]
    A22 --> E3((⚡ workflow.approved))
    A19 --> E4((⚡ workflow.rejected))
    A17 --> A23["A23 Terminer la tâche via 12"]
    A19 --> A23
  end
```

Règles : seule l'étape courante peut être décidée, par l'approbateur désigné ou un membre habilité de l'unité. Le demandeur ne décide jamais sa propre demande. Une étape ne peut être décidée qu'une fois. Le rejet est définitif et exige un motif. La tâche de l'étape est terminée après la décision ; si Tâches échoue, la décision reste valide et l'échec est journalisé.

## 4. Annuler une demande (A16–A17)

```mermaid
flowchart TD
  subgraph REQ["Demandeur"]
    A24["A24 Annuler la demande"] --> A25["A25 Saisir le motif"]
    A25 --> D1{"Motif renseigné ?"}
    D1 -- Non --> A25
    D1 -- Oui --> A26["A26 Confirmer l'annulation"]
  end
  subgraph SYS["Système"]
    A26 --> E1((⚡ workflow.cancelled))
    A26 --> A27["A27 Annuler la tâche courante via 12"]
    A26 --> A28["A28 Journaliser"]
  end
```

Règles : le demandeur peut annuler tant que la demande est en cours (`submitted` ou `in_progress`). Une demande approuvée ou rejetée ne s'annule plus. Le motif est obligatoire.

## 5. Consulter les demandes (A18–A19)

```mermaid
flowchart TD
  subgraph APP["Approbateur"]
    A29["A29 Ouvrir « À approuver »"] --> A30["A30 Filtrer les étapes de l'utilisateur ou de son unité"]
  end
  subgraph REQ["Demandeur"]
    A31["A31 Ouvrir « Mes demandes »"] --> A32["A32 Afficher statut et historique"]
  end
  subgraph AUD["Auditeur / direction"]
    A33["A33 Ouvrir toutes les demandes"] --> A34["A34 Consulter l'historique complet"]
  end
```

Règles : un utilisateur voit ses propres demandes et celles où il est ou a été approbateur. `view_all` donne accès à toutes les demandes de l'entité. Les champs marqués sensibles dans le schéma sont masqués sans `view_sensitive_instance`.

## 6. Tableau des activités

| Code | Activité | Acteur | Entrées | Sorties | Règles métier | Événement |
|------|----------|--------|---------|---------|---------------|-----------|
| A01 | Créer la définition | Administrateur des circuits | Nom, code, description | Définition en brouillon | `manage_definition` ; code unique par entité | — |
| A02 | Définir le formulaire | Administrateur | Champs typés, obligatoires, options | Schéma JSON | Types fermés ; pas de script ; validation à la publication | — |
| A03 | Ajouter les étapes | Administrateur | Nom, approbateur (personne ou unité) | Étapes ordonnées | Au moins une étape ; approbateur actif ; ordre contigu | — |
| A04 | Vérifier la cohérence | Système | Définition | Validation ou erreurs | Approbateur dans l'entité ; circuit non vide | — |
| A05 | Publier la version | Administrateur | Définition validée | Version publiée, active | Version immuable ; nouvelle version pour modifier | `workflow.definition_published` |
| A06 | Choisir un circuit | Demandeur | Liste des circuits actifs | Circuit sélectionné | Circuit actif de l'entité | — |
| A07 | Saisir le formulaire | Demandeur | Valeurs | Demande en brouillon | Champs obligatoires ; types validés | — |
| A08 | Soumettre | Demandeur | Formulaire rempli | Demande envoyée | Demandeur ≠ approbateur de chaque étape | — |
| A09 | Valider les valeurs | Système | Schéma, valeurs | Valeurs valides ou erreurs | Validation serveur ; aucun code exécuté | — |
| A10 | Afficher les erreurs | Système | Erreurs de validation | Formulaire annoté | Retour au demandeur, aucune donnée perdue | — |
| A11 | Attribuer la référence | Système | Demande validée | Référence `WF-AAAA-NNNN` | Séquence par entité et année, verrouillée | — |
| A12 | Activer l'étape 1 | Système | Demande, première étape | Étape `pending` | Approbateur actif ; journal | `workflow.step_activated` |
| A13 | Créer la tâche de l'approbateur | Système | Étape, approbateur | Tâche 12 | `source_type = workflows.step` ; échec journalisé | — |
| A14 | Ouvrir la demande | Approbateur | Demande | Détail et formulaire | Champs sensibles masqués sans droit | — |
| A15 | Refuser une décision non autorisée | Système | Utilisateur, étape | Erreur 403 | Étape courante ; approbateur désigné ou unité | — |
| A16 | Refuser l'auto-approbation | Système | Demandeur, étape | Erreur 403 | Séparation des tâches | — |
| A17 | Approuver l'étape | Approbateur | Décision, commentaire | Étape approuvée | Une seule décision ; étape courante | `workflow.step_approved` |
| A18 | Saisir le motif de rejet | Approbateur | Motif | Motif validé | Obligatoire, non vide | — |
| A19 | Rejeter la demande | Approbateur | Motif | Demande rejetée | Rejet définitif ; tâche terminée | `workflow.rejected` |
| A20 | Activer l'étape suivante | Système | Étape approuvée | Étape suivante `pending` | Séquentiel ; approbateur actif | `workflow.step_activated` |
| A21 | Créer la tâche suivante | Système | Étape suivante | Tâche 12 | Même règle que A13 | — |
| A22 | Approuver la demande | Système | Dernière étape approuvée | Demande `approved` | Aucune étape restante | `workflow.approved` |
| A23 | Terminer la tâche | Système | Étape décidée | Tâche terminée | `tasks.complete_task` ; échec journalisé | — |
| A24 | Annuler la demande | Demandeur | Demande en cours | Demande `cancelled` | Demandeur uniquement ; motif obligatoire | `workflow.cancelled` |
| A25 | Saisir le motif d'annulation | Demandeur | Motif | Motif validé | Obligatoire, non vide | — |
| A26 | Confirmer l'annulation | Demandeur | Demande, motif | Demande annulée | Statut `submitted` ou `in_progress` | — |
| A27 | Annuler la tâche courante | Système | Étape en attente | Tâche annulée | `tasks.cancel_task` ; échec journalisé | — |
| A28 | Journaliser | Système | Action, acteur | Ligne d'audit | Journal immuable | — |
| A29 | Consulter « À approuver » | Approbateur | Demandes en attente | Liste | Étape courante = utilisateur ou son unité | — |
| A30 | Filtrer les étapes | Système | Utilisateur, unité | Liste filtrée | Périmètre entité et unité | — |
| A31 | Consulter « Mes demandes » | Demandeur | Demandes du demandeur | Liste | Toutes ses demandes, tous statuts | — |
| A32 | Afficher statut et historique | Demandeur | Demande | Fiche et historique | Historique complet | — |
| A33 | Consulter toutes les demandes | Auditeur / direction | Filtres | Liste | `view_all` | — |
| A34 | Consulter l'historique complet | Auditeur / direction | Demande | Historique | Journal immuable | — |

## 7. Points de vigilance

- **A08/A09** : la validation du formulaire doit être identique à la publication (même schéma, mêmes règles), sinon une demande peut être acceptée puis refusée à l'étape suivante.
- **A12/A20** : la création de tâche est un effet de bord ; elle ne doit jamais bloquer la soumission ou l'approbation. Une tâche annulée manuellement ne décide pas l'étape.
- **A16** : la séparation des tâches est vérifiée à la soumission **et** à chaque décision, pour couvrir un changement d'affectation.
- **A05** : le versionnement évite qu'une modification de circuit change le sens d'une demande déjà soumise.
- **A29/A33** : les listes doivent filtrer par entité et par périmètre, jamais par une simple recherche côté client.


## 9. v0.2 — Routage d'une décision (RG06, RG08, RG09, RG13)

```mermaid
flowchart TD
  subgraph AG["Personne qui décide"]
    B01["B01 Ouvrir la tâche"] --> B02["B02 Cocher la liste de contrôle"]
    B02 --> B03{"Approuver ou refuser ?"}
  end
  subgraph SYS["Système"]
    B03 -- Refuser --> R1{"Motif donné ? (P08)"}
    R1 -- Non --> B03
    R1 -- Oui --> FIN1(("Demande refusée ⚡"))
    B03 -- Approuver --> C1{"Points obligatoires cochés ?"}
    C1 -- Non --> B02
    C1 -- Oui --> C2["Chercher la sortie : condition vraie, sinon défaut, sinon étape suivante"]
    C2 --> C3{"Étape suivante ?"}
    C3 -- Non --> FIN2(("Demande approuvée ⚡"))
    C3 -- Oui --> C4["Affecter : personne / unité / poste / supérieur / demandeur / externe"]
    C4 --> C5{"Affecté absent avec délégation active ?"}
    C5 -- Oui --> C6["Tâche au délégué (acting_for)"]
    C5 -- Non --> C7["Tâche à l'affecté, échéance en jours ouvrés"]
    C6 --> E1((⚡ step.activated))
    C7 --> E1
  end
```

## 10. v0.2 — Décision par une personne externe (RG14)

```mermaid
flowchart TD
  X01["Étape affectée à une adresse externe"] --> X02["Émettre un lien : jeton aléatoire, seul son hachage est gardé, P04 heures"]
  X02 --> X03["La personne ouvre /workflows/decision/<jeton>"]
  X03 --> X04{"Jeton connu, non utilisé, non expiré ?"}
  X04 -- Non --> X05["Refus RG14"]
  X04 -- Oui --> X06["Décision enregistrée, jeton consommé"] --> X07["Routage (§ 9)"]
```

## 11. v0.2 — Relances et escalades, chaque nuit (RG15)

```mermaid
flowchart TD
  N01["workflows_daily"] --> N02{"Tâche en attente depuis ≥ P02 jours et pas relancée aujourd'hui ?"}
  N02 -- Oui --> N03["Relance : tâche de rappel dans 12 Tâches ⚡ step.reminder"]
  N02 -- Non --> N04{"Échéance dépassée de ≥ P03 jours ouvrés et pas encore escaladée ?"}
  N03 --> N04
  N04 -- Oui --> N05["Escalade vers l'unité au-dessus ⚡ step.overdue"]
  N04 -- Non --> N06["Rien"]
```

## 12. v0.2 — Déclencheurs (RG16, RG17)

```mermaid
flowchart TD
  T01["Un événement est publié sur le bus"] --> T02{"Profondeur d'enchaînement ≤ P07 ?"}
  T02 -- Non --> T03["Arrêt, exécution journalisée « boucle »"]
  T02 -- Oui --> T04["Déclencheurs actifs écoutant cet événement"]
  T04 --> T05{"Conditions (toutes / une) vraies et aucune exclusion ?"}
  T05 -- Non --> T06["Exécution journalisée « ignoré »"]
  T05 -- Oui --> T07{"Action"}
  T07 -- start_workflow --> T08["Demande créée et soumise"]
  T07 -- create_task --> T09["Tâche dans 12 Tâches"]
  T07 -- log --> T10["Journal seulement"]
  T08 --> T11["Exécution journalisée avec le résultat, compteur +1"]
  T09 --> T11
  T10 --> T11
```
