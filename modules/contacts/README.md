# 9 Contacts / CRM (`contacts`)

L'objet commun « tiers » d'Omni : personnes et organisations, avec dédoublonnage à la saisie, fusion, archivage, recherche, historique et protection des données personnelles. Les autres modules le référencent (expéditeur d'un courrier) ou l'étendent (patient, élève, membre…), ils ne le recopient jamais.

- **Type** : module transversal (Collaboration), édition Community, LGPL-3.0
- **Requiert** : rien hors noyau (profondeur 0)
- **Version** : 0.2.0 — voir [CHANGELOG.md](CHANGELOG.md)

## Documentation

| Étape | Document |
|-------|----------|
| 1 Cadrage | [docs/01-cadrage.md](docs/01-cadrage.md) |
| 2 Activités (A01–A08) | [docs/04-activites.md](docs/04-activites.md) |
| 3 États | [docs/05-etats.md](docs/05-etats.md) |
| 4 Classes et dictionnaire | [docs/06-classes.md](docs/06-classes.md) |
| 5 Manifeste | [omni_manifest.yaml](omni_manifest.yaml) |
| 9 Traçabilité et qualité | [docs/07-tracabilite.md](docs/07-tracabilite.md) |
| Guide utilisateur | [docs/utilisateur.md](docs/utilisateur.md) |

## Droits

| Droit | Permet |
|-------|--------|
| `contacts.view_contact` | Consulter les fiches de l'entité |
| `contacts.add_contact` | Créer |
| `contacts.change_contact` | Modifier |
| `contacts.archive_contact` | Archiver, réactiver |
| `contacts.merge_contact` | Fusionner deux fiches |
| `contacts.view_personal_data` | Voir courriel, téléphone, adresse et notes des personnes physiques |

## API

Schéma : `/api/v1/schema`, interface : `/api/v1/docs`.

| Méthode | Chemin | Activité |
|---------|--------|----------|
| GET | `/api/v1/contacts?entity=&q=&kind=&state=active\|archived\|all&tag=&company_id=` | A07 |
| GET | `/api/v1/contacts/duplicates?entity=&name=&email=&phone=` | A02 |
| POST | `/api/v1/contacts` (`allow_duplicate` pour confirmer un doublon) | A01 |
| GET / PATCH | `/api/v1/contacts/{id}` | A08 / A03 |
| POST | `…/{id}/archive`, `…/{id}/restore`, `…/{id}/merge` (`absorbed_id`) | A04, A05, A06 |
| GET | `…/{id}/history` | A08 |

Un doublon possible non confirmé renvoie `422` avec `errors.duplicate_of` (identifiants des fiches proches). Pas de suppression (405).

## Pour les autres modules

- Référencer `"omni_contacts.Contact"` en clé étrangère (`on_delete=PROTECT`). Une fusion reporte automatiquement vos références sur la fiche conservée : rien à coder.
- Ne proposer que les fiches actives (`archived_at IS NULL`) dans les listes de choix.
- Événements : `contact.created`, `contact.updated`, `contact.archived`, `contact.restored`, `contact.merged` (avec `absorbed_id` et le décompte des références déplacées).

## Démonstration et tests

```bash
python manage.py seed_correspondence_demo     # appelle seed_contacts_demo (droits + carnet d'adresses)
pytest modules/contacts                       # 48 tests
OMNI_E2E_URL=http://127.0.0.1:3000 pytest modules/contacts/tests/e2e
```

La démonstration contient un doublon volontaire (« Préfecture du Wouri » / « PREFECTURE DU WOURI ») pour essayer la fusion.
