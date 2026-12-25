# 136 Archives historiques — Référentiel métier, normes et sous-domaines

## 1. Normes et matrice de conformité

### 1.1 ISAD(G) 2e édition (CIA, 2000) — 26 éléments

| Élément | Couverture | Champ ou exclusion |
|---------|------------|--------------------|
| 3.1.1 Référence | Oui | `DescriptionUnit.reference_code` (unique par entité) |
| 3.1.2 Intitulé | Oui | `title` |
| 3.1.3 Dates | Oui | `date_text` (forme libre) + `date_start` / `date_end` (normalisées, export EAD `normal`) |
| 3.1.4 Niveau de description | Oui | `level` → `DescriptionLevel` (rang, RG01) |
| 3.1.5 Importance matérielle et support | Oui | `extent`, `extent_linear_m`, supports `Carrier` |
| 3.2.1 Nom du producteur | Oui | `creator` → `Creator` (ISAAR) |
| 3.2.2 Histoire administrative / biographique | Oui | `admin_history` (+ `Creator.history`) |
| 3.2.3 Historique de la conservation | Oui | `archival_history` (rempli à l'intégration d'un versement) |
| 3.2.4 Modalités d'entrée | Oui | `accession` → `Accession` |
| 3.3.1 Présentation du contenu | Oui | `scope_content` |
| 3.3.2 Évaluation, tris et éliminations | Oui | `appraisal` + `Weeding` (visa, RG26) |
| 3.3.3 Accroissements | Oui | `accruals` |
| 3.3.4 Mode de classement | Oui | `arrangement` |
| 3.4.1 Conditions d'accès | Oui | `access_rule` → `AccessRule`, `open_on` calculé (RG03), `access_note` |
| 3.4.2 Conditions de reproduction | Oui | `reproduction_conditions`, RG24 |
| 3.4.3 Langue et écriture | Oui | `language` |
| 3.4.4 Caractéristiques matérielles | Oui | `physical_characteristics`, `Carrier.condition` |
| 3.4.5 Instruments de recherche | Oui | `finding_aids` + R01 instrument de recherche généré |
| 3.5.1 Existence et lieu des originaux | Oui | `originals_location` |
| 3.5.2 Existence et lieu de copies | Oui | `copies_location`, `DigitalObject.role = access` |
| 3.5.3 Sources complémentaires | Oui | `related_units` |
| 3.5.4 Bibliographie | Oui | `publication_note` |
| 3.6.1 Notes | Oui | `note` |
| 3.7.1 Notes de l'archiviste | Oui | `archivist_note` |
| 3.7.2 Règles ou conventions | Oui | `rules` (défaut « ISAD(G) 2e éd. ») |
| 3.7.3 Date de la description | Oui | `description_date` |

### 1.2 ISAAR(CPF) 2e édition (2004)

