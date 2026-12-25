# 116 Correspondances (`correspondence`)

Registre du courrier entrant et sortant : numéro d'ordre chronologique, imputation aux unités, prise en charge, réponse liée, clôture ou classement sans suite, suivi des délais et historique de chaque action.

- **Type** : module transversal (Collaboration), édition Community, LGPL-3.0
- **Requiert** : 9 Contacts (profondeur 1). Noyau : Organisations (unités), Utilisateurs (droits), Audit (journal).
- **Version** : 0.2.0 — voir [CHANGELOG.md](CHANGELOG.md)

## Documentation

| Étape | Document |
|-------|----------|
| 1 Cadrage | [docs/01-cadrage.md](docs/01-cadrage.md) |
| 2 Activités (A01–A12) | [docs/04-activites.md](docs/04-activites.md) |
| 3 États et transitions | [docs/05-etats.md](docs/05-etats.md) |
| 4 Classes et dictionnaire | [docs/06-classes.md](docs/06-classes.md) |
| 5 Manifeste | [omni_manifest.yaml](omni_manifest.yaml) |
| 9 Traçabilité et qualité | [docs/07-tracabilite.md](docs/07-tracabilite.md) |
| Guide utilisateur | [docs/utilisateur.md](docs/utilisateur.md) |

## Structure

```
models/        Mail (OmniModel, UUID), MailCounter
services/      une fonction par activité ou transition (register, assign, start, answer, close, dismiss…)
selectors.py   visibilité selon les droits, filtres du registre, actions possibles
api/           serializers, ViewSet DRF (une action POST par transition), routes
permissions.py codes de droits correspondence.*
events.py      événements publiés après commit
management/    seed_correspondence_demo
locale/fr/     traductions gettext
tests/         services, droits, événements, API, migrations ; e2e/ (Playwright)
```

## Configuration requise

Aucune pour le module lui-même. Pour l'utiliser, chaque poste reçoit des droits (`omni.core.models.Grant`) :

| Droit | Permet |
|-------|--------|
| `correspondence.view_mail` | Voir le registre (périmètre entité ou unité) |
| `correspondence.add_mail` | Enregistrer |
| `correspondence.change_mail` | Corriger (A10) |
| `correspondence.assign_mail` | Imputer, réimputer, fixer l'échéance |
| `correspondence.process_mail` | Prendre en charge, répondre |
| `correspondence.close_mail` | Clôturer |
| `correspondence.dismiss_mail` | Classer sans suite |
| `correspondence.view_confidential_mail` | Lire l'objet et le résumé des courriers confidentiels |

Un droit avec `deny=True` l'emporte toujours. Le périmètre `unit` limite un poste au courrier imputé à son unité.

## Démonstration

```bash
python manage.py seed_correspondence_demo            # mot de passe : omni-demo
```

Comptes : `agent` (agent du courrier), `sg` (secrétaire général), `technique` et `etatcivil` (chefs de service, limités à leur unité), `maire` (lecture seule), `admin` (superutilisateur).

## API

Schéma OpenAPI : `/api/v1/schema`, interface : `/api/v1/docs`.

| Méthode | Chemin | Activité |
|---------|--------|----------|
| GET | `/api/v1/correspondence/mails?entity=&view=open\|overdue&direction=&q=&status__in=&limit=&offset=` | A11 |
| POST | `/api/v1/correspondence/mails` | A01, A02 |
| GET | `/api/v1/correspondence/mails/{id}` (avec `allowed_actions`) | A12 |
| PATCH | `/api/v1/correspondence/mails/{id}` | A10 |
| POST | `…/{id}/assign`, `…/due-date`, `…/start`, `…/answer`, `…/close`, `…/dismiss` | A03–A09 |
| GET | `…/{id}/history` | A12 |

Erreurs : 401 sans jeton, 403 droit manquant (`permission` dans la réponse), 409 transition interdite, 422 validation (`errors` par champ). Pas de suppression (405).

## Événements émis

`mail.registered`, `mail.assigned`, `mail.started`, `mail.answered`, `mail.closed`, `mail.dismissed`, `mail.updated` — publiés après le commit, avec `mail_id`, `number`, `entity_id`, `status`, `assigned_unit_id`, `actor_id`.

## Outils MCP (prévus)

`list_pending_mail` (lecture), `get_mail` (lecture), `register_mail` (écriture), `assign_mail` (écriture) — déclarés dans le manifeste, à implémenter avec l'add-on MCP.

## Tests

```bash
pytest modules/correspondence                                   # 71 tests
OMNI_E2E_URL=http://127.0.0.1:3000 pytest modules/correspondence/tests/e2e   # parcours web
```
