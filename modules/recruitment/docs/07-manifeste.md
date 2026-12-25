# 34 Recrutement — Étape 7 : manifeste

Fichier : `modules/recruitment/omni_manifest.yaml` (version 0.1.0).

## Vérifications

| Vérification | Résultat |
|--------------|----------|
| Chaque paramètre de l'étape 3 est déclaré | Oui : P01a, P01b, P02–P14 (16 clés) |
| Chaque transition de l'étape 5 a une permission | Oui : `request`, `manage`, `approve_requisition`, `approve_offer`, `hire` ; le jury agit par sa désignation |
| Chaque événement des étapes 4–5 est émis | `requisition_decided`, `opening_published`, `application_moved`, `hired`, `alert` |
| Contrôles de configuration | C01–C06 (`settings.py`) |
| Dépendances | `hr` seulement (Job, Employee, `interface.hire_candidate`) ; 5 Notifications facultatif (événement `recruitment.alert`) |
| Séparation des tâches | RG02 (valideur ≠ approbateur), SoD1 (rédacteur ≠ approbateur de la proposition) |

## Points d'intégration

| Avec | Mécanisme |
|------|-----------|
| 31 Dossiers RH | `hr.interface.hire_candidate` (D1), `employee_for_user`, `line_managers`, `hr_officers`, `working_employees` ; l'abonné `on_recruitment_hired` du module 31 ignore désormais un événement dont le salarié est déjà créé |
| 5 Notifications | événement `recruitment.alert` (N01–N07), messages candidats en file « à envoyer » |
| 121 Documents | lettre d'offre PDF (`modules.documents.pdf`) |

## API (`/api/v1/recruitment/…`)

`me`, `lists`, `requisitions[/id[/action]]`, `openings[/id[/applications|refer|apply-internal|import|action]]`, `internal`, `candidates[/id[/documents|consents|pool|export|messages]]`, `messages/id/sent`, `documents/id`, `applications/bulk`, `applications/id[/action]` (move, reject, withdraw, reopen, transfer, comment, interview, evaluate, offer), `interviews/id/(ics|action)`, `offers/id[/pdf|action|hire]`, `hire-form`, `reference/kind`, `reports/name`, `config[/defaults]`.

Commandes : `recruitment_defaults`, `recruitment_daily` (6 h).
