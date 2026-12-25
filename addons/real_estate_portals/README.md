# Portails immobiliers

Flux des annonces publiées pour les portails, et leurs demandes de contact reçues comme pistes.

- Flux privé par portail : XML au format Trovit (lu par Trovit, Mitula, Nestoria et la plupart des agrégateurs) ou JSON. Seuls les biens publiés sous mandat actif sortent.
- Demandes de contact : `POST /api/v1/real_estate_portals/leads/<jeton>` en JSON (reference, name, email, phone, message, external_id). Le contact est retrouvé par email ou téléphone, sinon créé ; une piste du module 69 s'ouvre.
- Les photos ne sont pas dans le flux : le module 69 n'en garde pas encore.
- Chaque portail a ses propres règles d'intégration : vérifier le format attendu avec lui avant la mise en ligne.
