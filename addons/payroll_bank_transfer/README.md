# Add-on — Virements des salaires (`payroll_bank_transfer`)

Parents : **Paie** et **Trésorerie**. Statut : facultatif.

- **Ce qu'il fait** : pour une période de paie **clôturée**, un lot par canal (banque, mobile money) avec les nets à payer. Un salarié sans coordonnées est signalé. Le fichier se télécharge en CSV (`;`, Excel), CSV mobile money ou SEPA pain.001.001.03. « Marquer payé » enregistre une sortie unique en trésorerie (catégorie salaires) ; le lot est alors figé.
- **Réglages** : P01 `bank_format` (`csv` ou `sepa`), P02 `reference` (« Salaire {MM}/{YYYY} »), P03 `prefer` (canal si le salarié a les deux).
- **Droits** : `payroll.close` ; l'exécution demande aussi le droit d'enregistrer en trésorerie. Les numéros de compte sont masqués dans l'API sauf demande explicite.
- **API** : `GET payroll_bank_transfer/periods?entity=`, `POST periods/<id>/prepare`, `GET batches/<id>`, `GET batches/<id>/file[?format=sepa]`, `POST batches/<id>/execute` (`account_id`, `date`).
- **Écran** : `/payroll/transfers` (bouton « Virements des salaires » de la Paie).
- **Tests** : `pytest addons/payroll_bank_transfer --nomigrations`.
- **Démo** : `python manage.py seed_wave3_demo` (remplit les quatre écrans de la vague 3 ; relançable).
