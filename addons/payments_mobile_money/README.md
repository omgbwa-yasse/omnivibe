# Paiement mobile (add-on de `payments`)

Envoie au client un lien de paiement. Le client l'ouvre sans compte Omni, choisit MTN MoMo, Orange Money ou Wave, saisit son numéro et valide sur son téléphone. Le paiement entrant est alors confirmé automatiquement.

## Parcours
1. Fiche paiement (`/payments/<id>`, entrant, en attente) → « Créer un lien de paiement ». Le lien reste valable 48 h (réglage P03).
2. Le client ouvre `/payer/<jeton>` : page publique, non indexée, limitée à 30 requêtes par minute et par IP.
3. Omni lance la demande chez l'opérateur, puis interroge son statut toutes les 4 s. Le rappel (`callback/<fournisseur>`) n'est jamais cru tel quel : Omni relit toujours le statut chez l'opérateur.
4. En cas de succès, le paiement est confirmé par le robot `omni.mobile-money`, qui n'a que le droit `payments.confirm_payment`.

## Réglages
- P01 fournisseur : `demo` (aucun argent ne circule), `mtn_momo`, `orange_money`, `wave`.
- P02 bac à sable : oui par défaut.
- P03 durée de validité du lien, en heures.

Les clés des opérateurs se mettent **uniquement** dans les variables d'environnement, jamais en base :
`OMNI_MTN_MOMO_USER`, `OMNI_MTN_MOMO_KEY`, `OMNI_MTN_MOMO_SUBSCRIPTION`, `OMNI_ORANGE_MONEY_CLIENT_ID`, `OMNI_ORANGE_MONEY_CLIENT_SECRET`, `OMNI_ORANGE_MONEY_MERCHANT_KEY`, `OMNI_WAVE_API_KEY`, `OMNI_PUBLIC_API_URL`, `OMNI_PUBLIC_WEB_URL`.

## Tâche planifiée
`mobile_money_refresh`, toutes les 2 minutes : relit les demandes en cours et fait expirer les vieux liens.
