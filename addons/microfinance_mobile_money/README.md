# Add-on — Remboursement par paiement mobile (`microfinance_mobile_money`)

Parent : **66 Microfinance**. Requiert : **Paiements** et l'add-on **Paiement mobile**. Statut : facultatif.

- **Ce qu'il fait** : un lien MTN MoMo / Orange Money / Wave pour ce que le sociétaire doit (échéances échues et pénalités, sinon la prochaine échéance), envoyé par SMS si l'add-on SMS est là. Dès que l'opérateur confirme, le remboursement est passé sur le prêt (canal « mobile »), une seule fois. Si la Microfinance refuse (prêt soldé, montant trop élevé), la demande reste « à régulariser » avec le motif.
- **Réglages** : P01 `days_before`, P02 `auto_links` (liens envoyés chaque matin), P03 `send_sms`.
- **API** : `GET microfinance_mobile_money/requests?entity=`, `POST microfinance_mobile_money/loans/<id>/link`, `POST microfinance_mobile_money/requests/<id>/retry`.
- **Écran** : `/microfinance/mobile-money`.
- **Commande planifiée** : `python manage.py microfinance_mm_links` (7 h).
