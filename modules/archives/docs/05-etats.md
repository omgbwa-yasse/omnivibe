# 14 Archivage — Étape 5 : diagramme d'états

Statut : validé (29/11/2026).

```mermaid
stateDiagram-v2
  [*] --> active : A03 file
  active --> active : A04 new version / A05 update
  active --> closed : A06 close
  closed --> destroyed : A09 destroy (échéance atteinte)
  closed --> kept : A10 keep (échéance atteinte)
  destroyed --> [*]
  kept --> [*]
```

| De | Vers | Action | Permission | Condition | Événement |
|----|------|--------|------------|-----------|-----------|
| — | active | file | `add_document` | Archivage configuré | `document.filed` |
| active | active | add_version, update | `change_document` | — | `document.versioned`, `document.updated` |
| active | closed | close | `change_document` | — | `document.closed` |
| closed | destroyed | destroy | `dispose_document` | `disposal_due_on` ≤ aujourd'hui ; sort `destroy` ou `review` ; motif | `document.destroyed` |
| closed | kept | keep | `dispose_document` | `disposal_due_on` ≤ aujourd'hui ; sort `keep` ou `review` | `document.kept` |

**Interdit (testé)** : modifier, versionner ou clôturer un document non actif ; détruire ou conserver un document actif, avant l'échéance, ou contre le sort final de sa rubrique ; télécharger un document détruit ; déposer tant que l'archivage n'est pas configuré ; supprimer par l'API.
