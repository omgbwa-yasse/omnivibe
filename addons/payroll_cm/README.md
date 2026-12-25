# Add-on payroll_cm — pack paie Cameroun

Add-on obligatoire du module 32 Paie pour les entités du pack `cm`. Il ne contient que des **données** (`data.py`), chargées par `payroll.defaults.install` : rubriques (CNPS PVID, PF, AT ; IRPP et CAC ; CFC ; FNE ; RAV ; TDL ; heures supplémentaires), assiettes avec plafond CNPS, constantes, barèmes, profils STANDARD / CADRE / STAGIAIRE, organismes et DIPE.

**Toutes les valeurs sont datées, sourcées et marquées « à vérifier »** : elles ont été établies à partir de sources publiques et doivent être confirmées par un juriste ou un expert-comptable camerounais avant la première paie réelle (écran Configuration → Valeurs à vérifier). Le format de la DIPE produit est un tableau de travail, pas le format officiel de télédéclaration.

Changer une valeur : jamais dans ce fichier pour une entité en production, mais par une nouvelle valeur datée dans l'écran de configuration.
