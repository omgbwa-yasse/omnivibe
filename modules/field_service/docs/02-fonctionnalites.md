# 77 Interventions terrain — Fonctionnalités

## Arbre
| Code | Fonctionnalité | Priorité |
|------|----------------|----------|
| F01 | Sites clients | Doit |
| F02 | Types d'intervention et listes de contrôle | Doit |
| F03 | Techniciens et compétences | Doit |
| F04 | Demander une intervention | Doit |
| F05 | Planifier / replanifier (affecter technicien et créneau) | Doit |
| F06 | Journée du technicien (vue mobile) : partir, arriver, terminer | Doit |
| F07 | Rapport, liste de contrôle, pièces, signature | Doit |
| F08 | Visite manquée et nouvelle planification | Doit |
| F09 | Valider (clôturer) | Doit |
| F10 | Annuler | Doit |
| F11 | Planning jour × technicien | Doit |
| F12 | Relances et rapports | Devrait |

## Fiches

### F04 — Demander
**Acteurs** : `field_service.request`. Champs : client (contact), site (du client ; créé à la volée si absent), type, objet, description, priorité (basse, normale, haute, urgente), souhaité avant (date). Numéro `{TYPE}-{YYYY}-{SEQ:5}` (P01, `{TYPE}` = préfixe du type). État « Demandée ». **Interface publique** : `request_intervention` pour les autres modules (Helpdesk, Ventes). **Critère** : quand le service client crée une demande de dépannage pour la Pharmacie du Centre, l'intervention porte le numéro DEP-2026-00001.

### F05 — Planifier
**Acteurs** : `field_service.dispatch`. Choisir le technicien et le début ; la fin = début + durée du type (modifiable). **RG02** : refus si le technicien a déjà une intervention planifiée qui chevauche (sauf P03 = oui). **RG03** : technicien actif ; s'il manque la compétence exigée par le type, refus. État « Planifiée », notification N01 au technicien. Replanifier : même action sur une intervention planifiée (N01 de nouveau ; l'ancien technicien est prévenu).

### F06 — Journée du technicien
Page « Ma journée » : interventions du jour triées par heure, adresse (lien carte), téléphone du client. **Partir** (« En route », heure de départ), **Arriver** (« Sur site », heure, position GPS si le navigateur la donne ; RG09 : si le site a des coordonnées et que l'écart dépasse P04 mètres, l'arrivée est marquée « hors site » sans être refusée).

### F07 — Terminer
Rapport obligatoire (RG04) ; réponses à la liste de contrôle, dont les points obligatoires (RG05) ; pièces (libellé, quantité, coût unitaire) ; signature du client tracée au doigt et nom du signataire si le type l'exige, ou « client absent à la fin » avec motif (RG04). L'empreinte SHA-256 du rapport, des réponses et des pièces est enregistrée avec la signature (preuve). État « Terminée », N02 au demandeur et au planificateur.

### F08 — Visite manquée
Sur place ou en route : motif (liste) et commentaire ; l'intervention revient à « Demandée », technicien et créneau effacés, compteur de passages + 1, N03 au planificateur.

### F09 — Valider
`field_service.dispatch` relit et valide : temps de trajet et de travail calculés, facturable oui/non. État « Validée » ; événement `field_service.intervention_closed` avec les lignes facturables (main-d'œuvre en heures, pièces) pour un add-on de facturation. Plus aucune modification.

### F10 — Annuler
`dispatch`, motif obligatoire, avant « Terminée ».

### F11 — Planning
Grille jour : une ligne par technicien actif, ses interventions planifiées et en cours, plus la file des demandes non planifiées triée par priorité puis date souhaitée.

### F12 — Relances
Chaque jour à 9 h : N04 au planificateur pour les interventions planifiées la veille ou avant et jamais commencées, et pour les demandes dont la date souhaitée est dépassée.

## Règles
| Code | Règle | Paramètre |
|------|-------|-----------|
| RG01 | Numéro annuel sans trou, préfixe du type | P01 |
| RG02 | Pas de chevauchement pour un technicien | P03 |
| RG03 | Technicien actif et compétent | — |
| RG04 | Rapport obligatoire ; signature ou absence motivée si le type l'exige | P05 |
| RG05 | Points obligatoires de la liste de contrôle renseignés | — |
| RG06 | Validée = figée | — |
| RG07 | Visite manquée : retour en demande, passages + 1 | — |
| RG08 | Visibilité : technicien = ses interventions ; `view`/`dispatch` = entité ou unité du technicien ; demandeur = les siennes | — |
| RG09 | Pointage hors site si écart > P04 m | P04 |
| RG10 | Données personnelles du client (téléphone, adresse) : intervenants et planificateurs seulement | — |
| RG11 | Fin par défaut = début + durée du type | P02 |

## Notifications
| Code | Événement | Destinataires |
|------|-----------|---------------|
| N01 | field_service.intervention_scheduled | Technicien (et l'ancien en cas de changement) |
| N02 | field_service.intervention_done | Demandeur, planificateurs |
| N03 | field_service.visit_failed | Planificateurs |
| N04 | field_service.intervention_late | Planificateurs |

## Rapports
| Code | Rapport | Mesure |
|------|---------|--------|
| R01 | Activité | Demandées, planifiées, terminées, validées sur la période ; par type, par technicien |
| R02 | Qualité de service | Résolution au premier passage, ponctualité (arrivée avant la fin du créneau), délai demande → fin |
| R03 | Temps | Trajet et travail moyens par type et par technicien |
| R04 | Pièces | Quantités et coûts par libellé |

## Droits
| Action | Demandeur | Technicien | Planificateur | Responsable |
|--------|-----------|------------|---------------|-------------|
| `field_service.request` | ✓ | ✓ | ✓ | ✓ |
| `field_service.execute` (ses interventions) | — | ✓ | — | — |
| `field_service.view` | — | — | ✓ | ✓ |
| `field_service.dispatch` (planifier, valider, annuler) | — | — | ✓ | ✓ |
| `field_service.manage` (sites, types, techniciens) | — | — | ✓ | ✓ |
| `field_service.report` | — | — | ✓ | ✓ |
| `field_service.admin` | — | — | — | ✓ |
