# Recette — Plan et missions

**Données de départ** : entité « Brasseries du Littoral », valeurs par défaut installées.

| Personne | Rôle | Unité | Droits |
|----------|------|-------|--------|
| Awa | Responsable de l'audit | Audit interne | tous les droits du module, plus `quality.declare` |
| Paul | Auditeur | Audit interne | `audit`, plus `quality.declare` |
| Joël | Contrôleur | Achats | `audit` |
| Marc | Directeur des achats (audité) | Achats | aucun |
| Inès | Acheteuse (porteuse d'action) | Achats | aucun |
| Comité | Comité d'audit | — | `view`, `report` |

Le domaine « Achats » a le risque « élevé » et Marc pour propriétaire.

| N° | Scénario | Actions | Résultat attendu | OK/KO |
|----|----------|---------|------------------|-------|
| M01 | Plan | Awa crée le plan de l'année, puis tente de le créer une 2e fois | Refus « Un plan existe déjà » | |
| M02 | Mission | Awa planifie « Audit achats », type Opérationnel, domaine Achats, pilote Paul | N° `OPS-AAAA-001`, audité Marc, unité Achats ; Paul et Marc notifiés | |
| M03 | Indépendance | Awa ajoute Joël à l'équipe | Refus « Indépendance » | |
| M04 | Séparation | Awa ajoute Marc à l'équipe | Refus « L'audité ne peut pas faire partie de l'équipe » | |
| M05 | Approbation | Awa approuve le plan | Statut « Approuvé », nom d'Awa et date | |
| M06 | Lancement | Paul lance la mission | Statut « Terrain » ; 4 contrôles « à faire » | |
| M07 | Documents de travail | Marc ouvre la mission | Il ne voit ni le programme ni les constats | |
| M08 | Rapport provisoire bloqué | Paul produit le rapport avec un contrôle « à faire » | Refus « 1 contrôle(s) restent à faire » | |
| M09 | Rapport provisoire | Paul note les contrôles, crée F1 majeur avec recommandation, donne l'opinion « à améliorer », produit le rapport | Statut « Rapport provisoire » ; réponses attendues dans 15 jours ; Marc notifié | |
| M10 | Annulation interdite | Awa tente d'annuler | Refus | |
| M11 | Couverture | Le comité ouvre « Plan et univers » | Achats « jamais audité » en tête | |
| M12 | Comité | Le comité cherche la mission avant l'émission | Introuvable ; visible après l'émission | |
| M13 | Messages en français | Créer un domaine sans libellé | « Indiquez un libellé. » | |
