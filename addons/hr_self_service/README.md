# Add-on — Espace salarié (`hr_self_service`)

Parent : **Dossiers RH**. Statut : facultatif.

- **Ce qu'il fait** : le salarié consulte son dossier et son contrat, et demande la modification de ses coordonnées (téléphone, e-mail personnel, adresse, situation familiale, banque, mobile money…). Les RH valident ou refusent avec un motif ; on ne décide jamais de sa propre demande. Les coordonnées bancaires restent masquées sans le droit `hr.view_sensitive`.
- **Réglages** : P01 `fields` (champs ouverts), P02 `auto_approve` (téléphone et e-mail personnel ; jamais un champ sensible).
- **API** : `GET hr_self_service/me`, `GET|POST requests`, `POST requests/<id>/decide`.
- **Écrans** : `/moi` (menu du compte), `/hr/self-service` (RH).
- **Tests** : `addons/hr_self_service/tests`.
