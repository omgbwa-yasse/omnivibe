# 5 Notifications — spécification fonctionnelle

Statut : **livré** (29/11/2026), version 0.1.0.

## Cadrage

- **Type** : module du noyau, requis : 2 Utilisateurs.
- **Problème** : les modules livrés (9, 10, 12, 14, 116) produisent des événements que personne ne voyait passer : imputation, affectation, invitation, annulation.
- **MVP** : canal in-app et copie par courriel. SMS, WhatsApp et push sont des add-ons prévus.
- **Hypothèse** : les modèles de texte personnalisables attendent le module 121 Moteur de documents ; les libellés sont fixes et traduits.

## Fonctionnalités

| Code | Fonctionnalité | Activité |
|------|----------------|----------|
| F01 | Créer les notifications à partir des événements du bus, selon les règles | A01 |
| F02 | Envoyer une copie par courriel (P01) | A02 |
| F03 | Marquer une notification comme lue, en l'ouvrant | A03 |
| F04 | Tout marquer comme lu | A04 |
| F05 | Purger les notifications lues anciennes (P03) | A05 |
| F06 | Consulter ses notifications, compteur des non lues dans la barre | A06 |
| F07 | Désactiver certains types de notification (P02) | — |

## Règles de gestion

| Code | Règle |
|------|-------|
| RG01 | Une notification par destinataire ; l'auteur de l'action n'est jamais notifié. |
| RG02 | Les règles lisent seulement les données de l'événement et la structure organisationnelle (affectations actives) : aucun import d'un autre module. |
| RG03 | Une tâche créée par le système depuis un autre objet ne notifie pas : l'objet source l'a déjà fait. |
| RG04 | Une panne de notification ou de courriel n'annule jamais l'action métier (déjà validée). |
| RG05 | Chacun ne voit et ne marque que ses propres notifications. |
| RG06 | La purge ne supprime que les notifications lues depuis plus de P03 jours. |
| RG07 | Le texte est traduit à l'affichage (type + paramètres) ; le titre enregistré sert de secours. |

## États

Une notification est **non lue** (`read_at` vide) puis **lue**. Pas de retour à « non lue ».

## Classe

`Notification` : entité, destinataire, type (`kind`), événement, titre, paramètres, lien, objet (type, id), créée le, lue le, envoyée par courriel le. Index sur (destinataire, lue le). Aucun champ sensible : le titre ne reprend jamais l'objet d'un courrier ni le titre d'un événement privé.

## Configuration

| Code | Clé | Défaut | Portée |
|------|-----|--------|--------|
| P01 | `channels.email` | non | organisation, entité, utilisateur |
| P02 | `muted` | aucun | organisation, entité, utilisateur |
| P03 | `retention_days` | 90 | organisation, entité |

C01 (non bloquant) : si le courriel est activé, un serveur SMTP doit être configuré.

## Droits

`notifications.admin` : paramètres du module. Consulter ses notifications ne demande aucun droit.
