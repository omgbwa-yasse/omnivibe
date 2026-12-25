# Module 77 — Interventions terrain (`field_service`)

Planifie et suit les interventions chez les clients : demande, planning par technicien sans double réservation, journée mobile du technicien, pointage d'arrivée, liste de contrôle, pièces, signature du client avec empreinte, visites manquées, validation et lignes facturables.

- **Requis** : 9 Contacts (le client).
- **Facultatifs** : 37 Tableaux de bord (indicateurs). Add-ons prévus : stock, facturation, contrats, lien maintenance.
- **Installation** : ajouter `field_service` à `OMNI_ENABLED_MODULES`, `python manage.py migrate`, puis `python manage.py field_service_defaults --entity <id>`.
- **Tâche planifiée** : `field_service_daily` (9 h).

## API (`/api/v1/field/…`)
| Méthode | Chemin | Rôle |
|---------|--------|------|
| GET/POST | `interventions` | Liste (filtres `entity`, `state`, `status`, `priority`, `technician`, `customer`, `scope`, `q`), demande |
| GET | `interventions/{id}` | Fiche (champs personnels masqués selon RG10) |
| POST | `interventions/{id}/schedule`, `start-travel`, `arrive`, `complete`, `fail-visit`, `validate`, `cancel` | Transitions |
| GET | `interventions/{id}/history` | Journal |
| GET | `planning?entity=&day=` | Planning du jour et file d'attente |
| GET | `my-day?day=` | Journée du technicien |
| GET/POST/PATCH | `sites` | Sites clients |
| GET | `customer-sites?entity=&customer=` | Sites d'un client pour le formulaire de demande |
| POST | `technicians`, `types` | Techniciens, types |
| GET | `references?entity=` | Types, motifs, techniciens, droits de l'utilisateur |
| GET | `reports/{activity,service,times,parts}` | R01–R04 |

## Interface publique
`services.interventions.request_intervention(actor=, entity_id=, customer_id=, type_id=, title=, site_id=|site=, source=, system=True)`.

## Événements
Voir [docs/07-tracabilite.md](docs/07-tracabilite.md).

## Documentation
Spécifications `docs/01` à `docs/07`, [administration](docs/administration.md), [utilisateur](docs/utilisateur.md), [recette](docs/recette/).
