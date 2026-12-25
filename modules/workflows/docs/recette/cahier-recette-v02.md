# 16 Workflows — Cahier de recette v0.2

Chaque ligne est couverte par un test automatique (`modules/workflows/tests/test_workflows.py`).

| N° | Scénario | Résultat attendu | Test |
|---|---|---|---|
| R01 | Publier un circuit sans étape | Refus RG01 | test_rg01_publish_needs_contiguous_steps |
| R02 | Modifier un circuit publié ; publier v2 | Refus ; v1 retirée | test_rg02_… |
| R03 | Formulaire mal formé | Refus RG03 | test_rg03_form_schema_validated |
| R04 | Demande sans champ obligatoire | Refus RG04 | test_rg04_data_must_match_the_form |
| R05 | Circuit à deux étapes approuvé jusqu'au bout | Demande approuvée, journal complet | test_f05_sequential_approval_to_the_end |
| R06 | Le demandeur tente de décider | Refus RG05 | test_rg05_… |
| R07 | Une personne hors de l'unité décide | Refus ; un membre de l'unité décide | test_rg06_… |
| R08 | Échéance sur un vendredi veille de férié | Report au jour ouvré | test_rg07_… |
| R09 | Montant élevé → étape supplémentaire | Sortie conditionnelle suivie | test_rg08_… |
| R10 | Approuver sans cocher la liste | Refus RG09 | test_rg09_… |
| R11 | Signature | Empreinte enregistrée | test_rg10_… |
| R12 | Refus sans motif | Refus RG11 | test_rg11_… |
| R13 | Annulation | Étapes en attente closes | test_rg12_… |
| R14 | Délégation et chaîne | Tâche au délégué ; chaîne refusée | test_rg13_… |
| R15 | Lien externe utilisé deux fois | Second usage refusé | test_rg14_… |
| R16 | Relance et escalade | Une relance par jour ; escalade après échéance | test_rg15_… |
| R17 | Événement correspondant | Circuit démarré, exécution journalisée | test_rg16_… |
| R18 | Boucle de déclencheurs | Arrêt à la profondeur P07 | test_rg17_… |
| R19 | Pièce de même nom | Version 2 | test_rg18_… |
| R20 | API « Mes tâches » et décision externe | 200, tâche décidée | test_api_my_tasks_and_decision |
