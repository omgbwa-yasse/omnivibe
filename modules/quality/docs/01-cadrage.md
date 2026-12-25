# 38 Qualité — Cadrage

| # | Information | Décision |
|---|-------------|----------|
| 1 | Module | 38 Qualité, identifiant `quality` (catégorie Opérations) |
| 2 | Type | Module transversal |
| 3 | Problème | Non-conformités et réclamations notées dans des cahiers, causes jamais analysées, actions oubliées ou jamais vérifiées, revue de direction préparée à la main. Objectifs : 100 % des non-conformités majeures analysées, 100 % des actions suivies jusqu'à la vérification d'efficacité, revue de direction alimentée automatiquement |
| 4 | Utilisateurs | Tout employé (déclare une non-conformité ou une réclamation), pilote de processus, responsable qualité, vérificateur, direction |
| 5 | Requis | Aucun (noyau). Facultatif : 12 Tâches (une tâche par action, P05), 37 Tableaux de bord (indicateurs publiés) |
| 6 | Add-ons | Facultatifs : `quality_documents` (maîtrise documentaire via 14), `quality_suppliers` (évaluation fournisseurs), `quality_8d` (méthode 8D) |
| 7 | Contraintes | ISO 9001:2015 (§4.4, §6.2, §9.1, §9.3, §10.2, §10.3) ; aucune donnée personnelle sensible, le nom du client réclamant est la seule donnée personnelle |
| 8 | MVP | Processus, objectifs et mesures, non-conformités et réclamations (analyse des causes), actions correctives / préventives / d'amélioration, vérification d'efficacité, revues de direction et décisions. **Hors périmètre** : audits internes (module 118, qui crée des non-conformités par l'interface publique `create_nonconformity`), maîtrise documentaire (14 Archives / Documents), évaluation fournisseurs (add-on) |
| 9 | Volumes | 50 à 2 000 non-conformités et 100 à 5 000 actions par an et par entité ; 5 à 40 processus |

Points ouverts : coût de non-qualité en devise de l'entité (champ décimal sans devise au MVP, devise de l'entité implicite).
