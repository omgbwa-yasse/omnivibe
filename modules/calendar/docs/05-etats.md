# 10 Calendrier — Étape 5 : diagrammes d'états

Statut : **validé** (29/11/2026, « finalise »). Référence : `docs/04-activites.md`.

Les états sont des énumérations fermées (`TextChoices`). Chaque transition correspond à une fonction de service et à une permission. « Événement passé » est un état calculé, pas un état stocké.

## 1. Événement (`Event`)

```mermaid
stateDiagram-v2
  [*] --> tentative: créer provisoire
  [*] --> confirmed: créer confirmé
  tentative --> confirmed: confirmer
  tentative --> cancelled: annuler
  confirmed --> cancelled: annuler
  cancelled --> [*]
  note right of cancelled
    Aucune réouverture en MVP.
  end note
```

### Transitions

| De | Vers | Déclencheur (action) | Permission | Condition | Événement |
|----|------|----------------------|------------|-----------|-----------|
| — (création) | `tentative` | A01/A04 créer provisoire | `calendar.add_event` | Dates valides ; fin > début | `calendar.event_created` |
| — (création) | `confirmed` | A01/A04 créer confirmé | `calendar.add_event` | Dates valides ; fin > début | `calendar.event_created` |
| `tentative` | `confirmed` | A04 confirmer | `calendar.change_event` (organisateur) | Début non dépassé | `calendar.event_updated` |
| `tentative` | `cancelled` | A09 annuler | `calendar.cancel_event` | Motif obligatoire | `calendar.event_cancelled` |
| `confirmed` | `cancelled` | A09 annuler | `calendar.cancel_event` | Motif obligatoire | `calendar.event_cancelled` |

### Transitions interdites

- `cancelled` → `tentative` ou `confirmed` : un événement annulé ne se rouvre pas ; il faut en créer un nouveau.
- `confirmed` → `tentative` : pas de rétrogradation en MVP.
- `tentative` ou `confirmed` → `draft` : il n'existe pas d'état brouillon persisté.
- Toute transition déclenchée par un participant : seul l'organisateur ou un porteur de `change_event` / `cancel_event` change l'état.

## 2. Invitation (`EventParticipant`)

```mermaid
stateDiagram-v2
  [*] --> invited: inviter
  invited --> accepted: accepter
  invited --> declined: refuser
  invited --> tentative: marquer provisoire
  accepted --> declined: changer
  accepted --> tentative: changer
  declined --> accepted: changer
  declined --> tentative: changer
  tentative --> accepted: changer
  tentative --> declined: changer
  accepted --> [*]: événement passé
  declined --> [*]: événement passé
  tentative --> [*]: événement passé
```

### Transitions

| De | Vers | Déclencheur (action) | Permission | Condition | Événement |
|----|------|----------------------|------------|-----------|-----------|
| — (création) | `invited` | A03 inviter | `calendar.add_event` ou `calendar.change_event` | Participant actif de l'entité | — |
| `invited` | `accepted` | A06 accepter | Participant | Avant le début | `calendar.invitation_answered` |
| `invited` | `declined` | A06 refuser | Participant | Avant le début | `calendar.invitation_answered` |
| `invited` | `tentative` | A06 marquer provisoire | Participant | Avant le début | `calendar.invitation_answered` |
| `accepted` | `declined` ou `tentative` | A06 changer | Participant | Avant le début | `calendar.invitation_answered` |
| `declined` | `accepted` ou `tentative` | A06 changer | Participant | Avant le début | `calendar.invitation_answered` |
| `tentative` | `accepted` ou `declined` | A06 changer | Participant | Avant le début | `calendar.invitation_answered` |

### Transitions interdites

- Toute réponse après le début de l'événement.
- Un participant modifie la réponse d'un autre participant.
- Un utilisateur non invité répond.
- `accepted`, `declined` ou `tentative` → `invited` : on ne « désinvite » pas une réponse ; l'organisateur retire le participant (nouvelle version de l'événement).

## 3. Calendrier (`Calendar`)

```mermaid
stateDiagram-v2
  [*] --> active: créer
  active --> inactive: désactiver
  inactive --> active: réactiver
```

### Transitions

| De | Vers | Déclencheur (action) | Permission | Condition | Événement |
|----|------|----------------------|------------|-----------|-----------|
| — (création) | `active` | A14 créer | `calendar.manage_calendar` | Nom, type et propriétaire | `calendar.calendar_created` |
| `active` | `inactive` | A15 désactiver | `calendar.manage_calendar` | Calendrier d'unité ou d'entité ; aucun événement à venir ; pas le calendrier personnel | — |
| `inactive` | `active` | A15 réactiver | `calendar.manage_calendar` | — | — |

### Transitions interdites

- Suppression d'un calendrier : il est désactivé, jamais effacé.
- Désactivation d'un calendrier personnel : il suit la vie du compte.
- Désactivation d'un calendrier qui porte encore des événements à venir : les déplacer ou les annuler d'abord.

## 4. Règles transverses

- **Annulation** : elle conserve l'événement et son historique ; les fichiers et participants restent consultables.
- **Confidentialité** : un événement `cancelled` reste visible selon sa visibilité d'origine ; un événement privé annulé ne révèle pas son titre aux autres.
- **Rappels** : un rappel d'événement annulé n'est jamais affiché ; l'acquittement d'un rappel ne change pas l'état de l'événement.
- **Chevauchement** : ce n'est pas un état ; c'est un indicateur calculé à la lecture.
