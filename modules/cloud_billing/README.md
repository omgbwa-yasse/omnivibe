# 124 Facturation Omni Cloud (édition Cloud)

Abonnements Omni Cloud : offres par pays et devise, essai gratuit, modules à la carte, usage mesuré (IA, stockage), factures sans trou avec avoirs, **5 moyens de paiement configurables** (Stripe, Flutterwave, CinetPay, PayPal, virement ; d'autres par add-on : `gateways/`, interface `Gateway`), relances, suspension en lecture seule et réactivation.

- **Opérateur** (administrateur de l'installation) : `/billing/admin` — prestataires, facturation de nuit, virements, avoirs.
- **Client** (`cloud_billing.manage`) : `/billing` — compte, offre, factures, paiement.
- **Sécurité** : aucune donnée de carte chez Omni ; paiement validé seulement par notification signée ou vérification serveur ; notifications idempotentes ; identifiants chiffrés.
- **Mise en route** : `python manage.py billing_defaults`, puis configurer un prestataire ; `OMNI_EDITION=cloud` ; planifier `billing_run`.

Documentation : [docs/](docs/02-fonctionnalites.md).