# 136 Archives historiques — Spécification fonctionnelle

## 2.1 Arbre des fonctionnalités

| Code | Fonctionnalité | MoSCoW | Cible |
|------|----------------|--------|-------|
| F01 | Décrire un fonds et sa hiérarchie (ISAD(G)) | Doit | MVP |
| F02 | Gérer les producteurs (ISAAR(CPF)) et leurs relations | Doit | MVP |
| F03 | Valider, publier, retirer une description | Doit | MVP |
| F04 | Enregistrer une entrée (versement, don, dépôt, achat, legs, échange, revendication) | Doit | MVP |
| F05 | Traiter un bordereau de versement (réception, contrôle, acceptation, intégration) | Doit | MVP |
| F06 | Verser depuis l'Archivage (14) | Devrait | Add-on `historical_archives_transfer` |
| F07 | Décrire les magasins (bâtiments, salles, rayonnages) | Doit | MVP |
| F08 | Gérer les contenants et leur emplacement | Doit | MVP |
| F09 | Déplacer un contenant (seul ou par chariot) | Doit | MVP |
| F10 | Enregistrer les supports de tout type | Doit | MVP |
| F11 | Extraire le contenu des supports (CD, DVD, bandes, disquettes, clés…) | Doit | MVP |
| F12 | Déposer et consulter des fichiers numériques | Doit | MVP |
| F13 | Contrôler l'intégrité des fichiers | Doit | MVP |
| F14 | Planifier et réaliser une migration de format | Devrait | MVP |
| F15 | Repérer les supports à risque | Doit | MVP |
| F16 | Constats d'état et traitements de conservation | Devrait | MVP |
| F17 | Suivre le climat des magasins | Devrait | MVP |
| F18 | Inscrire les lecteurs | Doit | MVP |
| F19 | Communiquer un document en salle de lecture (avec dérogation) | Doit | MVP |
| F20 | Chariots et actions groupées | Devrait | MVP |
| F21 | Commander des reproductions | Devrait | MVP (facturation : add-on avec 17 Ventes) |
| F22 | Prêter pour une exposition | Pourrait | MVP |
| F23 | Trier et éliminer avec visa | Devrait | MVP |
| F24 | Exporter et importer en EAD, exporter EAC-CPF et Dublin Core | Doit | MVP |
| F25 | Indexer avec le thésaurus | Devrait | MVP |
| F26 | Tableau de bord et rapports | Doit | MVP |
| F27 | Portail public de recherche et de demande | Devrait | Add-on `historical_archives_portal` |
| F28 | Campagnes de numérisation de masse | Pourrait | Add-on `historical_archives_digitization` |
| F29 | Paquets OAIS signés (SIP/AIP/DIP), SEDA | Pourrait | Add-on Préservation numérique |

## 2.2 Grille des fonctionnalités standard (objets principaux)

Légende : DU = unité de description, AC = entrée, BV = bordereau, CA = support, DO = fichier, RQ = communication.

