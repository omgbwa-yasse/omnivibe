# 10 Calendrier — Étape 4 : diagrammes d'activités

Statut : **validé** (29/11/2026). Référence : `docs/01-cadrage.md`.

Légende : `⚡` = événement publié sur le bus après commit ; les appels aux autres modules passent uniquement par leurs interfaces publiques ou par événement.

## 1. Organiser un événement (A01–A04)

```mermaid
flowchart TD
  subgraph ORG["Organisateur"]
    A01["A01 Saisir l'événement"] --> D1{"Dates valides ?"}
    D1 -- Non --> A01
    D1 -- Oui --> A02["A02 Vérifier les chevauchements"]
    A03["A03 Inviter les participants"] --> A04["A04 Publier l'événement"]
  end
  subgraph SYS["Système"]
    A02 --> D2{"Chevauchement ?"}
    D2 -- Oui --> A02b["Signaler le conflit"] --> A03
    D2 -- Non --> A03
    A04 --> E1((⚡ calendar.event_created))
  end
  subgraph PAR["Participants"]
    E1 --> A05["A05 Recevoir l'invitation (processus 2)"]
  end
```

Règles : le titre est obligatoire, la fin doit être postérieure au début, le fuseau est celui de l'entité. Un chevauchement est signalé mais n'empêche pas l'enregistrement en MVP. Les participants internes doivent être des comptes actifs de l'entité ; les externes sont saisis en texte libre.

## 2. Répondre à une invitation (A05–A07)

```mermaid
flowchart TD
  subgraph PAR["Participant"]
    A07["A07 Consulter le détail"] --> A05["A05 Ouvrir l'invitation"]
    A05 --> D1{"Événement annulé ?"}
    D1 -- Oui --> A05b["Afficher l'annulation"]
    D1 -- Non --> D2{"Réponse ?"}
    D2 -- Accepter --> A06["A06 Accepter"]
    D2 -- Refuser --> A06b["A06 Refuser"]
    D2 -- Provisoire --> A06c["A06 Marquer provisoire"]
    A06 --> E1((⚡ calendar.invitation_answered))
    A06b --> E1
    A06c --> E1
  end
```

Règles : la réponse est nominative et modifiable jusqu'au début de l'événement. Un événement privé n'est visible en détail que par l'organisateur et les participants invités ; les autres ne voient que le créneau « occupé ».

## 3. Modifier ou annuler un événement (A08–A10)

```mermaid
flowchart TD
  subgraph ORG["Organisateur"]
    A08["A08 Modifier l'événement"] --> A10["A10 Contrôler le droit"]
    A09["A09 Annuler l'événement"] --> A10
  end
  subgraph SYS["Système"]
    A10 --> D1{"Organisateur ou droit ?"}
    D1 -- Non --> A10b["Refuser (403)"]
    D1 -- Oui --> D2{"Action ?"}
    D2 -- Modifier --> A08b["Vérifier les chevauchements"] --> E1((⚡ calendar.event_updated))
    D2 -- Annuler --> A09b["Saisir le motif"]
    A09b --> D3{"Motif renseigné ?"}
    D3 -- Non --> A09b
    D3 -- Oui --> E2((⚡ calendar.event_cancelled))
  end
```

Règles : seul l'organisateur, ou un porteur de `change_event` / `cancel_event`, peut modifier ou annuler. L'annulation exige un motif et n'efface jamais l'événement. Les participants sont informés par l'événement.

## 4. Consulter l'agenda et traiter les rappels (A11–A13)

```mermaid
flowchart TD
  subgraph USR["Utilisateur"]
    A11["A11 Consulter son agenda"] --> D1{"Vue ?"}
    D1 -- Personnelle --> A11b["Agenda personnel"]
    D1 -- Unité --> A12["A12 Consulter l'agenda d'unité"]
    D1 -- Entité --> A12b["Consulter l'agenda d'entité"]
    A11b --> A13["A13 Traiter les rappels dus"]
    A12 --> A13
    A12b --> A13
    A13 --> D2{"Rappel dû ?"}
    D2 -- Oui --> A13b["Afficher le rappel"] --> A13c["Acquitter le rappel"]
    D2 -- Non --> A13d["Fin"]
  end
  subgraph SYS["Système"]
    A13c --> A13e["Journaliser l'acquittement"]
  end
```

