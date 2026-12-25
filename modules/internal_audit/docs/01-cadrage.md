# 118 Audit interne — Cadrage

| # | Information | Décision |
|---|-------------|----------|
| 1 | Module | 118 Audit interne (`internal_audit`). Le module 6 « audit » est le journal technique du noyau ; il n'a rien à voir avec ce module. |
| 2 | Type | Module transversal de gouvernance |
| 3 | Problème et objectifs | Planifier les audits selon les risques, conduire chaque mission jusqu'au rapport, obtenir une réponse de l'audité pour chaque constat et suivre les plans d'action jusqu'à leur vérification. Objectifs : 100 % des constats majeurs avec une réponse avant l'émission du rapport, taux de réalisation du plan annuel suivi, actions en retard visibles chaque jour. |
| 4 | Utilisateurs | Responsable de l'audit interne (planifie, affecte, émet les rapports) ; auditeurs (programme de travail, constats, vérification des actions) ; audités (responsable du processus audité, porteurs d'actions) ; direction et comité d'audit (lecture des rapports émis, indicateurs). |
| 5 | Modules requis | Aucun hors noyau. **Qualité (38)** est facultatif : s'il est activé, un constat peut ouvrir une non-conformité par l'interface publique `create_nonconformity(source="audit")`. |
| 6 | Add-ons | Facultatifs : `audit_documents` (pièces justificatives dans Archives), `audit_risk_register` (cartographie des risques et contrôles), `audit_committee` (séances du comité d'audit), `audit_time` (feuilles de temps des auditeurs). |
| 7 | Contraintes | Normes internationales de l'audit interne (IIA, Global Internal Audit Standards 2024) ; ISO 19011 (lignes directrices pour l'audit des systèmes de management) ; ISO 9001 §9.2 ; indépendance de l'auditeur ; confidentialité des documents de travail. |
| 8 | MVP | Types d'audit avec modèle de programme de travail, univers d'audit (domaines auditables, niveau de risque, cycle), plans annuels et approbation, missions (équipe, lancement, travail de terrain, rapport provisoire, rapport définitif, clôture, annulation), programme de travail (points de contrôle et résultats), constats (condition, critère, cause, effet, gravité, recommandation), réponse de l'audité (accord ou acceptation du risque), plans d'action (réalisation, preuve, vérification), non-conformités Qualité, journal, rappels quotidiens, rapports et indicateurs. **Hors périmètre** : feuilles de temps, cartographie des risques détaillée, pièces jointes (add-ons). |
| 9 | Volumes | 5 à 60 missions par an et par entité, 0 à 30 constats par mission, 1 à 5 actions par constat. |

Hypothèses :
- L'univers d'audit est maintenu par le responsable de l'audit. Le risque de chaque domaine est noté sur 4 niveaux.
- Le rapport est émis dans l'application. Sa mise en page PDF relève du module Impression (121).
- Une mission peut être réalisée hors plan, par exemple un audit spécial demandé par la direction.