| # | DU | AC | BV | CA | DO | RQ |
|---|----|----|----|----|----|----|
| S01 Création | Oui, cote + titre + niveau | Oui, numéro auto | Oui, ou par l'add-on | Oui, extraction posée selon le type | Par dépôt de fichier | Oui, contrôles RG22 |
| S02 Modification | Oui ; verrouillée en lecture si l'objet est final | Jusqu'à « Traité » | Lignes jusqu'à « Reçu » (RG09) | Oui | Rôle et format seulement | Jusqu'à « Approuvé » |
| S03 Duplication | Non (la cote est unique) | Non | Non | Non | Non | Non |
| S04 Archivage | Oui (kit T6) | Oui | Oui | Oui | Oui | Oui |
| S05 Suppression | Interdite (409) ; archivage | Interdite | Interdite | Interdite | Interdite | Interdite |
| S06 Numérotation | Cote saisie | P01 | P02 | — | — | P03 |
| S07 Vues de liste | Filtres niveau, parent, statut, producteur | Méthode, statut, date | Statut, origine | Type, extraction, localisation, état | Origine, intégrité | Statut, lecteur, date |
| S08 Vues enregistrées | Noyau | Noyau | Noyau | Noyau | Noyau | Noyau |
| S09 Recherche | Cote, titre ; recherche globale (122) | Numéro | Numéro | Code-barres | Nom de fichier | Numéro |
| S10 Actions groupées | Chariot | — | — | Chariot | — | — |
| S11 Import | EAD | Import générique (103) | Add-on 14 | Import générique | Dépôt multiple | — |
| S12 Export | EAD, DC, Excel | Excel, registre R05 | Excel | Excel, R02 | Excel | Excel, R04 |
| S13 Pièces jointes | Fichiers = objets numériques | Acte de don (noyau) | Fichiers versés | — | — | — |
| S14–S16 Discussion, historique, activités | Noyau (audit sur chaque transition) | idem | idem | idem | idem | idem |
| S17 Notifications | N06 | N05 | N01, N02 | N03 | N04 | N07 |
| S18 Impression | Instrument de recherche R01 | Registre R05 | Bordereau | Étiquettes (codes-barres) | — | Bulletin |
| S20 Champs personnalisés | Omni Studio (81) | idem | idem | idem | idem | idem |
| S21 Validation | États validé / publié | Reçu / traité | 4 étapes | — | — | Approbation |
| S22 Multi-entité | Cloisonnement T10 (testé) | idem | idem | idem | idem | idem |
| S24 Portail | Add-on portail | — | — | — | Copie de consultation | Add-on portail |
| S26 Tâches planifiées | — | Fin de dépôt | — | — | Intégrité (P20) | Retards |
| S27 API | REST + EAD/DC | REST | REST + add-on | REST | Dépôt / téléchargement | REST |
| S29 Données personnelles | `personal_data`, RG05 | Provenance = contact (125) | — | — | — | Lecteur = contact |
| S30 Hors-ligne | Non (pas d'usage terrain) | | | | | |
| S32 Type configurable | Niveau | Méthode (liste fermée, norme) | Origine | Type de support (T1) | Format (T1) | Catégorie de lecteur |
| S34 Emplacement | Via contenant | — | — | Contenant → rayonnage → salle → bâtiment (T3) | Stockage | — |
| S35 Mouvements tracés | — | — | Étapes horodatées qui / quand (T4) | Localisation (salle, atelier, prêt) | — | T4 |
| S36 Chariot | Oui | — | — | Oui | — | — |
| S37 Garde-fou | Suppression refusée, référentiels archivés | idem | idem | idem | idem | idem |
| S38 Versions | — | — | — | — | Fichier dérivé (`derived_from`) | — |
| S39 Signature | Exclu (add-on Signature de 14) | | | | | |
| S40 Interopérabilité | EAD, DC | — | EAD en import | — | — | — |
| S41 Indexation | Thésaurus (F25) | — | — | — | — | — |
| S42 Quotas | Taille maximale (P18) ; stockage du forfait via 14 | | | | | |

## 2.3 Fiches détaillées

### F01 — Décrire un fonds et sa hiérarchie
**Acteurs** : archiviste. **Déclencheur** : entrée traitée ou reprise d'un fonds ancien.
**Déroulement** : 1) créer l'unité racine (niveau fonds, cote, intitulé, dates, importance, producteur) ; 2) créer les séries, sous-séries, dossiers, pièces sous leur parent ; 3) remplir les éléments ISAD(G) ; 4) rattacher les supports et les contenants.
**Variantes** : 1a. Import d'un EAD sous une unité (F24). 2a. P10 = non : une unité sans parent peut avoir un autre niveau.
**Règles** : RG01, RG02, RG03. **Écran** : Description › Unités de description.
**Critères** :
- Étant donné un fonds, quand on crée sous lui une unité de niveau « Fonds », alors l'enregistrement est refusé (RG01).
- Étant donné une série 1960–1970 et P09 = oui, quand on crée un dossier commençant en 1940, alors il est refusé (RG02).
- Étant donné une série soumise au délai de 25 ans, quand on crée un dossier de fin 2010 sans délai propre, alors il est communicable le même jour de 2035 (RG03).

