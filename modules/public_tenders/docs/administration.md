# Guide de configuration — Marchés publics

1. **Règles des pays** : comparez chaque taux et délai avec les textes en vigueur, corrigez, cochez « vérifié ». Créez un jeu par bailleur si besoin. Le premier jeu actif, selon l'ordre, est proposé aux nouvelles réponses.
2. **Jours fériés** : ajoutez chaque année les fêtes mobiles.
3. **Types de pièces** : gardez vos pièces habituelles, leur validité et leur avance sur la date limite.
4. **Critères** : ajustez les poids. Les critères éliminatoires demandent un motif quand ils sont à 0.
5. **Droits** : donnez `decide_bid` à la personne qui décide, `check_piece` à celle qui contrôle, `submit_bid` à celle qui dépose.
6. **Coffre** : entrez attestations, bilans, références et CV avec leur date de fin.
7. **Tâche quotidienne** : planifiez `python manage.py public_tenders_daily` chaque matin, sinon aucune alerte d'échéance ne part.
