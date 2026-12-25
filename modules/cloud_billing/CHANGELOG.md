# Changelog — 124 Facturation Omni Cloud

Format : [Keep a Changelog](https://keepachangelog.com/fr/1.1.0/), versions [SemVer](https://semver.org/lang/fr/).

## [0.1.0] — 2026-11-29

Première version, construite avec le skill omni-module-builder (pipeline complet, docs/01 à 07).

### Ajouté
- Offres, prix, remises, TVA configurable (19,25 % par défaut au Cameroun), essai de 30 jours.
- Abonnements : changement d'offre au prorata immédiat à la hausse, au cycle suivant à la baisse ; facturation d'usage (jetons IA, stockage).
- Factures à numérotation sans trou, avoirs pour correction, renouvellement automatique.
- Cinq moyens de paiement : Stripe, Flutterwave, CinetPay, PayPal, virement ; notifications idempotentes par identifiant d'événement ; un paiement n'est validé que sur notification vérifiée ou contrôle serveur.
- Relances à 3, 7 et 14 jours, suspension en lecture seule à 21 jours (`OMNI_EDITION=cloud`), résiliation à 90 jours.
- Remboursements, transferts, écran Opérateur `/billing/admin`, espace client `/billing`, relais PDF des factures.
- Commandes `billing_run` et `billing_defaults`, contrôles C01–C02, traductions.
- Tests : 18 (services 93 %).

### Sécurité
- Aucune donnée de carte ne transite ni n'est stockée chez Omni.
- Les cinq passerelles sont validées contre des simulations locales fidèles ; la validation sur comptes réels reste à faire.
