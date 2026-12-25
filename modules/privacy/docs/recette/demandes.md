# Recette — Demandes de droits

| # | Action | Résultat attendu | OK/KO |
|---|--------|------------------|-------|
| 1 | Le DPO enregistre une demande d'accès reçue il y a 2 jours | DDP-AAAA-0001, échéance dans 28 jours | |
| 2 | Un correspondant ouvre la liste avant attribution | La demande n'apparaît pas | |
| 3 | Attribuer au correspondant | Il reçoit une notification sans le nom du demandeur et voit la demande | |
| 4 | Répondre sans avoir vérifié l'identité | Refus « Vérifiez l'identité » | |
| 5 | Vérifier l'identité, prolonger de 90 jours | Refus : entre 1 et 60 jours | |
| 6 | Prolonger de 30 jours avec motif, puis prolonger encore | Échéance repoussée ; 2e prolongation refusée | |
| 7 | Chercher les données par courriel | Le contact correspondant de l'entité est listé ; pas celui d'une autre entité | |
| 8 | Répondre, puis clore | Répondue puis close | |
| 9 | Une demande d'opposition : répondre sans vérifier l'identité | Acceptée | |
| 10 | Rejeter une demande sans motif | Refus ; avec motif : rejetée | |
| 11 | Échéance dans 7 jours puis dépassée (`privacy_daily`) | Rappel puis alerte de retard, une seule fois par jour | |
| 12 | Demande close depuis plus de 36 mois (`privacy_daily`) | Identité effacée, numéro conservé | |
