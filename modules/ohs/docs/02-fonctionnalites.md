# 128 SST — Étape 2 : fonctionnalités

| Code | Fonctionnalité | Priorité | Service |
|---|---|---|---|
| F01 | Sites et zones | Doit | `references.save_reference`, `save_zone` |
| F02 | Évaluer un risque (document unique) | Doit | `risks.save_hazard` |
| F03 | Réévaluer, archiver, exporter le document unique | Doit | `risks.save_hazard`, `archive_hazard`, `register` |
| F04 | Déclarer un incident (tout salarié) | Doit | `incidents.report_incident` |
| F05 | Victimes et témoins | Doit | `add_victim`, `update_victim`, `add_witness` |
| F06 | Enquête et arbre des causes | Doit | `start_investigation`, `save_investigation` |
| F07 | Déclaration réglementaire, clôture, classement | Doit | `declare`, `close_incident`, `dismiss_incident` |
| F08 | Actions correctives et préventives | Doit | `actions.add_action`, `sync_from_task` |
| F09 | EPI : remise, accusé, renouvellement, restitution | Doit | `ppe.issue`, `acknowledge`, `give_back` |
| F10 | Inspections à grille | Doit | `inspections.plan`, `record`, `cancel` |
| F11 | Permis de travail | Doit | `permits.request_permit`, `approve`, `reject`, `close`, `cancel` |
| F12 | Indicateurs (TF, TG, jours sans accident) | Doit | `reports.kpis` |
| F13 | Tâche quotidienne et alertes | Doit | `scheduled.run_daily` |
| F14 | Configuration | Doit | API `config` |
| F15 | Valeurs par défaut | Doit | `defaults.install` |
| F16 | Pièces jointes (incident, risque, inspection) | Doit | `attachments.add`, `can_read`, `remove` |

## Règles de gestion

| Code | Règle | Paramètre |
|---|---|---|
| RG01 | Code unique par entité dans chaque liste ; un code existant est mis à jour | — |
| RG02 | Gravité et probabilité de 1 à 4 ; les deux niveaux résiduels ensemble ou aucun | — |
| RG03 | Date de réévaluation = date d'évaluation + P06 mois | P06 |
| RG04 | Risque élevé si (résiduel ou brut) ≥ P07 ; signalé s'il n'a aucune action ouverte | P07 |
| RG05 | Date d'incident pas dans le futur | — |
| RG06 | Accident avec arrêt, de trajet, maladie, mortel : échéance de déclaration = date + P04 heures | P04 |
| RG07 | Victime : salarié de l'entité ou personne nommée | — |
| RG08 | Arbre des causes : identifiants uniques, parent existant, aucune boucle | — |
| RG09 | Déclaration : nature déclarable, salarié blessé saisi, numéro obligatoire, date entre l'accident et aujourd'hui | — |
| RG10 | Clôture : déclaré si déclarable, conclusions saisies (sauf presque-accident ou situation dangereuse), aucune action ouverte | — |
| RG11 | Un incident ne se supprime jamais ; classement sans suite motivé, impossible après déclaration | — |
| RG12 | Une action vient d'un seul incident, risque ou inspection ; échéance par défaut P12 | P12 |
| RG13 | L'action suit sa tâche (terminée, annulée, rouverte) | — |
| RG14 | EPI actif de l'entité, taille dans la liste de l'équipement ; renouvellement calculé | — |
| RG15 | Inspection : tous les points répondus (conforme, non conforme, sans objet) | — |
| RG16 | Permis : durée ≤ durée du type ou P10, intervenants de l'entité ou entreprise extérieure | P10 |
| RG17 | Le demandeur n'approuve pas son propre permis | — |
| RG18 | Habilitations des intervenants valides au début et à la fin du permis (module 129) | P11 |
| RG19 | Toutes les précautions du type cochées à l'approbation | — |
| RG20 | Une pièce « médicale » n'est lue et déposée qu'avec ohs.view_medical ; invisible des autres | — |
| RG21 | Pièce jointe : responsable HSE sur un dossier ouvert, ou déclarant tant que l'incident est « déclaré » ; 20 Mo max., types contrôlés ; les pièces d'un incident clos ne se retirent plus | — |

## Notifications

| Code | Événement | Destinataires |
|---|---|---|
| N01 | Incident déclaré | Responsables HSE, chef du site |
| N02 | Enquête confiée | Enquêteur |
| N03 | Déclaration à faire sous 24 h ou en retard | Responsables HSE |
| N04 | Risques à réévaluer | Responsables HSE |
| N05 | EPI à renouveler (préavis P08) | Responsables HSE |
| N06 | Action confiée ou en retard | Responsable de l'action, HSE |
| N07 | Inspection planifiée | Inspecteur |
| N08 | Permis à approuver, permis approuvé | Approbateurs, demandeur |

## Rapports

| Code | Rapport | Droits |
|---|---|---|
| R01 | Document unique (écran, CSV et PDF) | ohs.view |
| R02 | Indicateurs annuels et mensuels | ohs.report ou ohs.manage |

## Droits par défaut

| Action | Salarié | Chef de site | Responsable HSE | Administrateur SST |
|---|---|---|---|---|
| Déclarer un incident | ✓ | ✓ | ✓ | — |
| Voir registres et listes | — | ✓ | ✓ | ✓ |
| Enquêter, évaluer, EPI, inspections, actions | — | — | ✓ | — |
| Voir lésions et arrêts | — | — | ✓ | — |
| Approuver un permis | — | ✓ | — | — |
| Indicateurs | — | ✓ | ✓ | — |
| Listes et paramètres | — | — | — | ✓ |

Le salarié voit ses propres déclarations et ses EPI, et accuse réception de ses EPI.
