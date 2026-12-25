# Connecteurs

La brique commune des liaisons vers des services extérieurs.

- Chaque add-on déclare son connecteur : `connectors.register(Connector(name, label, perm, providers, href, addon, setting))`.
- Un fournisseur (`Provider`) liste ses variables d'environnement (`env`) ; `missing()` dit celles qui manquent (noms seulement).
- `with connectors.call(name, entity_id, opération, provider=…) as note:` note l'appel dans `ConnectorCall` (durée, statut, erreur) ; les clés sont masquées.
- Écran `/connectors` : fournisseur, clés manquantes, bouton « Tester la connexion », journal.
- Démo de la vague 5 : `python manage.py seed_wave5_demo --entity 1 --user admin`.
