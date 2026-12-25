# 37 Tableaux de bord — Activités

```mermaid
flowchart TD
  subgraph Utilisateur
    A01[Créer un tableau] --> A02[Ajouter un widget depuis le catalogue]
    A02 --> D1{Indicateur visible et forme valide ? RG02}
    D1 -- Non --> X1[Refus 422]
    D1 -- Oui --> D2{⚙ P01 atteint ?}
    D2 -- Oui --> X2[Refus RG05]
    D2 -- Non --> A03[Widget enregistré]
    A04[Ouvrir le tableau] --> A05[Calcul de chaque widget sous ses droits RG01]
    A05 --> D3{Droit ?}
    D3 -- Non --> W1[Accès restreint]
    D3 -- Oui --> D4{Erreur du module ?}
    D4 -- Oui --> W2[Widget en erreur RG06]
    D4 -- Non --> W3[Valeur + tendance + couleur RG04]
  end
  subgraph Responsable
    A06[Partager le tableau] --> E1((⚡ dashboards.dashboard_shared))
    A07[Définir une alerte]
  end
  subgraph Système quotidien
    A08[⚙ P02 Instantanés] --> A09[⚙ P04 Évaluer les alertes]
    A09 --> D5{Faux → vrai ? RG07}
    D5 -- Oui --> E2((⚡ dashboards.alert_triggered))
    A08 --> A10[Purge ⚙ P03]
  end
```

| Code | Activité | Acteur | F | Règles | Paramètres | Service | Événement |
|------|----------|--------|---|--------|------------|---------|-----------|
| A01 | Créer un tableau | Utilisateur | F02 | — | — | `create_dashboard` | dashboards.dashboard_created |
| A02/A03 | Ajouter un widget | Utilisateur | F03 | RG02, RG03, RG05 | P01 | `add_widget` | — |
| A04/A05 | Afficher | Utilisateur | F04 | RG01, RG04, RG06 | — | `render_dashboard` | — |
| A06 | Partager | Responsable | F05 | RG03 | — | `share_dashboard` | dashboards.dashboard_shared |
| A07 | Définir une alerte | Responsable | F08 | RG01 | P04 | `create_alert` | — |
| A08 | Instantanés | Système | F07 | — | P02, P03 | `take_snapshots` | — |
| A09 | Évaluer les alertes | Système | F08 | RG07 | P04 | `evaluate_alerts` | dashboards.alert_triggered |
| A11 | Copier | Utilisateur | F05 | — | — | `copy_dashboard` | — |
| A12 | Archiver / restaurer | Propriétaire | F02 | RG03, RG08 | — | `archive_dashboard` | — |