### F03 — Valider, publier, retirer
**Acteurs** : archiviste (valider), directeur (publier, retirer).
**Déroulement** : brouillon → valider (RG04) → publier (RG05) → retirer (motif obligatoire, enfants retirés aussi).
**Critères** :
- Une unité sans dates ne peut pas être validée (RG04).
- Une série ne peut pas être publiée avant son fonds (RG05).
- Une unité contenant des données personnelles et non encore communicable ne peut pas être publiée (RG05).

### F04 — Enregistrer une entrée
**Acteurs** : archiviste. **Déroulement** : brouillon (numéro P01) → reçu → traité ; refus motivé possible.
**Règles** : RG07 (dépôt avec date de fin, achat avec prix), RG08 (acte signé pour don, dépôt, achat, legs si P13 ; au moins une unité décrite).
**Critères** : un don sans acte signé ne passe pas à « Traité » ; un dépôt sans date de fin est refusé.

### F05 — Traiter un bordereau de versement
**Acteurs** : service versant (propose), archiviste (reçoit, contrôle), directeur (accepte, intègre).
**Déroulement** : 1) proposer avec ses lignes (boîtes physiques, fichiers) ; 2) recevoir (au moins une ligne, RG09) ; 3) contrôler : chaque fichier est récupéré et son SHA-256 recalculé, les lignes physiques absentes sont cochées « manquantes » (RG10) ; 4) accepter (RG11) ; 5) choisir l'unité parente et intégrer : une unité par ligne, au niveau P12, avec support (papier par défaut P15) ou fichier, et création de l'entrée si besoin (RG12).
**Exceptions** : 4a. Empreinte différente ou ligne manquante → refus, sauf P14. 5a. Pas d'unité parente → refus.
**Événements** : `historical_archives.transfer.received`, `.checked`, `.accepted`, `.integrated`, `.refused`.
**Critères** : un bordereau intégré crée autant d'unités que de lignes non manquantes ; un fichier altéré bloque l'acceptation.

### F06 — Verser depuis l'Archivage (add-on)
**Acteurs** : archiviste. **Préconditions** : 14 configuré.
**Déroulement** : la liste des candidats montre les documents de 14 au sort final « conserver » (et « trier » échus si P32) jamais versés ; l'archiviste en choisit et propose un bordereau ; le contrôle copie chaque fichier (jamais de déplacement) et compare l'empreinte de 14 ; l'intégration marque les documents comme versés ; un refus les remet dans la liste.
**Variante** : P30 = oui → chaque document « conservé » rejoint le bordereau automatique du jour.

### F11 — Extraire le contenu d'un support
**Acteurs** : archiviste numérique. **Déclencheur** : support dont le type « contient des données » (CD, DVD, bande, disquette, clé, disque, vinyle…).
**Déroulement** : le support est créé « À extraire » (RG15) ; l'opérateur lit le support et dépose le fichier obtenu (image ISO, WAV, MKV…) en le liant au support ; le support passe « Extrait » ; en cas d'échec, « Échec, à refaire », puis « Illisible » au dernier essai.
**Critères** : un CD-R créé est « À extraire » ; un dépôt de fichier lié le passe « Extrait » et lève l'alerte d'obsolescence.

### F13 — Contrôler l'intégrité
La tâche quotidienne recalcule l'empreinte des fichiers non contrôlés depuis P20 jours (500 par passage) ; une différence ou un fichier illisible enregistre un contrôle négatif et émet `historical_archives.fixity.failed` (N04). Contrôle manuel : action « verify ».

