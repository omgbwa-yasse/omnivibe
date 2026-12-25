# 81 Omni Studio — Étape 1b : référentiel, normes et sous-domaines

Statut : **à valider**.

## 1b.1 Normes et référentiels

| Norme / format | Élément | Couverture | Champ, fonction ou exclusion |
|----------------|---------|------------|------------------------------|
| JSON Schema (2020-12) | Validation des enregistrements selon la définition des champs | Oui | Schéma généré par objet, validé à chaque écriture |
| SemVer 2.0 | Versions des modules Studio | Oui | `StudioModule.version`, règles de compatibilité à l'installation |
| Manifeste Omni (`omni_manifest.yaml`) | Dépendances, permissions, événements, paramètres | Oui | Généré à la publication : un module Studio est un module Omni |
| SPDX (identifiants de licence) | Licence d'un paquet publié | Oui | `StudioPackage.license` |
| Signature de paquet (empreinte SHA-256 + signature de l'éditeur) | Intégrité et origine | Oui | `StudioPackage.checksum`, `signature` ; vérifiées à l'installation |
| OpenAPI 3 | API générée des objets | Oui | Schéma ajouté au schéma Omni |
| MCP | Outils générés (lister, lire, créer, modifier) | Oui | Catalogue § 11 |
| Lois sur les données personnelles | Champs personnels déclarés, durée de conservation | Oui | `FieldDefinition.is_personal`, `retention_days` |

## 1b.2 Logiciels de référence

| Fonction |   Studio | Frappe (Doctype) | Airtable / Baserow | Décision Omni |
|----------|-------------|------------------|--------------------|---------------|
| Champs sur modules natifs | Oui | Oui (Custom Field) | — | **Écartée** (décision 2) → objets d'extension liés |
| Nouveaux objets et relations | Oui | Oui | Oui | **Retenue** |
| Écrans glisser-déposer | Oui | Partiel | Oui | **Retenue** (liste, fiche, formulaire, Kanban ; calendrier version suivante) |
| Automatisations | Oui | Oui (Server Script) | Oui | **Retenue, bornée** (pas de script libre) |
| Export / partage | Module   | App | Modèles partagés | **Retenue** : paquet signé + place de marché |
| Versions et retour arrière | Limité | Git | Historique | **Retenue** (versions de brouillon / publiées) |

## 1b.3 Glossaire

| Terme | Définition | Nom technique |
|-------|------------|---------------|
| Module Studio | Ensemble d'objets, écrans, règles créé dans Studio | `StudioModule` |
| Version | État figé d'un module (brouillon → publié) | `StudioModuleVersion` |
| Objet | Type d'enregistrement (« Défunt », « Parcelle ») | `ObjectDefinition` |
| Champ | Attribut typé d'un objet | `FieldDefinition` |
| Relation | Lien vers un objet Studio ou un objet natif (lecture) | `FieldDefinition(type=relation)` |
| Objet d'extension | Objet Studio rattaché à un objet natif, affiché en onglet | `ObjectDefinition.extends` |
| Liste de valeurs | Choix proposés pour un champ | `ChoiceList`, `ChoiceValue` |
| Enregistrement | Donnée saisie pour un objet | `StudioRecord` |
| Vue | Écran liste, fiche, formulaire, Kanban | `ViewDefinition` |
| Règle | « Quand… si… alors… » | `RuleDefinition`, `RuleRun` |
| Formule | Expression bornée (calcul, condition) | `expression` |
| Rapport | Tableau ou graphique sur un objet | `ReportDefinition` |
| Paquet | Export signé d'une version, installable ailleurs | `StudioPackage` |
| Installation | Paquet installé chez un client | `StudioInstallation` |

## 1b.4 Liste de profondeur

| # | Dimension | Couverture |
|---|-----------|------------|
| D01 | Référentiels | Types de champs, fonctions de formule, gabarits de modules livrés (SD01, SD09) |
| D02 | Types configurables | L'objet Studio est lui-même un type configurable (préfixe, gabarit de numéro, droits) |
| D03 | Métadonnées | Cœur du module : définitions de champs avec validation, obligatoire, défaut, recherchable, personnel |
| D04 | Entrée | Saisie, import Excel/CSV (module 123 : chaque objet devient un type d'import), API |
| D05 | Vie | Modification, historique champ par champ, états définis par le concepteur (champ « statut » avec transitions) |
| D06 | Physique | Exclue (aucun emplacement physique générique au MVP) |
| D07 | Numérique | Champ fichier stocké via l'Archivage s'il est installé, sinon stockage protégé |
| D08 | Mouvements | Exclue (modélisables par l'utilisateur comme objets) |
| D09 | Opérations de masse | Actions groupées sur les listes (modifier un champ, supprimer, exporter) |
| D10 | Sortie | Archivage d'enregistrements, désinstallation d'un module (données exportées d'abord), corbeille |
| D11 | Conformité | Champs personnels, durée de conservation, export de demande d'accès |
| D12 | Organisation | Cloisonnement par entité, droits par objet et action générés dans le moteur de droits |
| D13 | Collaboration | Brouillon partagé entre concepteurs, verrou d'édition d'une version |
| D14 | Interopérabilité | Paquet signé (manifeste + définitions JSON), API OpenAPI, MCP |
| D15 | Publication | Place de marché communautaire : publication, modération, notes, signalements, mises à jour |
| D16 | Recherche et IA | Champs recherchables dans la recherche globale (122) ; aide IA à la conception (module 8) en version suivante |
| D17 | Pilotage | Rapports définis par l'utilisateur ; statistiques d'usage d'un module publié (installations) |
| D18 | Exploitation | Migration des données à la mise à jour d'une version, gabarits idempotents, quotas (nombre d'objets, d'enregistrements) |

## 1b.5 Carte des sous-domaines

| SD | Sous-domaine | Objets | Fonctions et règles clés |
|----|--------------|--------|--------------------------|
| SD01 | Modules et versions | `StudioModule`, `StudioModuleVersion` | Brouillon modifiable, version publiée figée ; compatibilité SemVer ; un module ne peut référencer en écriture que ses propres objets |
| SD02 | Objets et champs | `ObjectDefinition`, `FieldDefinition` (texte, nombre, montant + devise, date, booléen, choix, relation, fichier, formule, statut) | Schéma JSON généré ; renommer un champ conserve ses données ; supprimer un champ utilisé = archivage |
| SD03 | Relations et extensions | Relation Studio ↔ Studio (1-n, n-n), lecture d'un objet natif par son API publique, objet d'extension | Jamais d'écriture dans une table native ; onglet d'extension affiché par point d'extension |
| SD04 | Listes de valeurs | `ChoiceList`, `ChoiceValue` | Libellés multilingues, ordre, archivage |
| SD05 | Enregistrements | `StudioRecord` (données JSON validées, entité, auteur), numérotation par objet | Cloisonnement, historique, corbeille, champs personnels masqués selon les droits |
| SD06 | Écrans | `ViewDefinition` (liste, fiche, formulaire, Kanban), navigation du module | Rendus par des composants génériques du design system ; aucun code fourni par l'utilisateur |
| SD07 | Règles et formules | `RuleDefinition` (déclencheur : création, modification, champ, événement du bus, planifié ; conditions ; actions : modifier un champ Studio, créer un enregistrement Studio, notifier, appeler un outil avec confirmation), `RuleRun` | Langage d'expressions borné ; boucles détectées et stoppées ; journal de chaque exécution |
| SD08 | Rapports et modèles | `ReportDefinition`, modèles de documents (module 121) | Agrégats (nombre, somme, moyenne) par champ et période ; documents PDF à champs dynamiques |
| SD09 | Paquets et publication | `StudioPackage` (version, licence SPDX, empreinte, signature, notes), `StudioInstallation`, `MarketplaceListing`, `Review`, `Report` (signalement) | Export, installation avec simulation, mise à jour avec migration des données, modération avant publication publique |
| SD10 | Droits et exploitation | Permissions générées `studio_<module>.<objet>.<action>`, quotas, gabarits livrés | Mêmes règles que les natifs ; gabarits de départ (registre simple, suivi d'interventions) idempotents |

## 1b.6 Test de profondeur

- [x] D01–D18 couvertes ou exclues avec raison (D06, D08 exclues).
- [x] Chaque sous-domaine a un référentiel ou paramètre, un cycle de vie, un rapport ou export.
- [x] Matrice de conformité sans élément sans décision.
- [x] Comparaison : seul manque assumé = champs sur modules natifs (décision utilisateur).
- [x] Ordre de grandeur : **18 classes**.