# 10 Calendrier — Étape 1 : cadrage

Statut : **validé** (29/11/2026). Aucun code existant : le module n'existe pas encore.

## 1. Récapitulatif

| # | Information | Valeur retenue |
|---|-------------|----------------|
| 1 | Module | 10 Calendrier, identifiant `calendar` |
| 2 | Type | Module transversal (Collaboration). Aucune dépendance hors noyau |
| 3 | Problème résolu | Les rendez-vous sont dispersés dans les agendas personnels, les doublons et les oublis sont fréquents, et rien n'est partagé au niveau de l'unité ou de l'entité |
| 3 | Utilisateurs | Tout agent (son agenda), responsable d'unité (agenda de l'unité), secrétariat (agendas partagés, salles plus tard), direction (agenda de l'entité) |
| 4 | Modules requis | Aucun hors noyau (profondeur 0) |
| 5 | Add-ons | Facultatifs (catalogue § 15) : synchro Google/Outlook, visioconférence, réservation de salles. Récurrence proposée en add-on (à confirmer) |
| 6 | Contraintes | Données personnelles (agenda, participants, lieux) ; confidentialité des événements privés ; fuseau horaire de l'entité |
| 7 | Périmètre MVP | Voir § 2 |

## 2. Périmètre MVP

**Inclus** :

- calendriers **personnels**, **d'unité** et **d'entité**, avec couleur et visibilité ;
- événement : titre, description, début et fin (fuseau de l'entité), journée entière, lieu, organisateur, participants internes, participants externes en texte libre, visibilité (public / privé), état (provisoire / confirmé / annulé) ;
- invitations et réponses des participants (accepté / refusé / provisoire) ;
- vues jour, semaine et mois ; « Mon agenda », agenda d'unité, agenda d'entité ;
- **détection de chevauchement** signalée à la création et à la modification (non bloquante pour les personnes en MVP) ;
- **rappels** : délais stockés (15 min, 1 h, 1 jour…), liste des rappels dus, acquittement par utilisateur ; l'envoi email/SMS est reporté au module 5 Notifications ;
- historique des créations, modifications et annulations (journal d'audit).

**Add-on livré avec** : aucun. Les add-ons du catalogue restent facultatifs et seront développés après le module, sur demande.

**Exclus** : récurrence (add-on proposé), synchronisation Google/Outlook, visioconférence, réservation de salles, disponibilité « libre/occupé » entre entités, pièces jointes (module 14 Archivage), envoi de rappels par email/SMS (module 5).

## 3. Décisions prises par défaut (à corriger si besoin)

1. **Droits** : `calendar.view_event` (son agenda et les calendriers partagés), `calendar.add_event`, `calendar.change_event` (ses événements ; ceux des autres avec droit), `calendar.cancel_event`, `calendar.manage_calendar` (créer et modifier les calendriers d'unité et d'entité). Les invitations et réponses ne demandent pas de droit supplémentaire.
2. **Visibilité** : un événement **privé** n'expose aux autres que le créneau « occupé » ; l'organisateur et les participants invités voient le détail. Un événement public est visible par tous les agents de l'entité.
3. **Chevauchement** : signalé, non bloquant en MVP. La réservation de salles (add-on) bloquera les conflits de salle.
4. **Fuseau** : stockage en UTC, affichage dans le fuseau de l'entité (`TIME_ZONE` pour l'instant, champ par entité plus tard).
5. **Rappels** : stockés en minutes avant le début ; pas de tâche Celery en MVP ; l'API expose les rappels dus et l'interface les affiche. L'acquittement est nominatif.
6. **Participants** : internes = comptes utilisateurs de l'entité ; externes = champ texte libre (nom, email), pour ne pas dépendre de 9 Contacts.
7. **Pas de suppression** : un événement est annulé (avec motif), jamais effacé.
8. **Clé UUID** (`OmniModel`), comme 9, 12, 14 et 116.
9. **Calendrier par défaut** : chaque utilisateur a un calendrier personnel créé à la première utilisation ; les calendriers d'unité et d'entité sont créés par un porteur de `manage_calendar`.

## 4. Hypothèses

- H1. Un événement appartient à un seul calendrier ; un calendrier appartient à une personne, une unité ou l'entité.
- H2. Un agent voit son agenda personnel, les calendriers d'unité dont il est membre et les événements publics de l'entité.
- H3. Seul l'organisateur (ou un porteur de `change_event` / `cancel_event`) modifie ou annule un événement ; un participant peut seulement répondre.
- H4. Les rappels ne sont pas envoyés tant que le module 5 Notifications n'est pas installé ; l'interface affiche les rappels dus.
- H5. Un événement peut chevaucher un autre en MVP ; le conflit est affiché, pas interdit.

## 5. Points ouverts

1. **Récurrence** : add-on `calendar_recurrence` ou fonction du MVP ? (recommandé : add-on, pour garder le MVP simple).
2. **Détail des agendas personnels** : les collègues doivent-ils voir le détail des événements publics des agendas personnels, ou seulement le créneau « occupé » ? (proposé : détail des événements publics, « occupé » pour les privés).
3. **Salles** : la réservation de salles est un add-on ; faut-il un modèle `Room` partagé avec 11 Rendez-vous, ou propre au calendrier ?
4. **Synchronisation Google/Outlook** : add-on OAuth, gestion des conflits et des suppressions ; à cadrer séparément.
