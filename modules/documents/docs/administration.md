# Documents — guide d'administration

Destinataire : l'administrateur de l'entité (droit `documents.admin`).

1. **Configuration → lien « Documents »** (ou `/documents`).
2. **En-tête de l'entité** : le nom imprimé (par défaut celui de l'entité), jusqu'à 4 lignes (adresse, téléphone, site) et jusqu'à 3 lignes de **mentions obligatoires** (forme juridique, immatriculation, numéro fiscal, capital…). Elles sont imprimées au pied de chaque page de chaque document. Le contrôle C01 rappelle de les saisir.
3. **Modèles** : chaque module livre ses modèles (ex. accusé de réception du courrier). **Modifier** ouvre le texte ; la colonne de droite liste les champs utilisables. **Aperçu du brouillon** montre le PDF avec des valeurs d'exemple, sans enregistrer. **Revenir au texte livré** supprime la version de l'entité.

Toute modification est journalisée. Le texte ne peut contenir que des champs `{{ … }}`, pas d'instruction.