Règles : les événements privés des autres apparaissent seulement comme « occupé ». Les rappels sont calculés à l'ouverture (pas de planificateur en MVP) et l'acquittement est nominatif. L'envoi email/SMS attend le module 5.

## 5. Administrer les calendriers (A14–A15)

```mermaid
flowchart TD
  subgraph ADM["Gestionnaire de calendrier"]
    A14["A14 Créer un calendrier"] --> D1{"Type ?"}
    D1 -- Unité --> A14b["Choisir l'unité"]
    D1 -- Entité --> A14c["Calendrier d'entité"]
    A14b --> A14d["Définir visibilité et couleur"]
    A14c --> A14d
    A14d --> A14e["Publier le calendrier"]
    A15["A15 Modifier un calendrier"] --> A15b["Changer visibilité ou couleur"]
  end
  subgraph SYS["Système"]
    A14e --> E1((⚡ calendar.calendar_created))
    A15b --> A15c["Journaliser"]
  end
```

Règles : `manage_calendar` est requis. Un calendrier d'unité est rattaché à une unité de l'entité ; un calendrier d'entité est unique. Les calendriers ne sont jamais supprimés, seulement désactivés.

## 6. Tableau des activités

| Code | Activité | Acteur | Entrées | Sorties | Règles métier | Événement |
|------|----------|--------|---------|---------|---------------|-----------|
| A01 | Saisir l'événement | Organisateur | Calendrier, titre, début, fin, lieu, visibilité | Événement en brouillon | Titre obligatoire ; fin > début ; fuseau de l'entité ; description sensible | — |
| A02 | Vérifier les chevauchements | Système | Créneau, participants | Liste des conflits | Signalé, non bloquant en MVP | — |
| A03 | Inviter les participants | Organisateur | Comptes internes, externes en texte | Invitations | Participants de l'entité ; externes en texte libre | — |
| A04 | Publier l'événement | Organisateur | Événement validé | Événement confirmé | Enregistrement atomique ; journal d'audit | `calendar.event_created` |
| A05 | Ouvrir l'invitation | Participant | Notification, agenda | Détail de l'événement | Événement privé : invités et organisateur seulement | — |
| A06 | Répondre à l'invitation | Participant | Accepter, refuser, provisoire | Réponse enregistrée | Réponse nominative ; modifiable jusqu'au début | `calendar.invitation_answered` |
| A07 | Consulter le détail | Participant | Événement | Fiche | Lieu, description, participants | — |
| A08 | Modifier l'événement | Organisateur | Événement, changements | Événement mis à jour | Organisateur ou `change_event` ; conflits re-vérifiés | `calendar.event_updated` |
| A09 | Annuler l'événement | Organisateur | Événement, motif | Événement annulé | Motif obligatoire ; participants informés | `calendar.event_cancelled` |
| A10 | Contrôler le droit | Système | Utilisateur, événement, action | Autorisation ou refus | Organisateur, participant ou droit explicite | — |
| A11 | Consulter son agenda | Utilisateur | Période, vue | Événements personnels | Événements privés des autres = « occupé » | — |
| A12 | Consulter l'agenda d'unité ou d'entité | Utilisateur | Unité ou entité, période | Événements partagés | Selon droits et visibilité | — |
| A13 | Traiter les rappels dus | Utilisateur | Rappels non acquittés | Rappels acquittés | Acquittement nominatif ; pas d'envoi email en MVP | — |
| A14 | Créer un calendrier | Gestionnaire de calendrier | Nom, type, unité, couleur | Calendrier | `manage_calendar` ; un calendrier par type et propriétaire | `calendar.calendar_created` |
| A15 | Modifier un calendrier | Gestionnaire de calendrier | Calendrier, changements | Calendrier mis à jour | Visibilité et couleur ; pas de suppression | — |

## 7. Points de vigilance

- **A02/A08** : le chevauchement est une alerte, pas une règle bloquante ; la réservation de salles (add-on) introduira un blocage.
- **A05** : la visibilité « privé » ne doit jamais laisser filtrer le titre ou la description dans l'API.
- **A13** : sans planificateur, un rappel n'est visible qu'à l'ouverture de l'agenda ; à remplacer par une tâche Celery avec le module 5.
- **A14** : les calendriers personnels sont créés à la première utilisation, sans passer par `manage_calendar`.
