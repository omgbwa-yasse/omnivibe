# 124 Facturation Omni Cloud — Étape 3 : configuration

## Réglages de l'opérateur (`BillingSettings`)

| Réglage | Défaut |
|---------|--------|
| Jours de relance après échéance | 3, 7, 14 |
| Suspension (lecture seule) | 21 jours |
| Résiliation | 90 jours |
| Délai de paiement | 15 jours |
| Format des numéros de facture | `FAC-{YYYY}-{SEQ:6}` (avoirs : `AV-{YYYY}-{SEQ:6}`) |
| Entité émettrice (en-tête des factures) | première entité |

## Données livrées (`billing_defaults`, idempotent)

| Offre | Prix (Cameroun, XAF) | Essai |
|-------|----------------------|-------|
| Cloud Essentiel | 5 000 / utilisateur / mois ; 50 000 / an | 30 jours |
| Cloud Métier | 10 000 / utilisateur / mois ; 100 000 / an | 30 jours |
| Cloud Institution | Sur devis | — |

- **Usage** : Assistant IA (500 milliers de jetons inclus, puis 10 XAF par millier), stockage d'archives (10 Go inclus, puis 500 XAF par Go).
- **Taxe** : TVA Cameroun 19,25 % (à confirmer par un comptable).

## Prestataires (écran Opérateur)

| Prestataire | Identifiants | Notifications à configurer chez lui |
|-------------|--------------|-------------------------------------|
| Stripe | `secret_key`, `webhook_secret` | `…/api/v1/billing/webhooks/stripe` (événements `checkout.session.*`) |
| Flutterwave | `secret_key`, `webhook_hash` | `…/billing/webhooks/flutterwave` + hash secret |
| CinetPay | `api_key`, `site_id` | automatique (`notify_url` envoyé à chaque paiement) |
| PayPal | `client_id`, `client_secret`, `webhook_id` | `…/billing/webhooks/paypal` |
| Virement | coordonnées bancaires (instructions) | — |

Chaque prestataire peut être limité à des pays et des devises, et fonctionne en mode test.

## Variables du serveur

- `OMNI_EDITION=cloud` : active la lecture seule des comptes suspendus.
- `OMNI_PUBLIC_API_URL` : adresse publique de l'API, pour les notifications.
- `OMNI_FRONTEND_URL` : adresse de retour du client.
- Tâche planifiée : `billing_run`, chaque nuit.

**Contrôles** : C01 au moins un prestataire actif ; C02 chaque offre active hors devis a un prix.