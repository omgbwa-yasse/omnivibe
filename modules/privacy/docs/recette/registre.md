# Recette — Registre et analyses d'impact

Données de départ : entité avec `privacy_defaults` lancé ; un DPO, un DPO adjoint, un DRH avec `privacy.declare`.

| # | Action | Résultat attendu | OK/KO |
|---|--------|------------------|-------|
| 1 | Le DPO crée « Gestion de la paie », base légale « Obligation légale », catégories Identité et Financier | Traitement TRT-0001 en brouillon | |
| 2 | Créer un traitement sans base légale | Refus « Choisissez la base légale » | |
| 3 | Indiquer un pays de transfert sans garantie, puis activer | Refus : une garantie est exigée | |
| 4 | Ajouter la garantie, activer | Actif ; prochaine revue dans 12 mois | |
| 5 | Créer « Médecine du travail » avec la catégorie Santé, activer | Refus : AIPD validée requise | |
| 6 | Le DPO rédige et soumet l'AIPD, puis tente de la valider | Refus : l'auteur ne peut pas valider | |
| 7 | Risque résiduel élevé sans consultation : le DPO adjoint valide | Refus : consultation préalable requise | |
| 8 | Cocher la consultation, soumettre, le DPO adjoint valide ; activer | AIPD validée ; traitement actif | |
| 9 | Le DRH (propriétaire) ouvre le registre | Il voit son traitement ; un salarié sans droit ne le voit pas | |
| 10 | Retirer le traitement avec un motif | Retiré ; la fiche n'est plus modifiable | |
