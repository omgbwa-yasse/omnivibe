# 138 Messagerie électronique — Configuration

| Code | Clé | Défaut | Effet |
|---|---|---|---|
| P01 | numbering.pattern | BAL-{SEQ:3} | Code d'un compte |
| P02 | sync_batch | 200 | Messages importés au plus par dossier et par passage |
| P03 | max_attachment_mb | 25 | Taille maximale des pièces jointes |
| P04 | send_retries | 3 | Tentatives avant échec |
| P05 | allow_unencrypted | non | Connexions non chiffrées autorisées |
| P06 | allowed_domains | (vide) | Domaines de serveurs autorisés |
| P07 | trash_days | 30 | Durée de la corbeille |
| P08 | sync_minutes | 5 | Fréquence de synchronisation |
| P09 | max_recipients | 100 | Destinataires au plus par message |

Données installées : étiquettes Important, À traiter, En attente, Traité.
Contrôle C01 : la variable `OMNI_SECRETS_KEY` est définie.
Tâches : `webmail_sync` toutes les 5 minutes ; `webmail_sync --daily` à 3 h 30.
