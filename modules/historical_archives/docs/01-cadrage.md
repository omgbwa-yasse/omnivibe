# 136 Archives historiques — Cadrage (v0.1, à valider)

## 1. Récapitulatif

| # | Information | Décision proposée |
|---|-------------|-------------------|
| 1 | Numéro et nom | **136 Archives historiques** (`historical_archives`), famille *Culture et patrimoine*, à côté de 71 Bibliothèque et 72 Musée |
| 2 | Type | Module vertical. Le versement depuis 14 Archivage est un **add-on** : `historical_archives_transfer` |
| 3 | Problème résolu | Les archives définitives (sort final « conserver ») n'ont pas de lieu de gestion : pas de description normalisée, pas de magasins, pas de suivi des supports, pas de salle de lecture |
| 3 | Objectifs mesurables | 100 % des fonds décrits au moins au niveau fonds/série ; 100 % des unités localisées ; aucun support à risque sans plan de migration ; délai de communication suivi |
| 4 | Utilisateurs | Directeur des archives, archiviste (description), magasinier, restaurateur/conservateur, responsable numérique, agent de salle de lecture, lecteur externe (portail), service versant (via l'add-on) |
| 5 | Modules requis | 9 Contacts (producteurs, déposants, lecteurs). Rien d'autre |
| 5 | Requis configurés | Aucun pour le module. L'add-on de versement requiert **14 Archivage configuré** (plan de classement, règles de conservation) |
| 6 | Add-ons | Facultatifs : `historical_archives_transfer` (versements depuis 14), `historical_archives_portal` (salle de lecture en ligne / OPAC), `historical_archives_digitization` (campagnes de numérisation), `historical_archives_preservation` (préservation numérique : PRONOM, migrations de formats). Stockage : réutilise les add-ons `archives_storage_*` existants |
| 7 | Contraintes | Loi nationale sur les archives (délais de communicabilité, via pack pays), données personnelles (125), valeur de preuve, conservation définitive (aucune élimination sans visa) |
| 8 | MVP | Description ISAD(G) multiniveau, producteurs ISAAR(CPF), entrées (versement, don, dépôt, achat), magasins et contenants, **supports physiques et numériques de tout type**, état de conservation, communication en salle de lecture, export EAD/Dublin Core |
| 8 | Hors MVP | Portail public, numérisation de masse, OAIS complet (paquets SIP/AIP/DIP signés), IA d'indexation |
| 9 | Volumes | 1 000 à 500 000 unités de description par entité ; 10 à 5 000 m linéaires ; 1 à 50 To numériques |

## 2. Supports gérés (liste de valeurs configurable, patron T1)

Chaque type de support porte : famille, durée de vie estimée, conditions de conservation (température, humidité), matériel de lecture requis, risque d'obsolescence, format de migration cible.

| Famille | Types livrés par défaut |
|---------|-------------------------|
| Papier et textile | Papier, parchemin, registre relié, carte et plan, affiche, calque |
| Photographique | Tirage, négatif verre, négatif souple, diapositive, microfilm, microfiche |
| Optique | CD-ROM, CD audio, CD-R, DVD, DVD-R, Blu-ray, M-DISC |
| Magnétique | Bande audio (bobine), cassette audio, VHS, Betacam, U-matic, bande LTO, disquette 3,5"/5,25", disque dur |
| Électronique | Clé USB, carte mémoire, SSD |
| Mécanique | Disque vinyle, disque 78 tours, cylindre |
| Natif numérique | Fichier (pas de support physique) |
| Objets | Sceau, médaille, objet |

Un support physique numérique (CD, bande…) se gère deux fois : comme **objet à conserver** (emplacement, état) et comme **contenu à extraire** (copie dans le stockage numérique, empreinte, statut d'extraction). Une alerte signale les supports à risque (âge > durée de vie, pas de lecteur disponible, non extrait).

## 3. Sous-domaines pressentis (détaillés à l'étape 1b)

Description ISAD(G) · Producteurs ISAAR(CPF) · Fonctions ISDF et institutions ISDIAH · Indexation/thésaurus · Entrées (accroissements, bordereaux) · **Réception des versements de 14 (add-on)** · Magasins et emplacements · Contenants · Supports et copies · Conservation et restauration · Constats d'état et environnement des magasins · Préservation numérique (empreintes, formats, migrations) · Communicabilité · Salle de lecture (lecteurs, demandes, communications, reproductions) · Prêts pour exposition · Chariots · Interopérabilité EAD/EAC-CPF/SEDA/Dublin Core · Publication · Pilotage · Exploitation.

Ordre de grandeur attendu : **35 à 45 classes**.

## 4. L'add-on de versement (14 → 136)

- Il s'abonne à l'événement `archives.disposal_due` de 14 pour les dossiers dont le sort final est **conserver** (ou **trier**).
- Il crée un **bordereau de versement** en brouillon côté service versant ; les fichiers sont copiés (jamais déplacés avant intégration), avec empreinte SHA-256 vérifiée à l'arrivée.
- Circuit : proposé → reçu → contrôlé → accepté → intégré (ou refusé avec motif). À l'intégration, 136 crée les unités de description et 14 marque le dossier « versé » (paramètre : conserver une copie ou supprimer côté 14).
- Il gère aussi les versements **physiques** (boîtes listées sur le bordereau).
- Aucun import direct de code de 14 : interface publique `archives.api` + événements.

## 5. Hypothèses

- H1. Le module est indépendant de 14 : une institution patrimoniale peut l'utiliser seul (dons, achats, dépôts).
- H2. Le stockage des fichiers réutilise la couche de stockage de 14 si présente, sinon le stockage simple du noyau.
- H3. Les délais de communicabilité par défaut viennent du pack pays (ex. Cameroun, France : 25, 50, 75, 100 ans selon la nature).
- H4. Interface web responsive uniquement, pas d'hors-ligne.

## 6. Décisions (validées le 22/12/2026)

- Numéro 136 retenu ; portail lecteurs et facturation des reproductions en add-ons.

## 7. Points ouverts (initiaux)

- P-A. Numéro **136** : à confirmer (le catalogue s'arrête à 135).
- P-B. Le portail lecteurs en ligne est-il en MVP ou en add-on ? Proposé : add-on.
- P-C. Faut-il gérer la facturation des reproductions (nécessiterait 17 Ventes, donc un add-on) ? Proposé : add-on plus tard.
