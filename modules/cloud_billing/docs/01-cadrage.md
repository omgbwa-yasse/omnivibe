# 124 Facturation Omni Cloud — Étape 1 : cadrage

Statut : **à valider** (29/11/2026).

## Récapitulatif

| # | Information | Décision |
|---|-------------|----------|
| 1 | Module | 124 Facturation Omni Cloud (`cloud_billing`) |
| 2 | Type | Module du noyau, **édition Cloud uniquement** (absent de l'édition Community) |
| 3 | Problème et objectifs | Vendre et encaisser les abonnements Omni Cloud : offres, essais, modules et add-ons à la carte, usage (IA, MCP, stockage, SMS), factures, paiements par **plusieurs prestataires configurables**. Objectifs : 0 facture sans paiement rapproché ou relancé ; suspension automatique et réversible des impayés ; changement de prestataire sans toucher au code |
| 4 | Utilisateurs | Opérateur Omni Cloud (offres, prix, prestataires, remises) ; administrateur client (abonnement, moyens de paiement, factures) ; comptabilité de l'opérateur (exports) ; partenaires revendeurs (commissions, version suivante) |
| 5 | Modules requis | 3 Registre (activation des modules par client), 121 Documents (factures PDF, numérotation légale), 5 Notifications. Les compteurs d'usage viennent des modules (8 IA, 14 stockage…) par événements |
| 6 | Add-ons | Un **add-on par prestataire** (décision 3) ; facultatifs : `billing_partners` (commissions), `billing_einvoicing` (facture électronique selon le pays) |
| 7 | Contraintes | PCI DSS (aucune donnée de carte ne transite ni n'est stockée chez Omni : pages ou champs hébergés par le prestataire) ; authentification forte des paiements par carte (3-D Secure) ; mentions légales et numérotation sans trou des factures (OHADA, lois nationales) ; TVA ou taxes selon le pays ; devises (XAF, XOF, CAD, EUR, USD…) |
| 8 | MVP | Offres et prix multi-devises, essais gratuits, abonnement mensuel / annuel, modules et add-ons à la carte, quotas, usage mesuré, factures et avoirs, paiement en ligne et par mobile money, prélèvement récurrent quand le prestataire le permet, relances, suspension et réactivation, portail de facturation du client. **Hors MVP** : commissions des partenaires, place de marché payante, facture électronique nationale |
| 9 | Volumes | 100 à 10 000 organisations clientes ; quelques milliers de factures par mois |

## Décision structurante (utilisateur, 29/11/2026)

**Plusieurs moyens de paiement configurables, au moins 4 prestataires.** Architecture à **passerelles** (un add-on par prestataire, interface commune : créer un paiement, rediriger ou payer par mobile money, recevoir un webhook signé, rembourser, enregistrer un moyen récurrent). Prestataires proposés pour le MVP :

| # | Prestataire | Pourquoi | Moyens |
|---|-------------|----------|--------|
| 1 | **Stripe** | Cartes internationales, prélèvements, abonnements, Canada | Carte, 3-D Secure, prélèvement SEPA / PAD |
| 2 | **Flutterwave** | Afrique, mobile money multi-pays | Carte, MTN MoMo, Orange Money, M-Pesa… |
| 3 | **CinetPay** | Zone CEMAC / UEMOA (Cameroun, Côte d'Ivoire, Sénégal…) | Mobile money (MTN, Orange, Moov, Wave), carte |
| 4 | **PayPal** | Clients internationaux, confiance | Compte PayPal, carte |
| 5 | **Virement manuel** | Institutions qui paient sur facture | Référence de virement, rapprochement manuel par l'opérateur |

D'autres (Paystack, Campay, Monetbil, Adyen…) s'ajoutent comme add-ons sans modifier le module.

## Hypothèses

- H1. Le prix d'un abonnement = forfait par utilisateur (offre) + modules et add-ons payants + usage au-delà des quotas, moins remises ; minimum mensuel par organisation (catalogue, grille tarifaire).
- H2. Les prix sont fixés **par pays et par devise** (pouvoir d'achat local), jamais convertis à la volée.
- H3. Un paiement n'est jamais considéré comme reçu sur le seul retour du navigateur : seule la notification signée du prestataire (webhook) ou une vérification serveur fait foi.
- H4. Les identifiants des prestataires sont des secrets chiffrés, jamais renvoyés par l'API.

## Points ouverts

1. Prestataires à activer au lancement au Cameroun (proposition : CinetPay + Flutterwave + Stripe + virement).
2. Délais de relance et de suspension proposés : relances à J+3, J+7, J+14 ; suspension à J+21 (accès en lecture seule), résiliation à J+90 avec export des données.
3. Taxes : TVA camerounaise (19,25 %) appliquée selon le pays du client ; à confirmer avec un comptable.