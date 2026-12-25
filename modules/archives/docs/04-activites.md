# 14 Archivage — Étape 4 : diagrammes d'activités

Statut : validé (29/11/2026).

```mermaid
flowchart TD
  subgraph AR[Archiviste]
    A01[A01 Créer / modifier une rubrique du plan<br/>code, intitulé, durée, sort final] --> E1((⚡ filing_plan.changed))
    A02[A02 Vérifier la configuration<br/>plan, règles, stockage]
    A08[A08 Lister les documents éligibles au sort final]
    A08 --> D2{Sort final}
    D2 -- Détruire --> A09[A09 Détruire : fichiers effacés,<br/>notice et empreinte gardées] --> E9((⚡ document.destroyed))
    D2 -- Conserver --> A10[A10 Conserver définitivement] --> E10((⚡ document.kept))
  end
  subgraph AG[Agent]
    A03[A03 Déposer un document dans une rubrique<br/>type et taille vérifiés, empreinte calculée] --> E3((⚡ document.filed))
    A04[A04 Ajouter une version] --> E4((⚡ document.versioned))
    A05[A05 Modifier la notice<br/>titre, date, rubrique, confidentialité] --> E5((⚡ document.updated))
    A06[A06 Clôturer : la durée de conservation démarre] --> E6((⚡ document.closed))
  end
  subgraph TOUS[Postes habilités]
    A07[A07 Rechercher, consulter, télécharger<br/>chaque téléchargement est journalisé]
  end
```

| Code | Activité | Acteur | Règles | Événement |
|------|----------|--------|--------|-----------|
| A01 | Gérer le plan de classement | `manage_plan` | Code unique par entité ; parent de la même entité ; une rubrique avec documents ne se supprime pas (désactivation) | `filing_plan.changed` |
| A02 | Liste de contrôle | Tous | Plan ≥ 1 rubrique active ; chaque rubrique active a une durée et un sort final ; stockage accessible en écriture | — |
| A03 | Déposer | `add_document` | Archivage configuré ; rubrique active de l'entité ; fichier ≤ 20 Mo, type autorisé (contenu vérifié) ; SHA-256 | `document.filed` |
| A04 | Nouvelle version | `change_document` | Document actif ; mêmes contrôles de fichier ; numéro de version + 1 | `document.versioned` |
| A05 | Modifier la notice | `change_document` | Document actif | `document.updated` |
| A06 | Clôturer | `change_document` | Document actif ; calcule `disposal_due_on` = clôture + durée | `document.closed` |
| A07 | Consulter, télécharger | `view_document` (+ `view_confidential_document`) | Confidentiel masqué sans droit ; téléchargement journalisé ; impossible après destruction | — |
| A08 | Éligibles | `dispose_document` | Clôturés dont l'échéance est atteinte | — |
| A09 | Détruire | `dispose_document` | Clôturé, échéance atteinte, sort `destroy` ou `review` ; motif ; fichiers effacés | `document.destroyed` |
| A10 | Conserver définitivement | `dispose_document` | Clôturé, échéance atteinte, sort `keep` ou `review` | `document.kept` |
