# 138 Messagerie électronique

Client de messagerie intégré à Omni : on y rattache des boîtes existantes (personnelles ou de service) par
IMAP/SMTP, on lit, trie, étiquette, répond et envoie sans quitter l'application.

- Dépendances : aucune (bibliothèque standard Python : `imaplib`, `smtplib`, `email`).
- Écrans : `/apps/webmail`. API : `/api/v1/webmail/...`.
- Tâche planifiée : `python manage.py webmail_sync` toutes les 5 minutes ; `--daily` une fois par nuit.
- Sécurité : définir `OMNI_SECRETS_KEY` en production (contrôle C01), sinon la clé dérive de `SECRET_KEY`.
- Tests : `OMNI_ENABLED_MODULES=webmail python -m pytest modules/webmail -q` (aucun réseau : faux serveur).
- Add-on : `addons/webmail_mail_registry` (enregistrer un e-mail comme courrier arrivé dans 116 Correspondances).

Documentation : `docs/01-cadrage.md`, `docs/02-fonctionnalites.md`, `docs/03-configuration.md`,
`docs/05-etats.md`, `docs/06-classes.md`, `docs/api.md`, `docs/administration.md`, `docs/utilisateur.md`,
`docs/recette/`.
