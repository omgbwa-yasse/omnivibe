# Excel (`office_sheets`)

Feuilles de calcul du Bureau : plusieurs feuilles, une centaine de fonctions, formats de nombres, fusions, tris, filtres, volets figés et graphiques. Il ouvre et enregistre les fichiers .xlsx et .csv.

Les macros et les tableaux croisés dynamiques ne sont pas repris ; ils restent dans le fichier d'origine. Une formule trouvée dans un .csv devient du texte.

Add-on du module 147 Bureau, sans table propre. Lecture par openpyxl, écriture par XlsxWriter. Le calcul se fait dans le navigateur (`frontend/src/components/office/sheet/formula.ts`) et le résultat est enregistré avec la formule.
