# 117 Affaires juridiques — Classes

```mermaid
classDiagram
  class Contact { <<module 9>> }
  class MatterType { <<OmniReferenceModel>> prefix; kind; review_days }
  class Jurisdiction { <<OmniReferenceModel>> }
  class Matter { UUID; number; type; kind; title; description; status; unit; owner; requester; members; confidential; jurisdiction; court_reference; our_role; claimed_amount; currency; risk; provision_amount; next_review_on; wanted_by; advice; outcome; outcome_amount; summary; closed_at; status_reason }
  class MatterParty { UUID; matter; contact; role; note }
  class MatterNote { UUID; matter; author; at; text; internal; automatic }
  class Hearing { UUID; matter; starts_at; jurisdiction; room; kind; status; report; postponed_to; reason }
  class DeadlineRule { code; labels; kind; duration; unit; trigger; extend_to_working_day; legal_basis; is_active }
  class Deadline { UUID; matter; rule; start_on; title; kind; due_on; owner; status; done_on; reason; last_reminder }
  class Cost { UUID; matter; kind; amount; spent_on; supplier; reference; paid }
  MatterType "1" --> "*" Matter
  Jurisdiction "0..1" --> "*" Matter
  Matter "1" --> "*" MatterParty
  Contact "1" --> "*" MatterParty
  Matter "1" --> "*" MatterNote
  Matter "1" --> "*" Hearing
  Hearing "0..1" --> "0..1" Hearing : postponed_to
  Matter "1" --> "*" Deadline
  DeadlineRule "0..1" --> "*" Deadline
  Matter "1" --> "*" Cost
  Contact "0..1" --> "*" Cost : supplier
```

| Classe | Champ | Type | Contraintes | Sensible |
|--------|-------|------|-------------|----------|
| MatterType | kind | litigation / pre_litigation / advice / regulatory | — | — |
| MatterType | review_days | entier | 0–730, vide = P07 | — |
| Matter | number | texte 30 | unique (entité, numéro) | — |
| Matter | kind | copie de la nature du type | figée à la création | — |
| Matter | confidential | booléen | RG02 | — |
| Matter | our_role | plaintiff / defendant / other | — | — |
| Matter | claimed_amount, provision_amount, outcome_amount | décimal 16,2 | ≥ 0 (RG09) | Financier |
| Matter | risk | remote / possible / probable | RG04 | Financier |
| Matter | advice | texte | obligatoire à la clôture d'un conseil (RG07) | — |
| Matter | outcome | won / lost / settled / withdrawn / advice_given / dropped | obligatoire à la clôture | — |
| MatterParty | role | opponent / our_counsel / opposing_counsel / bailiff / expert / witness / other | unique (dossier, contact, rôle) | Personnelle (via contact) |
| MatterNote | internal | booléen | caché au demandeur | Confidentielle |
| Hearing | kind | hearing / pre_trial / deliberation / expertise / mediation | — | — |
| Hearing | status | scheduled / held / postponed / cancelled | — | — |
| Deadline | kind | appeal / opposition / cassation / submission / payment / other | — | — |
| Deadline | status | open / done / dropped | — | — |
| Deadline | rule, start_on | FK DeadlineRule (PROTECT), date | facultatifs ; échéance calculée si présents | — |
| DeadlineRule | code | texte | unique par entité (T1, T11) | — |
| DeadlineRule | duration, unit | entier ≥ 1, days / working_days / months | ≤ 3650 jours ou 120 mois | — |
| DeadlineRule | extend_to_working_day | booléen | défaut oui | — |
| DeadlineRule | legal_basis, trigger | texte | — | — |
| Cost | kind | fees / court / bailiff / expert / damages / settlement / other | amount > 0 | Financier |
