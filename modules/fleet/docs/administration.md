# Guide d'administration — Livraisons et flotte (36)

## Ordre de configuration recommandé
1. Activer le module (`fleet` dans `OMNI_ENABLED_MODULES`), lancer `migrate` puis `python manage.py fleet_defaults` : 7 types de véhicules (avec la catégorie de permis requise et une capacité par défaut) et 6 types de documents, dont 4 obligatoires. La commande est idempotente et ne modifie jamais une valeur existante.
2. Droits : `fleet.manage` au responsable de flotte, `fleet.dispatch` aux répartiteurs, `fleet.drive` aux chauffeurs, `fleet.view` et `fleet.report` à la direction.
3. Compléter les types de documents selon le pays (licence de transport, carte de stationnement… : case « obligatoire ») et créer les zones de livraison.
4. Saisir les véhicules (`/fleet/vehicles`), puis leurs documents en vigueur : sans documents obligatoires valides, un véhicule ne peut pas partir en tournée (P08).
5. Enregistrer les chauffeurs : un chauffeur est un membre de l'entité, avec son permis, ses catégories et sa date d'expiration.
6. Planifier `python manage.py fleet_daily` chaque jour (par exemple à 6 h).

## Paramètres
| Code | Clé | Défaut | Effet |
|------|-----|--------|-------|
| P01 | `numbering.delivery_pattern` | `LIV-{YYYY}-{SEQ:5}` | Numéro des livraisons, verrouillé après la première de l'année |
| P02 | `numbering.round_pattern` | `TRN-{YYYY}-{SEQ:4}` | Numéro des tournées |
| P03 | `documents.reminder_days` | `30,7` | Rappels avant l'expiration d'un document ou d'un permis |
| P04 | `fuel.anomaly_percent` | 25 | Écart de consommation signalé par rapport à la référence |
| P05 | `deliveries.max_attempts` | 3 | Tentatives avant échec définitif |
| P06 | `services.reminder_km` | 500 | Alerte d'entretien avant l'échéance kilométrique |
| P07 | `services.reminder_days` | 15 | Alerte d'entretien avant l'échéance de date |
| P08 | `rounds.block_expired_documents` | oui | Refuser en tournée un véhicule aux documents obligatoires manquants ou expirés |
| P09 | `tracking.enabled` | oui | Lien public de suivi (`/api/v1/fleet/track/{code}`) |
| P10 | `deliveries.require_signature` | non | Signature du destinataire obligatoire |

## Contrôles « module configuré »
| Code | Contrôle | Bloquant |
|------|----------|----------|
| C01 | Gabarits de numérotation valides | Oui |
| C02 | Types de véhicules définis | Oui |
| C03 | Un véhicule disponible | Non |
| C04 | Un chauffeur actif | Non |

## Données personnelles
Nom, téléphone et adresse du destinataire, signature : visibles des seuls répartiteurs, gestionnaires et du chauffeur de la tournée ; la direction (`fleet.view`) voit le nom sans l'adresse. Le suivi public ne montre que le numéro, l'état et les dates. Les notifications ne contiennent jamais le nom ni l'adresse du destinataire.
