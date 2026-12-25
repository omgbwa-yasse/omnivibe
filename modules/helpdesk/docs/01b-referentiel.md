# 134 Helpdesk — Étape 1b : référentiel

## Matrice de conformité

| Norme | Élément | Couverture | Champ, fonction ou exclusion |
|-------|---------|------------|------------------------------|
| ITIL 4 | Gestion des incidents | Oui | `Ticket.kind = incident` |
| ITIL 4 | Demandes de service | Oui | `Ticket.kind = request` |
| ITIL 4 | Priorité = impact × urgence | Oui | `Ticket.impact`, `urgency` → `priority` (RG03) |
| ITIL 4 | Niveaux de service (SLA) | Oui | `SlaRule` : délai de réponse et de résolution par catégorie × priorité |
| ITIL 4 | Gestion des problèmes | Exclu | Version suivante (lien de tickets à un problème) |
| ITIL 4 | Gestion des changements | Exclu | Version suivante |
| ITIL 4 | Gestion des actifs IT | Oui | `Asset`, `AssetAssignment` |
| ISO/IEC 20000-1 | Enregistrement, classification, résolution, clôture | Oui | Cycle de vie du ticket |
| ISO/IEC 20000-1 | Satisfaction client | Oui | `Ticket.satisfaction` |
| ISO/IEC 19770-1 | Inventaire des logiciels et droits | Oui | `Software`, `License` |
| ISO/IEC 19770-1 | Rapprochement droits / usages | Oui | R04 conformité (postes utilisés ≤ acquis) |
| ISO/IEC 19770-2 | Étiquettes SWID | Exclu | Add-on inventaire automatique |

## Comparaison

| Fonctionnalité | GLPI | Freshservice | Omni 134 |
|----------------|------|--------------|----------|
| Tickets, catégories, SLA | Oui | Oui | Retenue |
| Commentaires internes | Oui | Oui | Retenue |
| Inventaire du parc | Oui (agent) | Oui | Retenue (saisie, import) ; agent = add-on |
| Licences et conformité | Oui | Oui | Retenue |
| Base de connaissances | Oui | Oui | Add-on |
| Problèmes, changements | Oui | Oui | Version suivante |

## Glossaire

| Terme | Nom technique |
|-------|---------------|
| Ticket (incident ou demande) | `Ticket` |
| Catégorie | `TicketCategory` |
| Règle de délai (SLA) | `SlaRule` |
| Commentaire (public / interne) | `TicketComment` |
| Type d'équipement | `AssetType` |
| Équipement du parc (poste, écran, téléphone…) | `Asset` |
| Attribution d'un équipement | `AssetAssignment` |
| Logiciel | `Software` |
| Licence | `License` |
| Poste de licence attribué | `LicenseSeat` |

## Liste de profondeur

| D | Couverture |
|---|------------|
| D01 Référentiels | Catégories, règles SLA, types d'équipement |
| D02 Types | `AssetType` (préfixe d'étiquette, est un poste de travail) ; `TicketCategory` (équipe par défaut, SLA) |
| D03 Métadonnées | Exclu : champs personnalisés via Studio (81) |
| D04 Entrée | Création de ticket par l'employé ; création et import d'équipements |
| D05 Vie | Affectation, traitement, attente, résolution, réouverture |
| D06 Physique | Emplacement en texte libre, détenteur, unité ; étiquette d'inventaire |
| D07 Numérique | Pièces jointes du noyau |
| D08 Mouvements | Attributions et restitutions d'équipements et de licences, datées |
| D09 Masse | Affectation groupée de tickets |
| D10 Sortie | Clôture, annulation ; réforme d'équipement ; licence expirée |
| D11 Conformité | Conformité des licences, clés protégées |
| D12 Organisation | Équipes = unités ; agents au périmètre de leur unité |
| D13 Collaboration | Commentaires, tâches (12) |
| D14 Interop | API REST, export CSV |
| D15 Publication | Le déclarant voit ses propres tickets (portail interne) |
| D16 Recherche | Recherche globale (122) |
| D17 Pilotage | R01–R05 |
| D18 Exploitation | `defaults.py`, tâches planifiées (clôture auto, alertes de licence) |

## Sous-domaines

| SD | Objets | Fonctions |
|----|--------|-----------|
| SD01 Référentiels | TicketCategory, SlaRule, AssetType | Délais par catégorie × priorité |
| SD02 Tickets | Ticket, TicketComment | Cycle complet, SLA, satisfaction |
| SD03 Parc | Asset, AssetAssignment | Inventaire, attribution, restitution, réforme |
| SD04 Licences | Software, License, LicenseSeat | Attribution des postes, échéances, conformité |
| SD05 Pilotage | — | R01–R05 |

Test de profondeur : D01–D18 décidées ; 10 classes, domaine de taille moyenne (support interne).
