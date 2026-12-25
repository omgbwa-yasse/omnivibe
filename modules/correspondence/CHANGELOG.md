# Changelog — 116 Correspondances

Format : [Keep a Changelog](https://keepachangelog.com/fr/1.1.0/), versions [SemVer](https://semver.org/lang/fr/).

## [Non publié] — 2026-11-29

### Ajouté
- **Accusé de réception** d'un courrier entrant (PDF), produit par le module 121 Moteur de documents ; modèle `correspondence_receipt` adaptable par entité ; l'objet d'un courrier confidentiel est masqué sans droit.

## [0.3.0] — 2026-11-29

Reprise selon le skill à 11 étapes : configuration par le moteur commun du noyau.

### Ajouté
- Paramètres P01/P02 (formats de numérotation, verrouillés dès le premier courrier de l'année) et P03 (délai par défaut, 15 jours, 0 = aucun).
- Contrôles de configuration C01 (unité destinataire) et C02 (formats valides) ; droit `correspondence.admin`.
- `docs/03-configuration.md` ; documents renumérotés (04-activités, 05-états, 06-classes, 07-traçabilité).

### Modifié
- La numérotation passe par les séquences du noyau ; la migration `0002_core_sequences` reprend les compteurs (`MailCounter` supprimé, retour arrière possible). Les numéros existants ne changent pas.
- Un courrier entrant enregistré sans échéance reçoit désormais l'échéance date + P03.

## [Non publié] — 2026-11-29

### Ajouté
- **Accusé de réception** d'un courrier entrant (PDF), produit par le module 121 Moteur de documents ; modèle `correspondence_receipt` adaptable par entité ; l'objet d'un courrier confidentiel est masqué sans droit.

## [0.2.1] — 2026-11-29

### Modifié
- Suit le passage de 9 Contacts à l'UUID : `correspondent_id` est un UUID (API et migration `0001` régénérée).
- Un courrier ne peut plus viser un contact archivé (enregistrement, réponse, correction).
- Le serializer d'historique vient du noyau (`omni.core.serializers`).

## [Non publié] — 2026-11-29

### Ajouté
- **Accusé de réception** d'un courrier entrant (PDF), produit par le module 121 Moteur de documents ; modèle `correspondence_receipt` adaptable par entité ; l'objet d'un courrier confidentiel est masqué sans droit.

## [0.2.0] — 2026-11-29

Mise aux normes du skill omni-module-builder (pipeline complet, docs/01 à 05).

### Ajouté
- Couche `services/` : une fonction par activité (A01–A10), transitions verrouillées (`select_for_update`).
- États `dismissed` (classer sans suite, motif obligatoire) ; `closed_at`.
- API DRF avec schéma OpenAPI : une action `POST` par transition (`assign`, `due-date`, `start`, `answer`, `close`, `dismiss`), `history`, `allowed_actions` dans la fiche.
- Droits par poste `correspondence.*` (périmètre entité ou unité, interdiction explicite) ; masquage de l'objet et du résumé des courriers confidentiels.
- Journal d'audit de chaque action ; événements `mail.started`, `mail.closed`, `mail.dismissed`, publiés après commit.
- Commande `seed_correspondence_demo` ; traductions françaises (gettext).
- Tests : 71 (services, transitions interdites, droits, cloisonnement, événements, API, N+1, migrations) + 5 parcours web Playwright.

### Modifié
- `Mail` hérite de `OmniModel` : **clé primaire UUID**, `created_by`, `updated_by`.
- `status`, `number`, `date`, `direction` ne sont plus modifiables par l'API ; une réponse (A07) est rattachée à l'unité qui l'a rédigée.
- Adresse de l'API : `/api/v1/mails` devient `/api/v1/correspondence/mails`.
- Manifeste renommé `omni_manifest.yaml`, complété (droits, add-ons, outils MCP).

### Notes de migration
- **Rupture** : la clé primaire passe d'un entier à un UUID. La migration `0001_initial` a été régénérée : les données de la version 0.1.0 (développement uniquement) ne sont pas reprises. Recréer les données avec `seed_correspondence_demo`.
- Les clients doivent s'authentifier (`POST /api/v1/auth/login`, puis `Authorization: Token …`).

## [Non publié] — 2026-11-29

### Ajouté
- **Accusé de réception** d'un courrier entrant (PDF), produit par le module 121 Moteur de documents ; modèle `correspondence_receipt` adaptable par entité ; l'objet d'un courrier confidentiel est masqué sans droit.

## [0.1.0] — 2026-11-29

Première version : modèle `Mail`, numérotation par entité, sens et année, API générique, écrans du registre.
