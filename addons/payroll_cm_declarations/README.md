# Add-on — Déclarations CNPS et DIPE (`payroll_cm_declarations`)

Parent : **Paie** (requiert le pack paie Cameroun). Statut : facultatif.

- **Ce qu'il fait** : la paie fige la DIPE à la clôture du mois ; l'add-on suit son dépôt (numéro, date), son paiement (montant, quittance), signale les échéances proches et dépassées, et produit le récapitulatif annuel par salarié (CSV) pour la DIPE annuelle et les attestations. Montant dû = retenues salariales + charges patronales (colonnes I: et E:).
- **Réglages** : P01 `warn_days` (5).
- **API** : `GET payroll_cm_declarations/board`, `GET annual` (`format=csv`), `POST declarations/<id>/file`, `POST declarations/<id>/pay`.
- **Écrans** : `/payroll/declarations`.
- **Tests** : `addons/payroll_cm_declarations/tests`.
