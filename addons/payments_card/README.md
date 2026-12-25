# Paiement par carte

Le lien de paiement se paie aussi par carte, sur la page du prestataire.

- Bouton « Payer par carte bancaire » sur `/payer/<jeton>`, via `payments_mobile_money.PUBLIC_EXTRAS`.
- Omni ne voit jamais le numéro de carte : CinetPay (`OMNI_CINETPAY_API_KEY`, `OMNI_CINETPAY_SITE_ID`, montant arrondi au multiple de 5) ou Stripe Checkout (`OMNI_STRIPE_SECRET_KEY`).
- Le résultat est relu chez le prestataire (retour, notification, toutes les 2 min) ; le contenu des notifications n'est jamais cru.