### F15 — Repérer les supports à risque
Un support est à risque (RG16) si : sa fin de vie estimée (année + durée de vie du type) arrive dans moins de P25 ans ; son contenu n'est pas extrait et le lecteur n'est pas disponible ou le risque d'obsolescence est élevé ; son état est mauvais ou critique ; il est illisible. Rapport R02, indicateur du tableau de bord.

### F19 — Communiquer en salle de lecture
**Acteurs** : agent de salle, lecteur. **Déroulement** : demande (RG22 : carte active, valide, règlement accepté, limite quotidienne de la catégorie) → approbation (RG23) → communication (retour attendu à +P23 heures) → retour. Refus et annulation motivés.
**RG23** : unité retirée refusée ; unité non communicable : dérogation + référence + droit `derogate_readingrequest` ; support absent refusé ; original en état critique → copie numérique seulement (P24), refus s'il n'y a pas de copie.
**Critères** : un agent sans droit de dérogation ne peut pas approuver une demande sur un dossier fermé ; un registre critique sans copie est refusé.

### F21 — Reproductions
Montant = pages × prix unitaire du type (RG24) ; refus si la catégorie de lecteur ne peut pas commander ou si l'unité n'est pas communicable.

### F22 — Prêter pour une exposition
Durée maximale P26 ; support critique jamais prêté ; envoi seulement avec convention signée, valeur assurée et supports en place ; état au départ et au retour enregistré (RG25).

### F23 — Trier et éliminer
Proposition rattachée à une entrée → visa (autorité et référence obligatoires si P19) → destruction horodatée (RG26).

### F24 — Interopérabilité
Export EAD 2002 d'une unité et de toute sa descendance (éléments ISAD(G), producteur, contenants, fichiers, indexation) ; import EAD sous une unité, transactionnel (tout ou rien), refus d'un fichier qui n'est pas de l'EAD (RG27) ; export EAC-CPF d'un producteur ; export OAI-DC des unités publiées.

## 2.4 Règles de gestion

