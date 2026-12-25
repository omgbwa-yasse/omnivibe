# Changelog — 10 Calendrier

## [0.1.0] — 2026-11-29

Première version, construite avec le skill omni-module-builder à 11 étapes (docs/01 à 07).

### Ajouté
- **Calendriers** : personnels (créés automatiquement), d'unité et d'entité ; couleur, visibilité, désactivation sans événement à venir.
- **Événements** : journée entière, lieu, catégorie, provisoire ou confirmé, public ou privé. Stockés en UTC, saisis et affichés dans le fuseau de l'entité (P11).
- **Invitations** : participants internes et externes ; réponses accepter / refuser / provisoire avec commentaire, modifiables jusqu'au début.
- **Changement d'horaire** : les réponses « accepté » et « provisoire » repassent à « invité ».
- **Chevauchements** : vérification avant l'enregistrement, politique avertir ou bloquer (P08).
- **Rappels** : délais par défaut (P02) et rappels personnels, bandeau des rappels dus, acquittement nominatif.
- **Confidentialité** : un événement privé apparaît comme « Occupé » dans l'API, les conflits et les exports ; droit explicite `view_private`.
- **Export iCalendar** (RFC 5545) d'un événement ou d'une période (P12).
- **Rapports** R01 (activité des calendriers) et R02 (réponses aux invitations).
- **Anonymisation** des participants externes après P13 jours (RG15, commande `calendar_anonymise`).
- **Configuration par le moteur du noyau** :
  - 13 paramètres et 4 contrôles C01–C04 ;
  - liste de valeurs « Catégories d'événement » : 6 valeurs livrées par entité, suppression refusée si utilisée.
- **Écrans** : agenda (jour, semaine, mois, liste ; événements qui se chevauchent placés côte à côte), fiche, formulaire avec vérification des disponibilités, gestion des calendriers, rapports.
- **Données de démonstration** `seed_calendar_demo`.
- **Tests** : 43 tests (services couverts à 99 %, API à 98 %) et 3 parcours web.

### Écarts avec le cadrage, validés à l'étape 3
- Fuseau par entité dès le MVP (P11).
- Politique de chevauchement paramétrable (P08).
- Droits `view_private`, `report` et `admin` ajoutés.

### Limites connues
- Les notifications N01–N05 et l'envoi email / SMS des rappels (N06) attendent le module 5. En attendant :
  - les invitations en attente apparaissent dans l'agenda (filtre « Où je suis invité », pastille •) ;
  - les rappels dus s'affichent dans le bandeau de l'agenda.
- Le planificateur (Celery) n'est pas branché : `calendar_anonymise` est à lancer par cron.
