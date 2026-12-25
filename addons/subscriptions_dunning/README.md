# Relances des abonnements (`subscriptions_dunning`)

Les factures impayées sont relancées aux jours P01 (3 et 10 par défaut) par email ou SMS, puis l'abonnement est suspendu à P02 (15 jours). Le paiement le réactive. Commande quotidienne `subscriptions_dunning_run`.

- Modules requis : Abonnements, Ventes
- Écran : `/subscriptions/dunning`
- Paramètres : voir `omni_manifest.yaml` (section Add-ons)

Activation : ajouter `subscriptions_dunning` à `OMNI_ENABLED_MODULES`, puis `manage.py migrate`.
