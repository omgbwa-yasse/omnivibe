# 10 Calendrier — Étape 3 : spécification de la configuration

Statut : **validé** (29/11/2026, « finalise »). Référence : `02-fonctionnalites.md`.
Tout ce qui peut varier d'un client, d'une entité ou d'un pays à l'autre est ici : paramètres (moteur du noyau `get_setting`), listes de valeurs, modèles. Aucune de ces valeurs n'est écrite en dur dans le code.

## 3.1 Paramètres

Portée : `organisation`, `entity`, `user`. Résolution : utilisateur → entité → organisation → défaut ; une valeur **imposée** à un niveau supérieur l'emporte. Modification par `calendar.admin` (niveau entité), par l'administrateur d'installation (organisation), par chacun pour ses préférences (utilisateur).

| Code | Clé | Libellé | Type | Défaut | Portée | Modifiable par | Validation | Effet | Verrouillé après usage | Section |
|------|-----|---------|------|--------|--------|----------------|------------|-------|------------------------|---------|
| P01 | `event.default_duration` | Durée par défaut d'un événement (minutes) | Durée | 60 | Organisation, entité, utilisateur | Admin, utilisateur | 5 à 1 440 | F02 étape 1 | Non | Général |
| P02 | `reminders.default` | Rappels proposés (minutes avant) | Choix multiple | [15] | Organisation, entité, utilisateur | Admin, utilisateur | Parmi 0, 5, 10, 15, 30, 60, 120, 1 440, 2 880 ; 5 au plus | F08, RG12 | Non | Notifications |
| P03 | `display.week_start` | Premier jour de la semaine | Choix | `monday` | Organisation, entité, utilisateur | Admin, utilisateur | `monday`, `sunday`, `saturday` | F07 | Non | Général |
| P04 | `display.workday_start` | Début des heures ouvrées | Heure | 07:30 | Organisation, entité | Admin | < P05 | F02 2d, F07, R01 | Non | Général |
| P05 | `display.workday_end` | Fin des heures ouvrées | Heure | 15:30 | Organisation, entité | Admin | > P04 | F02 2d, F07, R01 | Non | Général |
| P06 | `display.default_view` | Vue par défaut | Choix | `week` | Organisation, entité, utilisateur | Admin, utilisateur | `day`, `week`, `month`, `list` | F07 | Non | Général |
| P07 | `event.default_visibility` | Visibilité par défaut d'un nouvel événement | Choix | `public` | Organisation, entité, utilisateur | Admin, utilisateur | `public`, `private` | F09, RG13 | Non | Général |
| P08 | `conflicts.policy` | Chevauchements | Choix | `warn` | Organisation, entité | Admin | `warn` (avertir), `block` (bloquer) | F03, RG07 | Non | Général |
| P09 | `event.max_participants` | Participants au plus par événement | Entier | 200 | Organisation, entité | Admin | 1 à 1 000 | RG14 | Non | Général |
| P10 | `event.max_duration_days` | Durée maximale d'un événement (jours) | Entier | 31 | Organisation, entité | Admin | 1 à 366 | RG06 | Non | Général |
| P11 | `timezone` | Fuseau horaire de l'entité | Choix (fuseaux IANA) | fuseau du serveur (`Africa/Douala` pour le pack CM) | Organisation, entité | Admin | Fuseau IANA connu | RG11 | Non | Général |
| P12 | `export.ics_enabled` | Export iCalendar autorisé | Booléen | Oui | Organisation, entité | Admin | — | F11 | Non | Intégrations |
| P13 | `privacy.external_retention_days` | Conservation des coordonnées des participants externes (jours après l'événement) | Entier | 365 | Organisation, entité | Admin | 30 à 3 650 | RG15, S29 | Non | Général |

Aucun paramètre n'est verrouillé après usage : aucun ne modifie des données déjà enregistrées (P11 change l'affichage, pas les instants stockés en UTC).

## 3.2 Listes de valeurs

| Liste | Valeurs livrées | Champs | Modifiable par | Règles |
|-------|-----------------|--------|----------------|--------|
| Catégories d'événement (`EventCategory`) | Réunion, Rendez-vous, Déplacement / mission, Formation, Absence / congé, Cérémonie officielle | Code, libellé multilingue (fr, en), couleur, compte comme indisponible (oui/non), ordre, actif | `calendar.admin` | Archivable ; suppression refusée si utilisée ; « Absence / congé » compte comme indisponible (F03 1b) |

Les valeurs sont créées par une migration de données pour chaque entité existante et à la création d'une entité, traduites selon la locale. Les packs pays peuvent en ajouter (ex. « Conseil municipal » pour les collectivités).

Les états (événement, invitation, calendrier) ne sont **pas** des listes de valeurs : ce sont des énumérations fermées liées aux transitions (`05-etats.md`).

## 3.3 Séquences

Aucune : un événement n'a pas de numéro légal. Identifiant technique UUID ; UID iCalendar dérivé (`<uuid>@omni`).

## 3.4 Modèles de messages

