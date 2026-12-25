# Recette — Dossiers, cotations et douane

| # | Scénario | Résultat attendu | OK/KO |
|---|---|---|---|
| 1 | Cotation FOB import avec fret et prestation, envoi | Total calculé, date de validité = aujourd'hui + P06 | |
| 2 | Ligne « fret » sur une cotation CIF import | Refus RG09 | |
| 3 | Accepter la cotation | Dossier créé avec deux charges estimées | |
| 4 | Dossier IM4, étape documents, puis déclarer sans documents | Quatre documents attendus ; refus RG07 | |
| 5 | Documents reçus, déclarer | Accepté | |
| 6 | Ligne SH 85171300 liée au tarif | Taux repris | |
| 7 | Payer les droits avec P07 actif sans provision | Refus RG13 | |
| 8 | Provision suffisante, payer, bon à enlever | Débours créé, statut « Bon à enlever » | |
| 9 | Colis aérien 100 kg / 1,2 m³ ×2 | Poids taxable 200,40 kg | |
