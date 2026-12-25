# 16 Workflows — Guide d'administration

1. **Calendrier** : vérifiez le calendrier par défaut (jours de week-end) et saisissez les jours fériés.
2. **Circuit** : *Circuits › Nouveau*. Code, nom, catégorie, délai global, visibilité (tous ou certaines unités).
3. **Formulaire** : liste JSON de champs, par exemple
   `[{"name": "montant", "label": "Montant", "type": "integer", "required": true}]` (types : text, textarea, integer, decimal, date, boolean, email, choice avec `options`).
4. **Étapes** : pour chacune, l'ordre, le type (approbation, tâche, signature, information), l'affectation
   (personne, unité, poste, supérieur, demandeur, externe), le délai et la liste de contrôle.
5. **Sorties** (facultatif) : par résultat (approuvé / refusé), une condition sur les valeurs du formulaire
   (`{"field": "montant", "op": "gt", "value": 1000000}`) et l'étape suivante ; laissez vide pour « fin ».
6. **Publier**. Pour changer un circuit publié, utilisez « nouvelle version » : les demandes en cours gardent
   leur version.
7. **Déclencheurs** : événement écouté (ex. `purchases.order.confirmed`), conditions, action (démarrer un circuit,
   créer une tâche, journaliser). Le bouton « tester » simule sans rien créer. Le journal des exécutions et les
   versions sont consultables sur la fiche.
8. **Délégations** : un agent absent (ou l'administrateur) déclare son remplaçant et les dates.

Droits : `workflows.manage_definition` pour concevoir, `workflows.view_all` pour voir toutes les demandes.
