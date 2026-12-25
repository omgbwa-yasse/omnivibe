# Guide d'administration — 134 Helpdesk

## Ordre de configuration
1. Activer le module puis lancer `helpdesk_defaults` : 8 catégories, 4 règles SLA générales, 8 types de matériel.
2. Donner une **équipe** (unité) à chaque catégorie (C04) : les techniciens de cette unité voient ses tickets.
3. Ajuster les règles SLA (délai de prise en charge et de résolution, par priorité et éventuellement par catégorie ;
   la règle spécifique à une catégorie l'emporte sur la règle générale).
4. Attribuer les droits : `helpdesk.submit` à tous ; `handle` aux techniciens ; `assign` aux responsables du support ;
   `manage_assets`, `manage_licenses` au gestionnaire du parc ; `report`, `admin` aux responsables.

## Paramètres
| Code | Clé | Défaut | Effet |
|------|-----|--------|-------|
| P01 | `numbering.ticket_pattern` | `HD-{YYYY}-{SEQ:5}` | Numéro des tickets (remise à zéro annuelle) |
| P02 | `numbering.asset_pattern` | `{TYPE}-{SEQ:5}` | Étiquette du matériel (`{TYPE}` = préfixe du type) |
| P03 | `ticket.auto_close_days` | 7 | Ticket résolu clos automatiquement après N jours |
| P04 | `ticket.reopen_days` | 14 | Délai pendant lequel le demandeur peut rouvrir |
| P05 | `sla.default_resolution_hours` | 72 | Délai si aucune règle SLA ne s'applique |
| P06 | `license.expiry_alert_days` | 30 | Alerte avant expiration d'une licence |
| P07 | `ticket.create_task` | Non | Crée une tâche (module 12) à l'attribution |
| P08 | `ticket.satisfaction` | Oui | Demande une note de 1 à 5 à la clôture |

## Configurations types
- **Petite structure** (1 technicien) : une seule équipe pour toutes les catégories, P07 non.
- **Structure moyenne** : équipes « Poste de travail » et « Réseau / serveurs », P07 oui pour suivre la charge dans Tâches.
