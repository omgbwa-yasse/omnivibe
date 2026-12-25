# Add-on historical_archives_ead — Normes d'échange (module 136)

- **Entrepôt OAI-PMH 2.0**, public et fermé par défaut (P01) :
  - adresse : `GET|POST /api/v1/historical_archives_ead/oai/<entité>` ;
  - verbes : Identify, ListMetadataFormats, ListSets, ListIdentifiers, ListRecords, GetRecord ;
  - formats `oai_dc` et `oai_ead`, un ensemble `fonds:<id>` par fonds ;
  - jetons de reprise (P04 notices par page) et notices supprimées persistantes ;
  - 120 requêtes par minute et par adresse.
- **Notices exposées** : les mêmes que sur le portail, c'est-à-dire publiées, communicables et dont tous les ancêtres sont publiés. Une unité retirée reste visible comme supprimée.
- **Datestamps** : `OaiStamp` est mis à jour à chaque enregistrement d'une unité, ainsi que pour ses descendants. Les unités publiées avant l'installation sont rattrapées automatiquement.
- **Import EAD 2002** :
  - simulation sans écriture : cotes absentes, en double ou déjà utilisées, producteurs et termes nouveaux ;
  - puis import : création des producteurs absents (droit `add_creator`) et rattachement des `<controlaccess>` à l'index ;
  - les entités XML déclarées sont refusées ;
  - taille maximale 20 Mo.
- **EAC-CPF** :
  - export complet (autres noms, lieux, statut, fonctions, mandats, structure, histoire, relations) ;
  - import qui crée ou met à jour selon le recordId (droit `change_creator` pour mettre à jour) et reprend les relations vers les producteurs connus.
- **Journaux** : `ImportJob` pour chaque import ou simulation, `Harvest` pour chaque requête OAI.
- **Écran** : `/historical-archives/standards`.

Limites :
- seul EAD 2002 est pris en charge (pas EAD3) ;
- pas de moissonneur : Omni expose, mais ne récupère pas les entrepôts des autres ;
- les liens `<dao>` ne sont pas réimportés.
