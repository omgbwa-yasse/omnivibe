# Formation et compétences — guide d'administration

## Ordre de configuration recommandé

1. Activer `training` (requiert Dossiers RH) ; **Configuration → Installer les valeurs par défaut** : échelle à 4 niveaux, familles de compétences, catégories, questionnaires à chaud et à froid, types d'habilitation d'exemple (désactivés).
2. Attribuer les postes : **responsable formation** (`training_officer`), **administrateur formation** (`training_admin`) ; donner `training.request` aux salariés et les droits « manager » (`view`, `request`, `assess`, `report`) aux chefs de service, au périmètre de leur unité.
3. **Types d'habilitation** : activer ceux qui vous concernent, fixer validité et préavis, **confirmer la durée** (la valeur livrée est un exemple à vérifier), cocher « bloquante » si le planning doit refuser un salarié sans habilitation valide, rattacher les emplois qui l'exigent.
4. **Compétences** : saisir ou importer le référentiel (CSV compatible ESCO), puis les profils par emploi (niveau requis, compétence critique).
5. **Catalogue** : organismes (agrément), formateurs, formations (durée, coût, seuil de présence, habilitation délivrée, compétence visée).
6. Paramètres P01–P17 (`03-configuration.md`), dont P04 (mise à jour automatique des compétences, désactivée par défaut) et P05 (validation du manager).
7. Reprise de l'historique (CSV) si besoin.

## Cycle annuel type

Besoins (demandes, écarts, recyclages) → arbitrage → plan annuel et budget → sessions → émargement → clôture → évaluations → rapports (heures et % formés, couverture des compétences, coûts, satisfaction) → report du non-réalisé sur N+1.

## Exploitation

- `python manage.py training_defaults` : valeurs par défaut pour toutes les entités.
- `python manage.py training_daily` (06:00) : échéances d'habilitation (besoin de recyclage + alerte, puis expiration), relances d'évaluation, rappels de session, alerte de minimum de participants.
- Événements : `training.session_closed`, `training.qualification_granted / expired / revoked`, `training.need_decided`, `training.alert` (notifications).
- Interface publique : `has_qualification`, `qualifications_of`, `qualification_type` (lue par 78 Planning et 128 SST).
