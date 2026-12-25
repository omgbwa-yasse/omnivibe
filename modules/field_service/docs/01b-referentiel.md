# 77 Interventions terrain — Référentiel métier

## Normes et références
| Référence | Élément | Couverture | Champ / fonction |
|-----------|---------|------------|------------------|
| EN 13306 (terminologie maintenance) | Intervention corrective / préventive, durée d'intervention, temps d'accès | Oui | `ServiceType.kind`, `travel_minutes`, `work_minutes` |
| eIDAS (règlement UE 910/2014) — signature électronique simple | Signature liée au document, horodatée, identifiant du signataire | Oui (signature simple, pas qualifiée) | `signature_image`, `signed_by`, `signed_at`, empreinte SHA-256 du rapport `report_hash` |
| RGPD / lois nationales de protection des données | Minimisation, finalité de la géolocalisation | Oui | GPS saisi au seul pointage, champs personnels masqués hors intervenants |
| ISO 9001 §8.5.1 | Maîtrise de la prestation, enregistrements | Oui | liste de contrôle, rapport, validation |

## Logiciels de référence
| Fonction |   Field Service | Salesforce Field Service | Décision |
|----------|--------------------|--------------------------|----------|
| Planning par technicien | Oui (Gantt) | Oui | Retenue : planning jour × technicien |
| Optimisation de tournées | Non | Oui | Écartée (MVP) |
| Feuille de travail / checklist | Oui | Oui | Retenue (modèle par type) |
| Signature client | Oui | Oui | Retenue |
| Pièces consommées | Oui (stock) | Oui | Retenue en saisie libre ; stock par add-on |
| Facturation | Oui | Oui | Add-on par événement |
| Hors-ligne | Partiel | Oui | Écarté (MVP) |

## Glossaire
| Terme | Définition | Nom technique |
|-------|------------|---------------|
| Intervention | Prestation chez un client à une date | `Intervention` |
| Site | Lieu d'intervention d'un client | `ServiceSite` |
| Type d'intervention | Installation, dépannage, entretien… avec sa durée, sa compétence, sa liste de contrôle | `ServiceType` |
| Technicien | Personne qui intervient, avec ses compétences | `Technician` |
| Planification (dispatch) | Affectation d'un technicien et d'un créneau | `schedule_intervention` |
| Pointage | Enregistrement de l'arrivée sur site (heure, position) | `arrive` |
| Visite manquée | Passage sans intervention (client absent, accès impossible) | `fail_visit`, `attempts` |
| Résolution au premier passage | Intervention close sans visite manquée ni nouvelle visite | indicateur |
| Liste de contrôle | Points à vérifier sur place | `ServiceType.checklist`, `Intervention.checklist_answers` |

## Liste de profondeur
| Dim. | Couverture |
|------|-----------|
| D01 Référentiels | Types d'intervention, compétences, motifs de visite manquée |
| D02 Types | `ServiceType` (durée, compétence, signature, liste de contrôle, préfixe) |
| D03 Métadonnées | Liste de contrôle par type (questions oui/non, texte, nombre) |
| D04 Entrée | Demande depuis l'écran, l'API ou un autre module (interface publique `request_intervention`) |
| D05 Vie | Planification, replanification, trajet, arrivée, rapport, validation |
| D06 Physique | Sites avec coordonnées GPS ; pièces consommées |
| D07 Numérique | Signature (image PNG, 200 Ko max) ; photos → add-on documents |
| D08 Mouvements | Déplacements du technicien (temps de trajet) |
| D09 Masse | Exclu |
| D10 Sortie | Validation (clôture), annulation motivée, aucune suppression |
| D11 Conformité | Signature horodatée avec empreinte, données personnelles masquées |
| D12 Organisation | Techniciens rattachés à une unité ; planificateur par unité |
| D13 Collaboration | Notifications au technicien et au demandeur |
| D14 Interopérabilité | Événement `intervention_closed` avec lignes facturables |
| D15 Publication | Exclu (portail client) |
| D16 Recherche | Recherche globale (numéro, client, site) |
| D17 Pilotage | R01–R04, indicateurs pour le module 37 |
| D18 Exploitation | Valeurs par défaut, tâche quotidienne (interventions non commencées) |

## Sous-domaines
| SD | Sous-domaine | Objets |
|----|--------------|--------|
| SD01 | Référentiels | ServiceType, FailureReason |
| SD02 | Ressources | Technician |
| SD03 | Clients et sites | ServiceSite (→ Contact) |
| SD04 | Interventions | Intervention, InterventionPart, Visit (historique des passages) |

## Test de profondeur
6 classes stockées. Domaine borné : stock, facturation, contrats et équipements sont des add-ons qui s'abonnent aux événements.
