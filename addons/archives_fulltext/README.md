# Add-on — Recherche plein texte (`archives_fulltext`)

Parent : **Archivage**. Statut : facultatif.

- **Ce qu'il fait** : le texte de la version courante de chaque document est extrait au classement et à chaque nouvelle version (texte, CSV, HTML, DOCX, ODT, XLSX, PPTX, PDF texte), sans bibliothèque externe ; la recherche respecte les droits de l'archivage (documents confidentiels compris) et alimente la recherche globale. Les scans sans couche texte demandent une reconnaissance (OCR) : hors de cet add-on. Commande `archives_fulltext_reindex [--entity N] [--force]`.
- **Réglages** : P01 `max_mb` (20).
- **API** : `GET archives_fulltext/search`, `GET stats`, `POST reindex`.
- **Écrans** : `/archives/search`.
- **Tests** : `addons/archives_fulltext/tests`.
