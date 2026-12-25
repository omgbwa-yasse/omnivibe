# 37 Tableaux de bord — États

```mermaid
stateDiagram-v2
  [*] --> Actif : create_dashboard
  Actif --> Archivé : archive_dashboard
  Archivé --> Actif : restore_dashboard
  Archivé --> [*] : delete_dashboard (privé seulement)
```

| De | Vers | Déclencheur | Permission | Condition |
|----|------|-------------|------------|-----------|
| — | Actif | create_dashboard | dashboards.use | — |
| Actif | Archivé | archive_dashboard | propriétaire ou manage_shared | RG03 |
| Archivé | Actif | restore_dashboard | idem | — |
| Archivé | supprimé | delete_dashboard | propriétaire | tableau privé ; un tableau partagé s'archive seulement |

Alerte : `armed` (condition fausse) ⇄ `triggered` (condition vraie) ; seule la transition armed → triggered notifie (RG07). Automatique (A09).

Transitions interdites : modifier les widgets d'un tableau archivé ; supprimer un tableau partagé.
