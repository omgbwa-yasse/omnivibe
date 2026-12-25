# 9 Contacts / CRM — Étape 1 : cadrage

Statut : **validé** (« finalise », 29/11/2026) avec les trois recommandations : MVP sans segments ni pipeline, clé UUID, données personnelles réservées à l'agent du courrier et au secrétaire général
Mode : **reprise** (le module existe, voir § 2)

## 1. Récapitulatif

| # | Information | Valeur retenue |
|---|-------------|----------------|
| 1 | Module | 9 Contacts / CRM, identifiant technique `contacts` |
| 2 | Type | Module transversal (Collaboration). **Objet commun** du noyau de données (spec § 16) : le tiers « personne ou organisation » que les autres modules étendent (expéditeur 116, patient 39, élève 42, membre 79, fournisseur 18…) |
| 3 | Problème résolu | Les mêmes personnes et organisations sont saisies plusieurs fois, dans des cahiers ou des fichiers Excel différents, avec des coordonnées contradictoires |
| 3 | Utilisateurs (postes) | Agent du courrier et secrétariat (créent et corrigent), responsables d'unité (consultent), administrateur des données (fusionne les doublons, archive), délégué à la protection des données (accès aux données personnelles) |
| 4 | Modules requis | Aucun hors noyau (Organisations pour le cloisonnement, Utilisateurs pour les droits, Audit pour le journal). Profondeur 0 |
| 4 | Requis configurés | Aucun |
| 5 | Add-on obligatoire | **Dédoublonnage** (spec § 15) : intégré au module (détection à la saisie, fusion) |
| 5 | Add-on conditionnel | **Gestion des consentements** : obligatoire quand le pack pays de l'entité comporte une loi sur les données personnelles (Cameroun : loi n° 2024/017 ; Canada : Loi 25, LPRPDE) |
| 5 | Add-ons facultatifs | Enrichissement de fiches, scan de cartes de visite |
| 6 | Contraintes | Données personnelles des **personnes physiques** (courriel, téléphone, adresse, notes) : accès restreint et masquable ; fiche jamais supprimée si elle est liée à un courrier (archivage à la place) ; historique des modifications |
| 7 | Périmètre MVP | Voir § 4 |

## 2. Inventaire de l'existant

| Élément | État |
|---------|------|
| Modèle `Contact` (type, nom, organisation de rattachement, fonction, courriel, téléphone, adresse, ville, pays, étiquettes, notes), clé entière | Fonctionne ; 6 fiches de démonstration |
| API générique `Resource` (liste, fiche, création, PATCH, **suppression autorisée**) | Fonctionne, hors normes |
| Écrans : liste en cartes, fiche avec historique des courriers, création | Fonctionnent, traduits ; **pas de modification** ni d'archivage |
| Événements déclarés : `contact.created` (émis), `contact.merged` (**jamais émis**) | Partiel |
| Tests : couverts indirectement par Correspondances et `tests/test_api.py` | Aucun test propre au module |
| Dépendant : `Mail.correspondent` → `Contact` (PROTECT) | À préserver |

## 3. Écarts avec les règles du skill

| # | Règle | Existant | Correction proposée |
|---|-------|----------|---------------------|
| E1 | Services, une fonction par activité ; vues minces DRF + OpenAPI | `Resource` générique, pas de services | `services/`, `selectors.py`, `api/` DRF, comme 116 |
| E2 | Permissions par poste à chaque requête | Seul l'accès à l'entité est vérifié ; toute personne connectée crée, modifie et **supprime** | Droits `contacts.*` (consulter, créer, modifier, fusionner, archiver, données personnelles) |
| E3 | `OmniModel` (UUID, auteurs) | Clé entière, pas d'auteur | Passage à `OmniModel` → question 2 |
| E4 | Champs sensibles déclarés et masquables | Rien de déclaré | Courriel, téléphone, adresse, notes des **personnes** masqués sans `contacts.view_personal_data` |
| E5 | Dédoublonnage obligatoire (catalogue § 15) | Absent : deux « Ministère des Finances » peuvent coexister | Détection à la création (nom normalisé, courriel, téléphone) et fusion qui reporte les courriers sur la fiche conservée |
| E6 | Pas de suppression d'un objet référencé | Suppression possible (bloquée en base par PROTECT seulement si un courrier existe → erreur 500) | Archivage (`is_active`), jamais de suppression par l'API |
| E7 | Journal d'audit, événements après commit | Absent ; `contact.merged` jamais émis | Journal + `contact.created/updated/merged/archived` après commit |
| E8 | Tests nommés par activité, Playwright | Aucun | Suite complète + parcours web |
| E9 | Écran par activité | Ni modification, ni archivage, ni fusion | Écrans correspondants |

## 4. Périmètre MVP proposé

**Inclus**
- Créer une fiche personne ou organisation, rattacher une personne à une organisation.
- Alerte de doublon possible à la création (sans bloquer : l'utilisateur confirme).
- Modifier une fiche ; archiver et réactiver (une fiche archivée n'est plus proposée dans les listes de choix, mais reste visible dans l'historique des courriers).
- Fusionner deux fiches : les courriers et les personnes rattachées passent sur la fiche conservée ; l'autre est archivée avec un lien vers la conservée.
- Rechercher (nom, courriel, téléphone, ville), filtrer par type et par étiquette.
- Fiche : coordonnées, personnes rattachées, courriers échangés, historique des modifications.
- Masquage des données personnelles selon les droits.

**Exclus du MVP (plus tard ou add-ons)** : pipeline commercial et opportunités, segments dynamiques, consentements (add-on conditionnel), enrichissement, import en masse (module 123).

## 5. Hypothèses

- H1. Le dédoublonnage compare, dans la même entité : le nom normalisé (sans accents, casse ni ponctuation), le courriel et le téléphone (chiffres seuls).
- H2. Une organisation ne peut pas être rattachée à une autre organisation (pas de hiérarchie au MVP).
- H3. Les données personnelles masquables ne concernent que les personnes physiques ; les coordonnées d'une organisation sont publiques dans l'entité.
- H4. Le nom « Contact » est conservé (le skill parle de `contacts.Party`) : il est déjà référencé par Correspondances.

## 6. Points ouverts — décisions attendues

1. **Périmètre** : le catalogue cite aussi « segments, pipeline ». Je propose de les exclure du MVP (ils relèvent du commercial, phase 2) et de livrer fiches, dédoublonnage, fusion, archivage et historique. D'accord ?
2. **Clé UUID** : passer `Contact` à `OmniModel` (UUID) comme `Mail`. Cela change la clé étrangère `Mail.correspondent` ; en développement, les données de démonstration sont recréées par `seed_correspondence_demo`. D'accord ?
3. **Données personnelles** : masquer courriel, téléphone, adresse et notes des personnes physiques pour les postes sans le droit `contacts.view_personal_data` (par défaut : agent du courrier et secrétaire général l'ont, chefs de service et maire non). D'accord avec cette répartition ?