| Code | Règle | Paramètre | Fonctionnalités |
|------|-------|-----------|-----------------|
| RG01 | Rang du niveau d'un enfant > rang du parent ; pas de boucle ; racine = fonds | P10 | F01 |
| RG02 | Début ≤ fin ; dates dans celles du parent | P09 | F01 |
| RG03 | Date de communicabilité = date de départ (fin de l'unité, naissance ou décès) + délai ; délai hérité du parent, sinon délai par défaut | P08 | F01, F19 |
| RG04 | Validation : cote, titre, dates, importance (fonds et sous-fonds), producteur (ou parent) | — | F03 |
| RG05 | Publication : parent publié ; pas de données personnelles non communicables | — | F03 |
| RG06 | Indexation par des termes actifs existants | — | F25 |
| RG07 | Dépôt : date de fin ; achat : prix | — | F04 |
| RG08 | Acte signé (hors versement) et au moins une unité ou un bordereau avant « Traité » | P13 | F04 |
| RG09 | Lignes modifiables seulement au statut « Proposé » ; bordereau sans ligne non recevable | — | F05 |
| RG10 | Contrôle : récupération et SHA-256 de chaque fichier ; lignes cochées manquantes | — | F05, F06 |
| RG11 | Acceptation refusée s'il reste une ligne manquante ou altérée | P14 | F05 |
| RG12 | Intégration : unité parente obligatoire, niveau P12, support par défaut P15, création de l'entrée | P12, P15 | F05 |
| RG13 | Capacité du rayonnage : somme des métrages des contenants ≤ longueur | P11 | F08, F09 |
| RG14 | Relevé hors plage : écart à la cible > tolérance | P16, P17 | F17 |
| RG15 | Support porteur de données → « À extraire » ; année plausible | — | F10, F11 |
| RG16 | Risques d'un support | P25 | F15 |
| RG17 | Fichier non vide, ≤ P18 Mo ; empreinte et format identifiés | P18 | F12 |
| RG18 | Contrôle d'intégrité ; alerte si différent | P20 | F13 |
| RG19 | Migration : source fichier ou support (exclusif) ; résultat dans la même unité, dérivé de la source | — | F14 |
| RG20 | Constat critique = priorité urgente ; l'état du support suit le constat | — | F16 |
| RG21 | Traitement : support en place au départ, à l'atelier pendant, état mis à jour au retour | — | F16 |
| RG22 | Lecteur actif, valide, règlement accepté, limite quotidienne | P22 | F18, F19 |
| RG23 | Communicabilité, dérogation et droit, support présent, original fragile → copie | P24 | F19 |
| RG24 | Reproduction : catégorie autorisée, unité communicable, montant calculé | — | F21 |
| RG25 | Prêt : durée max, convention, assurance, supports en place et non critiques | P26 | F22 |
| RG26 | Élimination avec visa | P19 | F23 |
| RG27 | Import EAD : XML valide, archdesc, unitid sur chaque composant | — | F24 |

## 2.5 Notifications

| Code | Événement | Destinataires | Canaux | Répétition |
|------|-----------|---------------|--------|-----------|
| N01 | `transfer.received` | Archivistes | In-app, email | Immédiat |
| N02 | `transfer.integrated` / `.refused` | Service versant | In-app, email | Immédiat |
| N03 | Support à risque (tableau de bord, R02) | Archiviste numérique | In-app | Quotidien |
| N04 | `fixity.failed` | Archiviste numérique, directeur | In-app, email | Immédiat |
| N05 | `deposit.ending` | Directeur | In-app, email | Quotidien jusqu'à l'échéance |
| N06 | `environment.alert` | Magasinier, restaurateur | In-app, email, SMS (add-on) | À chaque relevé hors plage |
| N07 | `reading.overdue` | Agent de salle | In-app | Quotidien |

## 2.6 Rapports

| Code | Rapport | Route | Droit |
|------|---------|-------|-------|
| R01 | Instrument de recherche (arbre) | `POST units/{id}/finding-aid`, EAD | view_descriptionunit |
| R02 | Supports à risque | `reports/carriers-at-risk` | report |
| R03 | Occupation des rayonnages | `shelves/{id}/occupancy`, `reports/shelves` | report |
| R04 | Activité de la salle de lecture (année) | `reports/reading-room?year=` | report |
| R05 | Registre des entrées (année) | `reports/accessions?year=` | report |
| R06 | État des fonds (ml, supports par famille, volume numérique) | `reports/holdings` | report |

Tableau de bord : 10 indicateurs (`dashboard.py`), recalculés à l'affichage.

## 2.7 Droits par défaut

| Action | Directeur | Archiviste | Magasinier | Restaurateur | Archiviste numérique | Agent de salle |
|--------|-----------|------------|------------|--------------|----------------------|----------------|
| Décrire, valider | ✓ | ✓ | — | — | ✓ | — |
| Publier, retirer | ✓ | — | — | — | — | — |
| Entrées : traiter | ✓ | ✓ | — | — | — | — |
| Bordereaux : recevoir, contrôler | ✓ | ✓ | ✓ | — | ✓ | — |
| Bordereaux : accepter, intégrer, refuser | ✓ | — | — | — | — | — |
| Contenants : déplacer | ✓ | ✓ | ✓ | — | — | — |
| Supports : extraire | ✓ | — | — | — | ✓ | — |
| Constats, traitements | ✓ | — | — | ✓ | — | — |
| Communications : servir | ✓ | ✓ | — | — | — | ✓ |
| Dérogation | ✓ | — | — | — | — | — |
| Éliminations : approuver | ✓ | — | — | — | — | — |
| Rapports | ✓ | ✓ | ✓ | ✓ | ✓ | — |

Séparation des tâches : celui qui accepte un bordereau ou approuve une élimination est le directeur, pas l'archiviste qui l'a préparé.
