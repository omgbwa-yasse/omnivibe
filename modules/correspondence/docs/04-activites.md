# 116 Correspondances — Étape 4 : diagrammes d'activités

Statut : validé (« finalise », 29/11/2026), avec les recommandations du cadrage.

Acteurs (postes) : **Agent du courrier**, **Chef du courrier** (secrétaire général), **Responsable d'unité**, **Directeur**.

## P1 — Courrier entrant

```mermaid
flowchart TD
  subgraph AC[Agent du courrier]
    A01[A01 Enregistrer le courrier entrant<br/>n° IN-AAAA-NNNNN attribué] --> E1((⚡ mail.registered))
    A10[A10 Corriger objet ou correspondant]
  end
  subgraph CC[Chef du courrier]
    E1 --> D1{Faut-il le traiter ?}
    D1 -- Non --> A09[A09 Classer sans suite<br/>motif obligatoire] --> E9((⚡ mail.dismissed))
    D1 -- Oui --> A03[A03 Imputer à une unité<br/>+ A05 échéance] --> E3((⚡ mail.assigned))
    A04[A04 Réimputer à une autre unité] --> E3
  end
  subgraph RU[Responsable d'unité]
    E3 --> A06[A06 Prendre en charge] --> E6((⚡ mail.started))
    E6 --> D2{Réponse écrite ?}
    D2 -- Oui --> A07[A07 Répondre<br/>courrier sortant lié OUT-…] --> E7((⚡ mail.answered))
    D2 -- Non --> A08[A08 Clôturer] --> E8((⚡ mail.closed))
    D2 -- Mauvaise unité --> A04
    E7 --> A08
  end
  subgraph DIR[Directeur / tous les postes habilités]
    A11[A11 Suivre le registre :<br/>à traiter, en retard, par unité]
    A12[A12 Consulter la fiche et l'historique]
  end
```

## P2 — Courrier sortant

```mermaid
flowchart TD
  subgraph AC[Agent du courrier ou Responsable d'unité]
    A02[A02 Enregistrer le courrier sortant<br/>n° OUT-AAAA-NNNNN] --> E2((⚡ mail.registered))
    E2 --> D1{Répond à un courrier entrant ?}
    D1 -- Oui --> A07b[L'original passe à « Répondu »<br/>voir A07] --> E7((⚡ mail.answered))
    D1 -- Non --> A08[A08 Clôturer à l'envoi] --> E8((⚡ mail.closed))
    E7 --> A08
  end
```

## Tableau des activités

| Code | Activité | Acteur | Entrées | Sorties | Règles métier | Événement |
|------|----------|--------|---------|---------|---------------|-----------|
| A01 | Enregistrer un courrier entrant | Agent du courrier | Date, correspondant, objet, canal, priorité, confidentiel, réf., résumé ; option : unité et échéance | Courrier `registered` (ou `assigned` si unité fournie), numéro IN- | Numéro par entité, sens et année, jamais réutilisé ; correspondant et unité de la même entité ; un enregistrement invalide ne consomme pas de numéro | `mail.registered` (+ `mail.assigned` si unité) |
| A02 | Enregistrer un courrier sortant | Agent du courrier, Responsable d'unité | Idem A01, sens `out` | Courrier `registered`, numéro OUT- | Idem A01 | `mail.registered` |
| A03 | Imputer à une unité | Chef du courrier | Courrier entrant, unité, échéance facultative | Statut `assigned` | Seulement depuis `registered` ; unité de la même entité | `mail.assigned` |
| A04 | Réimputer | Chef du courrier | Courrier, nouvelle unité | Statut `assigned`, nouvelle unité | Depuis `assigned` ou `in_progress` ; unité différente | `mail.assigned` |
| A05 | Fixer ou modifier l'échéance | Chef du courrier | Courrier, date | Échéance à jour | Pas avant la date du courrier ; courrier non terminé | `mail.updated` |
| A06 | Prendre en charge | Responsable d'unité | Courrier `assigned` | Statut `in_progress` | Seulement l'unité imputée (périmètre « unité ») ou un poste à périmètre « entité » | `mail.started` |
| A07 | Répondre | Responsable d'unité | Courrier entrant `assigned` ou `in_progress` + données du sortant | Sortant OUT- lié ; original `answered` | Le sortant hérite du correspondant ; l'original ne peut être répondu qu'une fois | `mail.registered` (sortant), `mail.answered` (original) |
| A08 | Clôturer | Responsable d'unité, Chef du courrier | Courrier | Statut `closed`, `closed_at` | Entrant : depuis `in_progress` ou `answered` ; sortant : depuis `registered` | `mail.closed` |
| A09 | Classer sans suite | Chef du courrier | Courrier entrant, motif | Statut `dismissed` | Depuis `registered`, `assigned`, `in_progress` ; motif obligatoire | `mail.dismissed` |
| A10 | Corriger objet, correspondant, réf., résumé, priorité, confidentialité | Agent du courrier | Courrier, champs | Champs à jour | Interdit sur `closed` et `dismissed` ; numéro, date et sens jamais modifiables | `mail.updated` |
| A11 | Suivre le registre | Tous les postes habilités | Filtres | Liste paginée | Périmètre des droits ; confidentiels masqués sans habilitation | — |
| A12 | Consulter la fiche et l'historique | Tous les postes habilités | Courrier | Fiche, actions possibles, journal | Objet et résumé masqués si confidentiel et non habilité | — |
