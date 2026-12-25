# Module 117 — Affaires juridiques (`legal`)

Suit les contentieux, précontentieux, dossiers réglementaires et demandes de conseil internes : parties, équipe, audiences et renvois, délais de procédure avec rappels, frais, risque et provision (IAS 37 / SYSCOHADA), journal, clôture avec issue, agenda et rapports d'exposition.

- **Requis** : 9 Contacts.
- **Facultatifs** : 37 Tableaux de bord. Add-ons prévus : pièces (Archivage), lien Contrats (76), écriture de provision (comptabilité), secrétariat juridique.
- **Installation** : ajouter `legal` à `OMNI_ENABLED_MODULES`, `python manage.py migrate`, `python manage.py legal_defaults --entity <id>`.
- **Tâche planifiée** : `legal_daily` (7 h).

## API (`/api/v1/legal/…`)
| Méthode | Chemin | Rôle |
|---------|--------|------|
| GET/POST | `matters` | Liste (`entity`, `state`, `status`, `kind`, `risk`, `scope=mine|requested`, `q`), ouverture |
| POST | `matters/advice` | Demande de conseil |
| GET/PATCH | `matters/{id}` | Fiche (champs masqués pour un simple demandeur), mise à jour |
| POST | `matters/{id}/assign`, `members`, `suspend`, `resume`, `close`, `reopen`, `cancel` | Transitions |
| POST | `matters/{id}/notes`, `parties`, `parties/{pid}/remove` | Journal, parties |
| POST | `matters/{id}/hearings`, `hearings/{hid}/hold|postpone|cancel` | Audiences |
| POST | `matters/{id}/deadlines`, `deadlines/{did}/done|drop` | Délais |
| POST | `matters/{id}/costs`, `costs/{cid}/paid` | Frais |
| GET | `matters/{id}/history` | Journal d'audit (pas pour un simple demandeur) |
| GET | `references?entity=`, `agenda?entity=&days=`, `reports/{portfolio,exposure,costs,agenda,outcomes}` | Référentiels, agenda, R01–R05 |

## Documentation
Spécifications `docs/01` à `docs/07`, [administration](docs/administration.md), [utilisateur](docs/utilisateur.md), [recette](docs/recette/).