| Zone | Couverture | Champ |
|------|------------|-------|
| 5.1 Identification (type, forme autorisée, autres formes, identifiant) | Oui | `Creator.kind`, `name`, `other_names`, `identifier` |
| 5.2 Description (dates d'existence, histoire, lieux, statut juridique, fonctions, textes de référence, organisation interne, contexte) | Oui | `dates_of_existence`, `history`, `places`, `legal_status`, `functions`, `mandates`, `internal_structure` |
| 5.3 Relations | Oui | `CreatorRelation` (hiérarchique, chronologique, familiale, associative, dates) |
| 5.4 Contrôle (sources, règles, dates) | Partiel | `sources`, `created_at`/`updated_at` ; niveau d'élaboration : exclu (peu utilisé, ajoutable par Studio) |

### 1.3 Autres normes

| Norme / format | Décision |
|----------------|----------|
| ISDF (fonctions) | Couvert par les termes de thésaurus de type « Fonction » ; fiche ISDF complète exclue (rarement tenue dans les services visés) |
| ISDIAH (institutions) | Exclu : l'institution est l'entité Omni (module 1) ; ses coordonnées y sont déjà |
| EAD 2002 | Export d'un fonds avec toute sa hiérarchie ; import d'un fichier EAD (RG27) ; aller-retour testé |
| EAC-CPF 2010 | Export d'une notice producteur |
| Dublin Core / OAI-DC | Export des unités publiées (moissonnage par un portail ou un catalogue national) |
| ISO 25964 / SKOS | `IndexTerm` (terme générique, libellés alternatifs, note, URI) ; import RDF/SKOS : version suivante |
| ISO 14721 (OAIS) | Fonctions couvertes : entrée (bordereau, contrôle d'empreinte), stockage (empreintes, contrôles périodiques), planification de la préservation (formats, migrations), accès. Paquets SIP/AIP/DIP signés : add-on Préservation numérique |
| PRONOM (TNA) | `FileFormat.puid`, risque, format préféré, migration cible |
| ISO 11799 / NF Z 40-350 (conditions de conservation) | Cibles de température et d'humidité par salle et par type de support, relevés climatiques, alertes (RG14) |
| ISO 18921 / ISO 18925 (supports optiques et magnétiques) | Durées de vie et conditions par type de support, alerte avant fin de vie (RG16) |
| SEDA 2 (France) | Exclu du MVP ; prévu dans l'add-on Préservation numérique |
| Loi nationale sur les archives | Délais de communicabilité livrés comme valeurs génériques, remplacés par le pack pays ; dérogations tracées (RG23) |
| Protection des données (module 125) | Marquage `personal_data`, blocage de publication avant ouverture (RG05) |

## 2. Logiciels de référence

| Fonctionnalité | AtoM | Shelve | Mnesys / Arkhéia | Décision |
|----------------|------|--------|------------------|----------|
| Description ISAD(G) multiniveau | Oui | Oui | Oui | Retenue |
| Notices producteurs ISAAR | Oui | Oui | Oui | Retenue |
| Registre des entrées | Oui | Oui | Oui | Retenue |
| Bordereaux de versement avec circuit | Non | Oui | Oui | Retenue, **améliorée** : empreintes vérifiées à la réception |
| Magasins, rayonnages, contenants, taux d'occupation | Partiel | Oui | Oui | Retenue |
| Supports audiovisuels et numériques avec extraction | Non | Partiel | Non | **Améliorée** : support physique + contenu à extraire, alerte de fin de vie |
| Préservation numérique (empreintes, formats) | Via Archivematica | Partiel | Non | Retenue (contrôles périodiques, PRONOM, migrations) |
| Salle de lecture (lecteurs, communications, dérogations) | Non | Oui | Oui | Retenue |
| Constats d'état et restauration | Non | Non | Partiel | Retenue |
| Chariots / paniers | Clipboard | Oui | Paniers | Retenue |
| Portail public | Oui | Oui | Oui | Add-on `historical_archives_portal` |
| Numérisation de masse | Non | Partiel | Oui | Add-on `historical_archives_digitization` |

## 3. Glossaire

| Terme | Définition | Nom technique |
|-------|------------|---------------|
| Fonds | Ensemble des documents produits par un même producteur | `DescriptionUnit` (niveau rang 1) |
| Unité de description | Fonds, série, dossier ou pièce décrit | `DescriptionUnit` |
| Cote | Référence unique d'une unité | `reference_code` |
| Producteur | Organisme, personne ou famille qui a produit les archives | `Creator` |
| Entrée | Arrivée d'archives dans le service (versement, don, dépôt, achat, legs) | `Accession` |
| Bordereau de versement | Liste des documents versés par un service | `TransferSlip`, `TransferLine` |
| Support | Matériau porteur de l'information (papier, CD, bande…) | `MediumType`, `Carrier` |
| Extraction | Copie du contenu d'un support (CD, bande) vers le stockage numérique | `Carrier.extraction` |
| Objet numérique | Fichier conservé, avec son empreinte | `DigitalObject` |
| Empreinte | Somme de contrôle SHA-256 qui prouve l'intégrité | `sha256` |
| Contenant | Boîte, chemise, tiroir, boîtier | `Container` |
| Métrage linéaire | Longueur de rayonnage occupée | `linear_m` |
| Délai de communicabilité | Durée avant laquelle un document n'est pas librement communicable | `AccessRule` |
| Dérogation | Autorisation de consulter avant la fin du délai | `ReadingRequest.derogation` |
| Communication | Mise à disposition d'un document à un lecteur | `ReadingRequest` |
| Constat d'état | Diagnostic matériel d'un support | `ConditionReport` |
| Tri / élimination | Destruction motivée et visée de documents sans intérêt historique | `Weeding` |
| Chariot | Sélection pour actions groupées | `Cart` |

## 4. Liste de profondeur

| # | Dimension | Couverture |
|---|-----------|------------|
| D01 | Référentiels | SD01 : niveaux, types de supports, délais, thésaurus, contenants, formats, catégories de lecteurs, traitements, reproductions |
| D02 | Types configurables | `MediumType` (famille, extraction, durée de vie, climat, lecteur, risque), `ContainerType`, `FileFormat` |
| D03 | Métadonnées | Champs ISAD(G) fixes (norme) ; champs propres au client via Omni Studio (81). Profils par type : exclus (la norme fixe la description) |
| D04 | Entrée | SD04 : entrées, bordereaux (saisie, import EAD, add-on 14 → 136) |
| D05 | Vie | SD05 : brouillon → validé → publié → retiré ; indexation |
| D06 | Physique | SD03 : bâtiment → salle → rayonnage → contenant, codes-barres, positions |
| D07 | Numérique | SD06 : fichiers, empreintes, formats, stockage protégé |
| D08 | Mouvements | SD08 communications, SD09 prêts, SD07 passage à l'atelier, déplacement des contenants |
| D09 | Opérations de masse | SD10 chariots (ajouter, déplacer, vider) |
| D10 | Sortie | Tri et élimination visée (SD10) ; fin de dépôt (alerte) ; retrait de la publication |
| D11 | Conformité | Délais légaux, dérogations, données personnelles, visa d'élimination |
| D12 | Organisation | Cloisonnement par entité (T10), droits par poste |
| D13 | Collaboration | Commentaires et tâches du noyau ; circuit de validation via états |
| D14 | Interopérabilité | EAD, EAC-CPF, Dublin Core |
| D15 | Publication | Statut « publié » + export OAI-DC ; portail : add-on |
| D16 | Recherche et IA | Filtres, recherche globale (122) ; IA d'indexation : hors MVP |
| D17 | Pilotage | Tableau de bord (10 indicateurs), rapports R01–R06 |
| D18 | Exploitation | Valeurs par défaut idempotentes, tâche quotidienne (intégrité, retards, dépôts) |

## 5. Carte des sous-domaines

| SD | Sous-domaine | Classes | Fonctions clés |
|----|--------------|---------|----------------|
| SD01 | Référentiels | DescriptionLevel, MediumType, AccessRule, IndexTerm, ContainerType, FileFormat, ReaderCategory, TreatmentType, ReproductionType | 36 types de supports livrés, 7 délais, 18 formats PRONOM |
| SD02 | Producteurs | Creator, CreatorRelation | ISAAR(CPF), export EAC-CPF |
| SD03 | Magasins | Building, Room, Shelf, Container, EnvironmentReading | Occupation (RG13), climat (RG14), déplacement |
| SD04 | Entrées | Accession, TransferSlip, TransferLine | Circuit de versement, contrôle d'empreinte (RG09–RG12) |
| SD05 | Description | DescriptionUnit, UnitIndex | ISAD(G), communicabilité (RG03), publication (RG05) |
| SD06 | Supports et fichiers | Carrier, DigitalObject, FixityCheck, PreservationAction | Extraction (RG15), risques (RG16), intégrité (RG18), migration (RG19) |
| SD07 | Conservation | ConditionReport, Treatment | Constat (RG20), atelier (RG21) |
| SD08 | Salle de lecture | Reader, ReadingRequest, ReproductionOrder | Lecteurs (RG22), communication (RG23), reproduction (RG24) |
| SD09 | Prêts | ExhibitionLoan, LoanItem | Convention, assurance, état départ / retour (RG25) |
| SD10 | Chariots et tri | Cart, CartEntry, Weeding | Actions groupées, élimination visée (RG26) |
| SD11 | Versement depuis 14 | (add-on) TransferredRecord | Candidats, proposition, copie avec empreinte |
| SD12 | Interopérabilité | — (services) | EAD, EAC-CPF, Dublin Core (RG27) |

## 6. Test de profondeur

- [x] D01–D18 couvertes ou exclues avec raison.
- [x] Chaque sous-domaine a un référentiel ou paramètre, un cycle de vie, un rapport ou un export.
- [x] Matrice ISAD(G) : 26/26 ; ISAAR(CPF) : 4 zones, une exclusion partielle justifiée.
- [x] Comparaison : aucun manque non justifié (portail et numérisation de masse en add-ons).
- [x] 35 classes dans le module + 1 dans l'add-on.
