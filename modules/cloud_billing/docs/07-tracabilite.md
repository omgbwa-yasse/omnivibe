# 124 Facturation Omni Cloud — traçabilité et contrôle qualité

| F | Règles | Service | Endpoint | Écran | Tests |
|---|--------|---------|----------|-------|-------|
| F01 | RG01 | `install_defaults`, `price_for` | `operator/actions` (defaults) | Opérateur | `test_defaults_are_idempotent`, `test_api_*` |
| F02 | RG02 | `open_account` | `GET/POST billing/account` | Abonnement | `test_a01_*`, `test_cancel_items_*` |
| F03 | — | `subscribe` | `POST billing/subscription` | Abonnement | `test_a02_*`, `test_cancel_items_*` |
| F04 | RG06 | `change_plan` | idem (`change`) | Abonnement | `test_rg06_upgrade_pro_rata` |
| F05 | — | `set_item` | — | — | `test_a06_*`, `test_cancel_items_*` |
| F06 | — | `cancel`, `renew_due` | idem (`cancel`) | — | `test_cancel_items_*` |
| F07 | — | `record_usage`, `on_ai_usage` | événement `ai.usage_recorded` | — | `test_usage_overage_and_ai_metering` |
| F08 | RG03 | `issue_invoice`, `credit_note`, `render_invoice_pdf` | `invoices/{id}/pdf` | Factures | `test_a06_*`, `test_rg03_*`, `test_api_*` |
| F09 | — | `renew_due` | commande `billing_run` | Opérateur | `test_a02_*` |
| F10 | RG08, RG09 | `save_gateway`, `test_gateway`, `available_gateways` | `operator/gateways` | Opérateur | `test_gateway_offer_rules` |
| F11 | RG04, RG05 | `start_payment`, `confirm_return`, `handle_notification`, `apply_status` | `pay`, `payments/{id}/return`, `webhooks/{gateway}` | Abonnement | `test_stripe_*`, `test_flutterwave_*`, `test_cinetpay_*`, `test_paypal_*`, `test_browser_return_alone_never_pays` |
| F12 | RG08 | `record_transfer`, `refund` | `operator/actions` | Opérateur | `test_transfer_*`, `test_stripe_refund_*` |
| F13 | RG07 | `dunning_run`, `is_read_only`, `ReadOnlyWhenSuspended` | — | — | `test_a13_*` |

Contrôles (29/11/2026) : 18 tests, services 93 % ; ruff, mypy, migrations, dépendances, tsc, ESLint, Prettier sans erreur.

## Défaut trouvé et corrigé

Une tentative refusée par le prestataire disparaissait avec l'annulation de la transaction : elle est maintenant conservée (« échouée », motif), journalisée, et l'API répond 422.

## Points ouverts

1. **Recette avec de vrais comptes de test** des quatre prestataires : les protocoles sont vérifiés contre un serveur qui les imite, à partir de leur documentation publique.
2. Prélèvement récurrent automatique (moyen de paiement enregistré) : version suivante ; le client paie chaque facture.
3. MRR, attrition, conversion des essais ; commissions des partenaires ; facture électronique nationale.
4. Taux de TVA et mentions légales des factures : à faire valider par un comptable.