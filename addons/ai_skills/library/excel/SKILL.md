---
name: excel
description: Produire un classeur Excel (.xlsx) téléchargeable — tableau de bord, budget, état de suivi, liste, planning, inventaire — à partir de données de la conversation ou des applications Omni. À utiliser quand l'utilisateur veut un fichier Excel, un tableau à retravailler, ou demande de « convertir en Excel » une liste ou un tableau.
---

# Classeur Excel

1. Rassemble les données (outils des applications Omni si besoin) ; ne les invente jamais.
2. Organise-les en feuilles : une feuille par sujet, une ligne d'en-tête claire, une ligne par enregistrement.
3. Appelle `document_excel` avec `title` et `sheets` : une liste de `{ "name": "Budget", "rows": [[...], [...]] }`,
   la première ligne étant l'en-tête. Les nombres restent des nombres (pas de « 1 200 FCFA » en texte) ;
   une formule commence par `=` (ex. `=SUM(B2:B10)`).
4. L'outil met l'en-tête en gras, fige la première ligne, ajuste les largeurs et ajoute un filtre.
5. Donne le lien renvoyé et résume en une phrase ce que contient chaque feuille.
