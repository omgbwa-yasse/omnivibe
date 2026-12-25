# Archivage — guide utilisateur

## 1. Avant tout : le plan de classement

*Pour l'archiviste (secrétaire général dans la démonstration).*

**Archivage → Plan de classement** liste les rubriques (cote, intitulé) et, pour chacune, sa **durée de conservation** et son **sort final** :

- **Détruire** à l'échéance (factures, courrier courant…) ;
- **Conserver définitivement** (délibérations, état civil…) ;
- **Réexaminer** : l'archiviste choisit au cas par cas.

La durée se compte à partir de la **clôture** du document. Le bloc **Configuration de l'archivage** indique ce qui manque : tant qu'une rubrique active n'a pas de règle, le dépôt et les pièces jointes du courrier restent désactivés. Une rubrique utilisée ne se supprime pas : décochez **Active**.

Le même bloc vérifie que l'**espace de stockage** est accessible et, si un antivirus est installé, qu'il répond ; le lien **Stockage des fichiers** mène au choix du fournisseur (voir § 7).

## 2. Déposer un document

**Déposer un document** : titre, rubrique, date, fichier, et **Confidentiel** si nécessaire.

- Fichiers acceptés : PDF, images (JPEG, PNG, TIFF), Word et Excel (DOCX, XLSX), OpenDocument (ODT, ODS), texte ; 20 Mo maximum.
- Omni vérifie le contenu réel du fichier : un fichier d'un autre type renommé en « .pdf » est refusé.
- Une **empreinte SHA-256** est calculée : elle prouve plus tard que le fichier n'a pas été modifié.

## 3. Joindre le courrier numérisé

Dans la fiche d'un courrier, section **Pièces jointes** : choisissez le fichier, la rubrique (« Courrier » est proposée), puis **Joindre**. Le document est classé dans les archives avec le courrier comme origine ; la fiche du document renvoie au courrier. Un courrier confidentiel donne un document confidentiel.

## 4. Consulter et télécharger

La liste se filtre par rubrique (colonne de gauche) et par recherche (titre, cote, numéro de courrier). **Chaque téléchargement est inscrit dans l'historique** du document (qui, quelle version, quand). Un document confidentiel affiche « Document confidentiel » à qui n'a pas le droit de le lire.

## 5. Versions, notice, clôture

- **Ajouter une version** : l'ancienne reste disponible.
- **Modifier la notice** : titre, rubrique, date, confidentialité.
- **Clôturer** quand le dossier est terminé : la durée de conservation démarre. Un document clôturé ne se modifie plus.

## 6. Sort final

**Archivage → Sort final à appliquer** liste les documents clôturés dont la durée de conservation est écoulée.

- **Détruire** : indiquez le motif ou la référence du bordereau d'élimination. Les fichiers sont effacés ; la notice, les empreintes et l'historique restent, comme preuve de la destruction.
- **Conserver définitivement** : le document rejoint les archives historiques.

Le sort final suit la règle de la rubrique : on ne peut pas détruire un document dont la rubrique dit « Conserver ».

Le bouton **Bordereau d'élimination (PDF)** télécharge la liste des documents à détruire, prête à signer : cote, titre, date, échéance, empreinte. Joignez-la au motif de destruction.

## 7. Où sont stockés les fichiers

**Archivage → Plan de classement → Stockage des fichiers** montre le fournisseur actif et permet, pour l'archiviste, d'en choisir un autre (disque du serveur, S3, OneDrive, Google Drive, Box, Dropbox, WebDAV selon les add-ons installés).

- À l'enregistrement, Omni **teste la connexion** : un fournisseur injoignable n'est jamais activé.
- Les fichiers déjà déposés restent lisibles chez leur fournisseur d'origine ; seuls les nouveaux fichiers vont chez le nouveau.
- **Revenir au disque local** ne déplace rien : les fichiers externalisés restent où ils sont.
- Les identifiants sont chiffrés et ne sont jamais réaffichés ; laissez un champ secret vide pour conserver la valeur enregistrée.
