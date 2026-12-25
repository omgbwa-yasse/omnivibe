# Cahier de recette — Dossiers et conseil (SD01, SD02, SD04)

Données de départ : valeurs par défaut installées ; Nadia (directrice juridique, tous droits), Paul (juriste), Inès (juriste commerciale, droits à l'unité Ventes), Marc (DAF : view, report), Léa (commerciale : request) ; contacts « Distrib SA » et « Me Ekotto ».

| # | Scénario | Actions | Résultat attendu | OK/KO |
|---|----------|---------|------------------|-------|
| D01 | Ouverture | Paul ouvre un contentieux, 12 500 000 réclamés, risque possible | `LIT-AAAA-0001`, état Ouvert, revue dans 90 jours, entrée au journal | |
| D02 | Provision obligatoire | Paul passe le risque à « probable » sans provision | Refus « Un risque probable nécessite une provision » | |
| D03 | Provision | Paul met 600 000 de provision | Enregistré ; journal « risk: possible → probable » ; événement provision_changed | |
| D04 | Demande de conseil | Léa demande un avis sur une clause de non-concurrence | `CON-AAAA-0001` « Demandé » ; Nadia notifiée | |
| D05 | Prise en charge | Nadia désigne Inès ; Marc (sans droit handle) est refusé comme responsable | Inès notifiée ; refus pour Marc | |
| D06 | Avis obligatoire | Inès clôture sans avis, puis avec l'avis | Refus, puis Clos ; Léa notifiée et lit l'avis | |
| D07 | Masquage | Léa ouvre sa demande | Ni montants, ni parties, ni notes internes, historique vide | |
| D08 | Confidentialité | Paul ouvre un dossier confidentiel ; Marc liste les dossiers | Marc ne le voit pas ; après l'ajout de Marc à l'équipe, il le voit | |
| D09 | Cloisonnement par unité | Inès liste les dossiers | Elle ne voit que ceux de l'unité Ventes | |
| D10 | Frais | Paul ajoute 250 000 d'honoraires de Me Ekotto, puis « Marquer payé » | Ligne affichée, puis « Payé » | |
| D11 | Clôture | Paul clôture un dossier qui a une audience future | Refus ; après annulation de l'audience, clos ; provision à 0 | |
| D12 | Lecture seule | Paul modifie un dossier clos | Refus | |
| D13 | Réouverture | Paul tente, puis Nadia réouvre avec un motif | Refus, puis Ouvert, journal | |
| D14 | Annulation | Nadia annule un dossier avec délais et audiences | Annulé ; délais abandonnés, audiences annulées | |
| D15 | Rapports | Marc : exposition ; Paul : exposition | 200 avec totaux par risque, puis 403 | |
