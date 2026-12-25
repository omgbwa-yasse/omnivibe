# communication_meta — Configuration

| Code | Clé | Défaut | Effet |
|------|-----|--------|-------|
| P01 | whatsapp.window_hours | 24 | Fenêtre de réponse libre WhatsApp (1 à 24 heures ; la limite de Meta est 24) |
| P02 | whatsapp.read_receipts | Oui | Le client voit son message « lu » quand on lui répond |
| P03 | media.mode | copy | `copy` : copie dans Omni ; `link` : lien de Meta (expire) |

## Contrôles

| Code | Contrôle | Bloquant |
|------|----------|----------|
| C01 | Au moins un compte actif | Oui |
| C02 | Chaque compte actif a réussi son test de connexion | Oui |
| C03 | Chaque compte « meta » a vu son webhook vérifié par Meta | Non |

## Modèles de données

`MetaAccount` (compte, secrets chiffrés, clé du webhook, jeton de vérification, états), `MetaTemplate` (modèles WhatsApp synchronisés), `MetaMessage` (identifiant Meta et état de remise d'un message envoyé).
