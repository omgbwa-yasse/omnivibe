# Marchés publics (`public_tenders`, module 148)

L'entreprise suit les avis d'appel d'offres, décide d'y répondre, prépare un dossier complet, dépose son offre dans les délais, puis suit le marché obtenu jusqu'à la réception définitive.

- **Veille** : avis saisis ou importés, lots, acheteurs, alertes par mots.
- **Réponse** : grille go ou no go, pièces avec échéance, bordereau des prix et marge, groupement, cautions, contrôle de complétude, dossier .zip.
- **Coffre** : attestations, références et CV réutilisables, avec alerte avant expiration.
- **Résultat** : ouverture des plis, motif de perte, recours et dernier jour pour l'envoyer.
- **Marché** : ordres de service, avenants, décomptes, pénalités, réceptions.

Requiert Contacts (9). Add-ons : `public_tenders_office`, `public_tenders_projects`, `public_tenders_sales`, `public_tenders_contracts`.

Les taux et délais du Cameroun sont livrés « à vérifier » : comparez-les aux textes en vigueur. Tâche quotidienne : `python manage.py public_tenders_daily`. Documentation : `docs/`.
