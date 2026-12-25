# 7 API et intégrations — webhooks

L'API REST est servie par le noyau (`/api/v1/…`, schéma `/api/v1/schema`, documentation `/api/v1/docs`).
Ce module ajoute les **webhooks sortants** : Omni envoie les événements d'une entité à une application tierce.

## Format

`POST <url>` avec un corps JSON :

```json
{"id": "<uuid>", "event": "task.created", "occurred_at": "…", "entity_id": 1, "data": {…}}
```

En-têtes `X-Omni-Event`, `X-Omni-Delivery`, `X-Omni-Timestamp`, et :

```
X-Omni-Signature: sha256=<hex HMAC-SHA256(clé, "<timestamp>.<corps>")>
```

Le destinataire recalcule la signature avec la clé affichée à la création (ou après « Nouvelle clé »). Il refuse un horodatage trop ancien et ignore un `id` déjà reçu.

## Garanties

- Seuls les événements de **l'entité** du webhook, filtrés par la liste choisie (vide = tous).
- Les données envoyées sont celles du bus d'événements : identifiants et états, jamais de champ sensible.
- **Nouvelles tentatives** après 1 min, 5 min, 30 min, 2 h et 12 h, puis échec ; commande `python manage.py webhooks_retry` à planifier toutes les 5 minutes.
- **Sécurité** :
  - https obligatoire ;
  - toute adresse interne est refusée (réseau local, localhost, adresse de métadonnées cloud) ;
  - la connexion va à l'adresse vérifiée (pas de détournement DNS) ;
  - les redirections ne sont pas suivies ; délai de 5 s ;
  - la clé est chiffrée en base.
- Un webhook en panne ne bloque jamais l'action métier : l'envoi part en arrière-plan.

Variables : `OMNI_WEBHOOKS_ALLOW_HTTP=1` et `OMNI_WEBHOOKS_ALLOW_PRIVATE=1`, pour le développement seulement.

## API et écran

- `GET|POST /api/v1/webhooks?entity=` ; `PATCH /webhooks/{id}` ; `POST /webhooks/{id}/rotate` ; `POST /webhooks/{id}/ping` ;
  `GET /webhooks/{id}/deliveries` ; `GET /webhooks/events` (catalogue).
- Droit `api.manage_webhooks`.
- Écran **Configuration → Webhooks**.