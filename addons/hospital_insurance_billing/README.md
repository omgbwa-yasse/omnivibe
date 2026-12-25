# Add-on — Bordereaux des assureurs (`hospital_insurance_billing`)

Parent : **Hôpital** (requiert Ventes). Statut : facultatif.

- **Ce qu'il fait** : l'hôpital facture déjà la part de l'assureur ; l'add-on regroupe ces factures par assureur dans un bordereau, l'envoie, puis enregistre le règlement ligne par ligne (accepté en totalité par défaut, motif obligatoire en cas de rejet). Le montant accepté est encaissé sur la facture ; le rejeté reste dû et apparaît dans « Rejets à traiter ».
- **Réglages** : P01 `payment_method` (transfer).
- **API** : `GET|POST hospital_insurance_billing/claims`, `GET claims/<id>`, `POST claims/<id>/submit|settle`, `GET claims/<id>/export`.
- **Écrans** : `/hospital/claims`, `/hospital/claims/<id>`.
- **Tests** : `addons/hospital_insurance_billing/tests`.
