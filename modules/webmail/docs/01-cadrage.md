# 138 Messagerie électronique — Cadrage

Statut : **validé** (23/12/2026, « oui, valide le cadrage, finalise »).

## Objet
Lire et envoyer les e-mails des boîtes de l'organisation depuis Omni, avec boîtes partagées, tri et traçabilité.
Source : Shelve (`email_accounts`, `email_messages`, `email_attachments`, `email_tags`,
`email_message_email_tag`, `email_duplicates`). Le paquet `mails` de Shelve (courrier administratif) est déjà
couvert par 116 Correspondances.

## Acteurs
| Acteur | Rôle |
|---|---|
| Titulaire d'une boîte | Configure son compte, lit, envoie |
| Délégué | Lit une boîte partagée ; envoie si autorisé |
| Administrateur du module | Paramètres de sécurité ; voit toutes les boîtes (`view_all`), gère les comptes (`manage_account`) |
| Serveur de messagerie | IMAP (réception) et SMTP (envoi) |

## Périmètre
Inclus : comptes, délégués, dossiers, messages, conversations, pièces jointes, étiquettes, règles de tri,
doublons, file d'envoi, journal des synchronisations. Exclus (v0.1) : OAuth2 (Gmail / Microsoft 365), écriture
des marques lues vers le serveur, calendrier, enregistrement en courrier 116 (add-on prévu).

## Sous-domaines
SD01 Référentiels · SD02 Comptes · SD03 Réception · SD04 Tri et doublons · SD05 Envoi.