| Modèle | Usage | Format | Variables | Modifiable par |
|--------|-------|--------|-----------|----------------|
| `calendar_invitation` | N01 | In-app, email | `{{ event.title }}`, `{{ event.start }}`, `{{ event.end }}`, `{{ event.location }}`, `{{ organizer.name }}`, `{{ link }}` | `calendar.admin` |
| `calendar_answer` | N02 | In-app | `{{ participant.name }}`, `{{ response }}`, `{{ comment }}`, `{{ event.title }}`, `{{ link }}` | `calendar.admin` |
| `calendar_rescheduled` | N03 | In-app, email | `{{ event.title }}`, `{{ old_start }}`, `{{ event.start }}`, `{{ event.end }}`, `{{ link }}` | `calendar.admin` |
| `calendar_removed` | N04 | In-app | `{{ event.title }}`, `{{ event.start }}` | `calendar.admin` |
| `calendar_cancelled` | N05 | In-app, email | `{{ event.title }}`, `{{ event.start }}`, `{{ reason }}`, `{{ author.name }}` | `calendar.admin` |
| `calendar_reminder` | N06 | In-app, email, SMS | `{{ event.title }}`, `{{ event.start }}`, `{{ event.location }}`, `{{ minutes_before }}`, `{{ link }}` | `calendar.admin` |

Les dates sont rendues dans le fuseau P11 et la langue du destinataire. L'éditeur de modèles est fourni par le module 5 ; en MVP, les textes par défaut sont dans les fichiers de traduction.

## 3.5 Éléments livrés comme modèles

- **Postes** : droits de la matrice 2.7 attachés aux postes types (agent, secrétariat, responsable d'unité, direction, administrateur du module).
- **Calendriers** : à l'activation, un calendrier d'entité « Agenda de <entité> » est proposé par l'assistant ; les calendriers personnels se créent seuls (RG01).
- **Vues** : semaine pour tous, liste sur téléphone.
- **Données de démonstration** (`seed_calendar_demo`) : calendrier d'entité de la mairie, calendriers d'unité, 20 événements sur trois semaines (conseil municipal, réunions de service, audiences du maire, un événement privé, un annulé), invitations avec réponses variées, rappels.

## 3.6 Contrôles « module configuré »

| # | Contrôle | Vérification automatique | Bloquant | Message si absent |
|---|----------|--------------------------|----------|-------------------|
| C01 | Fuseau horaire valide | P11 est un fuseau IANA connu (`zoneinfo.ZoneInfo`) | Oui | « Choisissez le fuseau horaire de l'entité. » |
| C02 | Heures ouvrées cohérentes | P04 < P05 | Oui | « Le début des heures ouvrées doit précéder la fin. » |
| C03 | Au moins une catégorie active | `EventCategory` active pour l'entité | Oui | « Activez au moins une catégorie d'événement. » |
| C04 | Calendrier d'entité créé | un calendrier `entity` actif | Non | « Créez l'agenda de l'entité pour partager les événements officiels. » |

## 3.7 Assistant de configuration

1. Contrôles bloquants C01–C03, avec correction en place.
2. Paramètres essentiels pré-remplis : fuseau (P11), heures ouvrées (P04, P05), premier jour (P03), politique de chevauchement (P08).
3. Catégories : relecture, couleurs, ajout.
4. Postes et droits : matrice 2.7 appliquée aux postes de l'entité, modifiable.
5. Agenda de l'entité (C04) : création proposée.
6. Récapitulatif et activation.

L'assistant enregistre chaque étape : il peut être repris plus tard sans rien perdre.

## 3.8 Add-ons et packs pays

| Élément | Paramètres ajoutés | Contrôles ajoutés | Effet sur les écrans |
|---------|--------------------|-------------------|----------------------|
| Add-on `calendar_recurrence` | `recurrence.max_occurrences` (défaut 365) | — | Bloc « Répétition » dans le formulaire ; choix « cet événement / tous les suivants » à la modification |
| Add-on `calendar_sync` | `sync.provider` (Google / Microsoft), identifiants chiffrés, `sync.direction` | C10 connexion testée | Bouton « Connecter mon agenda » ; import `.ics` |
| Add-on `calendar_rooms` | `rooms.booking_horizon_days` | C20 au moins une salle | Champ « Salle » ; conflit de salle toujours bloquant |
| Add-on `calendar_video` | `video.provider` | C30 connexion testée | Bouton « Ajouter une visio » |
| Pack Cameroun (`cm`) | P11 = `Africa/Douala`, P03 = lundi, P04/P05 = 07:30/15:30 (administration) | — | Jours fériés nationaux affichés (via module 4 Localisation quand il existera) |

## 3.9 Transport

Les paramètres de l'entité s'exportent et s'importent en YAML par le moteur commun (`/api/v1/config/export`, `/api/v1/config/import`, simulation avant import). Les catégories d'événement s'ajouteront à l'export avec le moteur de listes de valeurs. Toute modification de paramètre est tracée (qui, quand, ancienne et nouvelle valeur).

## Changements par rapport au cadrage validé

- **Fuseau par entité** : le cadrage prévoyait `TIME_ZONE` du serveur « pour l'instant ». Le nouveau moteur de paramètres permet P11 dès le MVP, sans ajouter de champ au modèle Entité.
- **Politique de chevauchement** : le cadrage disait « non bloquant » ; c'est désormais la valeur par défaut de P08, et une entité peut choisir de bloquer.
- **Droits ajoutés** : `calendar.view_private`, `calendar.report`, `calendar.admin`.
