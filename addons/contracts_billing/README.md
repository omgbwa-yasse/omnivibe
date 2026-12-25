# Facturation des contrats (`contracts_billing`)

À la signature et à chaque renouvellement, l'échéancier est tiré du contrat. Chaque échéance arrivée devient une facture (commande quotidienne `contracts_billing_run` ou bouton). La résiliation annule les échéances suivantes.

- Modules requis : Contrats, Ventes
- Écran : `/contracts/billing`
- Paramètres : voir `omni_manifest.yaml` (section Add-ons)

Activation : ajouter `contracts_billing` à `OMNI_ENABLED_MODULES`, puis `manage.py migrate`.
