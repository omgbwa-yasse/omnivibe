# 77 Interventions terrain — Cadrage

| # | Information | Décision |
|---|-------------|----------|
| 1 | Module | 77 Interventions terrain, identifiant `field_service` (catégorie Opérations) |
| 2 | Type | Module transversal (installation, dépannage, entretien chez le client) |
| 3 | Problème | Interventions notées sur papier, techniciens envoyés deux fois au même créneau, pas de preuve de passage ni de signature, heures et pièces non facturées. Objectifs : aucun double rendez-vous, 100 % des interventions avec rapport et signature (ou absence constatée), taux de résolution au premier passage mesuré |
| 4 | Utilisateurs | Demandeur (commercial, service client), planificateur (dispatch), technicien (mobile, navigateur), responsable du service |
| 5 | Requis | 9 Contacts (le client). Facultatif : 37 Tableaux de bord (indicateurs), 12 Tâches non utilisé |
| 6 | Add-ons | Facultatifs : `field_service_stock` (sortie de stock des pièces), `field_service_billing` (facture depuis `field_service.intervention_closed`), `field_service_contracts` (contrats et visites périodiques), `field_service_maintenance` (lien vers un équipement du module 35) |
| 7 | Contraintes | Données personnelles du client (adresse, téléphone) visibles seulement par les intervenants ; signature = image horodatée liée à l'intervention ; géolocalisation seulement au pointage, jamais en continu |
| 8 | MVP | Sites clients, types d'intervention, techniciens et compétences, interventions (demande, planification, trajet, arrivée, rapport, liste de contrôle, pièces, signature, visite manquée, validation, annulation), planning par jour et par technicien, vue mobile du technicien, rapports. **Hors périmètre** : optimisation des tournées, suivi GPS continu, mode hors-ligne, facturation (add-on) |
| 9 | Volumes | 5 à 200 techniciens, 20 à 2 000 interventions par jour et par entité |

Hypothèse : la vue technicien est une page web adaptée au téléphone, utilisée en ligne. Le hors-ligne est écarté du MVP (S30) et pourra venir avec une application progressive.
