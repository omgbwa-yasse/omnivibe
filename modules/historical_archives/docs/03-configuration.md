# 136 Archives historiques — Configuration

## 3.1 Paramètres

Déclarés dans `omni_manifest.yaml` (source de vérité). Portée : organisation puis entité, sauf numérotation (entité).

| Code | Clé | Défaut | Section | Effet |
|------|-----|--------|---------|-------|
| P01–P07 | `numbering.*_pattern` | ENT-, BV-, COM-, REP-, PE-, EL-, LEC-{YYYY}-{SEQ} | Numérotation | Numéros sans trou, verrouillés après usage |
| P08 | `access.default_rule` | `g25` | Accès | RG03 : délai appliqué sans règle (vide = communicable) |
| P09 | `description.dates_within_parent` | oui | Description | RG02 |
| P10 | `description.root_is_fonds` | oui | Description | RG01 |
| P11 | `storage.block_when_full` | oui | Magasins | RG13 |
| P12 | `transfer.unit_level` | `file` | Versements | RG12 |
| P13 | `accession.require_agreement` | oui | Entrées | RG08 |
| P14 | `transfer.accept_with_anomalies` | non | Versements | RG11 |
| P15 | `transfer.default_medium` | `paper` | Versements | RG12 |
| P16 | `environment.temperature_tolerance` | 2 °C | Magasins | RG14 |
| P17 | `environment.humidity_tolerance` | 5 points | Magasins | RG14 |
| P18 | `upload.max_mb` | 2 048 | Numérique | RG17 |
| P19 | `weeding.visa_required` | oui | Entrées | RG26 |
| P20 | `fixity.interval_days` | 365 | Numérique | RG18, tâche quotidienne |
| P21 | `deposit.notice_days` | 90 | Entrées | N05 |
| P22 | `reader.validity_months` | 12 | Salle de lecture | Validité de la carte |
| P23 | `reading.hours` | 8 | Salle de lecture | Retour attendu |
| P24 | `reading.protect_fragile` | oui | Salle de lecture | RG23 |
| P25 | `risk.horizon_years` | 2 | Numérique | RG16 |
| P26 | `loan.max_months` | 6 | Prêts | RG25 |
| P30–P32 | `transfer_records.*` | non / « Archives courantes » / oui | Add-ons | Add-on de versement 14 → 136 |

## 3.2 Listes de valeurs livrées (`defaults.py`, idempotent)

| Liste | Valeurs par défaut |
|-------|--------------------|
| Niveaux de description | Fonds, sous-fonds, série, sous-série, dossier, pièce (rangs 1–6) |
| Types de supports | 36 types en 8 familles : papier (papier, parchemin, registre, carte, affiche) ; photographie (tirage, négatif verre, négatif souple, diapositive, microfilm, microfiche) ; optique (CD-ROM, CD audio, CD-R, DVD, DVD-R, Blu-ray, M-DISC) ; magnétique (bobine, cassette, VHS, Betacam, U-matic, LTO, disquettes 3,5" et 5,25", disque dur) ; électronique (clé USB, carte mémoire, SSD) ; mécanique (vinyle, 78 tours, cylindre) ; fichier natif ; objets (sceau, objet). Chacun avec durée de vie, climat, matériel de lecture, risque et cible de migration |
| Délais de communicabilité | Immédiat, 25, 50, 75, 100 ans, 25 ans après décès, 120 ans après naissance (remplacés par le pack pays) |
| Types de contenants | Boîtes 10 et 15 cm, tiroir à plans, boîte CD/DVD, boîte de bande, boîte VHS, registre à plat |
| Formats | 18 formats PRONOM, préférés (PDF/A, TIFF, JP2, PNG, WAV, FFV1/MKV, ODT, CSV, XML, TXT, ISO) et à migrer (PDF, JPEG, MP3, MP4, DOC, DOCX) |
| Catégories de lecteurs | Chercheur, étudiant, généalogiste, administration, grand public |
| Traitements | Dépoussiérage, reconditionnement, désacidification, restauration, reliure, congélation, moisissures, étuvage de bande, nettoyage de disque |
| Reproductions | Photocopie, numérisation, photo par le lecteur, copie certifiée, copie de fichier (prix en XAF à ajuster) |
| Thésaurus | 11 termes de départ (sujets et genres) |

## 3.3 Séquences

Sept séquences annuelles sans trou (entrée, bordereau, communication, reproduction, prêt, élimination, carte de lecteur), attribuées dans la transaction d'enregistrement.

## 3.6 Contrôles « module configuré »

| Code | Contrôle | Bloquant |
|------|----------|----------|
| C01 | Un niveau « fonds » (rang 1) actif | Oui |
| C02 | Au moins un délai de communicabilité | Oui |
| C03 | Au moins un type de support actif | Oui |
| C04 | Au moins un rayonnage avec une longueur | Non |
| C05 | Catégories de lecteurs | Non |

Les valeurs par défaut satisfont C01–C03 dès la création de l'entité.

## 3.7 Ordre de configuration recommandé

1. Vérifier les délais de communicabilité avec le pack pays (C02) et choisir P08.
2. Décrire les magasins : bâtiments, salles (cibles de climat), rayonnages (longueur).
3. Compléter les types de supports : marquer « matériel de lecture disponible » selon l'équipement réel.
4. Créer les producteurs principaux et les fonds racines.
5. Régler la salle de lecture (catégories, P22–P24) et les prix de reproduction.
6. Si 14 est utilisé : activer l'add-on de versement, régler P30–P32.

## 3.8 Add-ons et interfaces

| Add-on | Ajoute | Requiert |
|--------|--------|----------|
| `historical_archives_transfer` | Candidats et proposition depuis 14, récupération des fichiers (fetcher `records`), suivi des documents versés, P30–P32 | 14 Archivage configuré |
| `historical_archives_portal` (à venir) | Catalogue public, demandes en ligne | — |
| `historical_archives_digitization` (à venir) | Campagnes de numérisation | — |

Interface publique : `register_fetcher`, `new_slip`, `add_slip_line`, `storage.save`, `storage.read`.

## 3.9 Stockage

Si le module 14 est installé, les fichiers utilisent sa couche de stockage (disque local, S3, OneDrive, Google Drive, Box, Dropbox, WebDAV selon les add-ons de 14 et la configuration active de l'entité). Sinon, dossier privé du serveur. Aucun fichier n'a d'URL publique : le téléchargement passe par l'API et contrôle la communicabilité.
