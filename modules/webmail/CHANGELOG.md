# Changelog — 138 Messagerie électronique

## 0.1.1 — 23/12/2026
- Événements `message.received`, `message.sent`, `message.failed`, `duplicate.found`, `account.failed` déclarés sur le bus.
- Add-on `webmail_mail_registry` (e-mail → courrier arrivé de 116).

## 0.1.0 — 23/12/2026
Première version, reprise de Shelve (`email_accounts`, `email_messages`, `email_attachments`, `email_tags`,
`email_duplicates`).

- Comptes IMAP/SMTP (SSL/TLS ou STARTTLS ; non chiffré seulement si P05 l'autorise ; domaines de serveurs
  autorisés P06), mot de passe chiffré (Fernet, `omni.core.secrets`) et jamais renvoyé par l'API.
- Boîtes personnelles et partagées, délégués avec ou sans droit d'envoi.
- Synchronisation incrémentale par UID (bibliothèque standard `imaplib`), dossiers standards créés d'office.
- Doublons détectés par Message-ID ou empreinte, mis de côté pour décision (importer quand même / ignorer).
- Conversations reconstituées (In-Reply-To, References, objet normalisé).
- HTML nettoyé avant affichage (scripts, cadres, formulaires, gestionnaires d'événements, URL `javascript:`).
- Pièces jointes conservées avec empreinte SHA-256, plafond P03.
- Règles de tri à l'import (déplacer, étiqueter, marquer lu).
- Brouillons, réponse, réponse à tous, transfert avec pièces, envoi `smtplib`, file d'attente avec reprises
  espacées (5, 10, 20 min…) puis échec après P04 tentatives.
- Tableau de bord à 6 indicateurs, commande `webmail_sync` (toutes les 5 min, `--daily` purge la corbeille).
- 16 tests contre un faux serveur IMAP/SMTP en mémoire.
