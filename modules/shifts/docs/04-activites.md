# 04 — Activités du module 78

```mermaid
flowchart TD
  subgraph Administrateur
    A01[Installer les valeurs par défaut] --> A02[Types de quart, postes, équipes, cycles, besoins]
  end
  subgraph Planificateur
    A03[Créer le planning de l'unité] --> A04{Mode}
    A04 -- Cycle --> A05[Générer depuis équipe + cycle]
    A04 -- Copie --> A06[Copier une semaine]
    A04 -- Import --> A07[Importer un CSV, simulation d'abord]
    A04 -- Manuel --> A08[Ajouter des quarts]
    A05 & A06 & A07 & A08 --> A09[Contrôler RG01–RG11]
    A09 --> D1{Bloquant ? ⚙ P10}
    D1 -- Oui --> A08
    D1 -- Non --> A10[Publier]
  end
  A10 --> E1((⚡ shifts.published / N01))
  subgraph Employé
    E1 --> A11[Consulter Mon planning, iCalendar]
    A11 --> A12[Demander un échange ⚙ P03]
  end
  subgraph Collègue
    A12 --> D2{Accepte ?}
  end
  subgraph Responsable
    D2 -- Oui --> D3{Approuve ? SoD1}
    D3 -- Oui --> E2((⚡ shifts.swapped / N05))
  end
  subgraph RH
    A13[Verrouiller la période] --> E3((⚡ shifts.locked → paie))
  end
  H1((hr.exit_confirmed / hr.contract_suspended)) --> A14[Annuler les quarts futurs] --> E4((⚡ shifts.changed / N02))
```

| Code | Activité | Acteur | F | Règles | Paramètres | Service | Événement |
|------|----------|--------|---|--------|------------|---------|-----------|
| A01 | Installer les défauts | Admin | F17 | — | — | `defaults.install` | — |
| A03 | Créer un planning | Planificateur | F05 | RG15 | P01, P11 | `roster.create_roster` | — |
| A05 | Générer | Planificateur | F07 | RG01–RG11 | — | `roster.generate` | — |
| A06 | Copier une semaine | Planificateur | F08 | idem | — | `roster.copy_week` | — |
| A07 | Importer | Planificateur | F15 | idem | — | `interop.import_shifts` | — |
| A08 | Affecter / modifier / annuler | Planificateur | F06 | RG01–RG14 | P05–P10 | `add_shift`, `update_shift`, `cancel_shift` | `shifts.changed` |
| A09 | Contrôler | Planificateur | F09 | RG01–RG11 | P04–P10 | `rules.check`, `roster.violations` | — |
| A10 | Publier | Planificateur | F10 | — | — | `roster.publish` | `shifts.published` |
| A11 | Consulter | Employé | F12, F14 | — | — | `roster.my_shifts`, `interop.to_ics` | — |
| A12 | Échanger | Employé, collègue, responsable | F11 | RG12, RG13 | P03 | `swap.*` | `shifts.swapped` |
| A13 | Verrouiller / rouvrir | RH, admin | F10 | RG14 | — | `roster.lock`, `roster.reopen` | `shifts.locked` |
| A14 | Réagir aux évènements RH | Système | F16 | — | — | `handlers.on_exit`, `on_suspension` | `shifts.changed` |
| A15 | Rappeler les plannings non publiés | Système | F10 | — | P02 | `scheduled.run_daily` | `shifts.alert` |
