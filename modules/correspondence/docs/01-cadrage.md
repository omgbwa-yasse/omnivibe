# 116 Correspondances — Étape 1 : cadrage

Statut : **validé** (« finalise », 29/11/2026) avec les trois recommandations : Django 5, socle de droits dans le noyau, interface en français
Mode : **reprise** (le module existe déjà, voir § 2)

## 1. Récapitulatif

| # | Information | Valeur retenue |
|---|-------------|----------------|
| 1 | Module | 116 Correspondances, identifiant technique `correspondence` |
| 2 | Type | Module transversal (bloc Collaboration), pas d'add-on parent |
| 3 | Problème résolu | Le courrier entrant et sortant est tenu sur un cahier papier ou dans Excel : pertes, absence de suivi des délais, impossible de savoir qui traite quoi |
| 3 | Utilisateurs (postes) | Agent du bureau du courrier (enregistre), chef du courrier ou secrétaire général (impute, suit), responsable d'unité (traite, répond), directeur ou maire (consulte, valide les réponses sensibles) |
| 4 | Modules requis | 9 Contacts (expéditeur et destinataire) ; noyau 1–7 implicite (Organisations pour les unités d'imputation, Utilisateurs pour les acteurs, Audit pour le journal) |
| 4 | Requis configurés | Aucun pour le module ; les add-ons Documents numériques et Registre légal exigent 14 Archivage configuré |
| 5 | Add-on obligatoire | Registre chronologique (intégré au module : numérotation et non-suppression) |
| 5 | Add-on conditionnel | Workflow d'imputation : obligatoire dès 2 unités destinataires, grâce de 30 jours ; Registre légal inaltérable : obligatoire avec 105 Administration publique |
| 5 | Add-ons facultatifs | Les 10 autres de la section 9 (documents numériques, tâches, délais et relances, parapheur, courriel entrant, classement IA, accusé de réception, modèles, recommandé électronique, suivi par l'expéditeur) |
| 6 | Contraintes | Données personnelles (expéditeurs particuliers : pack pays, ex. loi camerounaise 2024-017) ; courrier confidentiel à accès restreint ; registre non modifiable a posteriori (numéro, date, expéditeur) |
| 7 | Périmètre MVP | Voir § 4 |

Profondeur de dépendances : `correspondence → contacts` = **1 niveau** hors noyau. Conforme (≤ 3).

## 2. Inventaire de l'existant

| Élément | Fichier | État |
|---------|---------|------|
| Modèle `Mail` (numéro, sens, date, correspondant, objet, canal, priorité, confidentiel, statut, unité, échéance, réponse à, résumé) | `models.py` | Fonctionne |
| Modèle `MailCounter` (numérotation verrouillée par entité, sens, année) | `models.py` | Fonctionne |
| API générique `Resource` (liste, fiche, création, PATCH ; suppression refusée) | `urls.py`, `omni/resource.py` | Fonctionne, mais hors normes (§ 3) |
| Événements `mail.registered`, `mail.updated` | `manifest.yaml` | `mail.assigned`, `mail.answered` déclarés mais jamais émis |
| Tests API (9) | `tests/test_correspondence.py` | Passent |
| Écrans registre, enregistrement, fiche + panneau de traitement, réponse, fil | `frontend/src/app/mail/` | Fonctionnent, testés dans Chromium |

## 3. Écarts avec les règles du skill

| # | Règle | Existant | Correction proposée |
|---|-------|----------|---------------------|
| E1 | Django 5 + DRF, OpenAPI (drf-spectacular) | Django 4.2, vues JSON maison (`Resource`) | Passer à DRF + drf-spectacular (déjà installés) ; Django 5 → voir question 1 |
| E2 | Transitions uniquement par services, une action d'API par transition | Le statut se change librement par PATCH, n'importe quel statut vers n'importe quel autre | Couche `services/`, actions `POST /mails/{id}/assign/`, `/start/`, `/answer/`, `/close/` ; `status` en lecture seule |
| E3 | Permissions à chaque requête, par poste | Aucune authentification, aucun droit | Dépend du moteur de droits (module 2), qui n'existe pas encore → question 2 |
| E4 | `OmniModel` : UUID, `created_by`, `updated_by` | Clé entière, pas d'auteur | Créer `OmniModel` dans le noyau ; migration de `Mail` |
| E5 | Événements émis après commit | Émis avant la fin de la transaction | `transaction.on_commit` |
| E6 | Journal d'audit (module 6) sur chaque écriture | Absent | Journal minimal dans le noyau |
| E7 | Manifeste `omni_manifest.yaml` (permissions, actions, MCP) | `manifest.yaml` sans actions ni MCP | Compléter ; garder le nom actuel (lu par le registre) ou renommer → décision à l'étape 5 |
| E8 | Interface en français par défaut, textes via i18next | Interface en anglais, textes en dur | i18next, français par défaut, anglais en second → question 3 |
| E9 | Objet commun `contacts.Party` | `contacts.Contact` | Garder `Contact` (déjà référencé partout) ; noter l'écart de nommage |
| E10 | Tests nommés par activité, factory_boy, Playwright, couverture 90 % des services | Tests API sans codes d'activité ; Playwright hors dépôt | Réécrire selon la matrice de traçabilité |
| E11 | Champs sensibles déclarés | `confidential` existe, mais rien n'est masqué | Objet et résumé masqués aux non-habilités si `confidential` |

## 4. Périmètre MVP proposé

**Inclus**
- Enregistrer un courrier entrant ou sortant (numéro d'ordre automatique, jamais réutilisé).
- Imputer à une unité, réimputer, fixer une échéance.
- Prendre en charge, répondre (courrier sortant lié), clôturer, classer sans suite (avec motif).
- Suivre : à traiter, en retard, par unité ; fil courrier ↔ réponses.
- Courrier confidentiel : visible seulement par les habilités.
- Journal de chaque action sur un courrier (historique dans la fiche).

**Exclus du MVP (add-ons, plus tard)** : pièces jointes et numérisation, parapheur, circuit de visas, courriel entrant, accusé de réception automatique, relances automatiques, classement IA, MCP.

## 5. Hypothèses

- H1. Un courrier n'a qu'une unité d'imputation à la fois (pas de copies pour information au MVP).
- H2. « Classer sans suite » est un état final distinct de « Clôturé ».
- H3. Le numéro, la date et le sens ne sont plus modifiables après l'enregistrement ; l'objet et le correspondant restent corrigibles, avec trace dans le journal.
- H4. Les identifiants techniques restent en anglais (`Mail`, `assigned`), conformément à votre consigne précédente ; seule l'interface passe en français.

## 6. Points ouverts — décisions attendues

1. **Django 5** : le skill l'exige, le projet est en 4.2. Monter maintenant (impact limité, aucun code spécifique à 4.2), ou rester en 4.2 LTS ?
2. **Droits** : le module ne peut pas respecter E3 sans authentification ni moteur de droits. Je propose de construire d'abord un socle minimal dans le noyau (connexion, postes, permissions `correspondence.*`, périmètre par entité), puis de le brancher ici. Ou bien livrer Correspondances sans droits et les ajouter ensuite ?
3. **Langue de l'interface** : passer toute l'interface en français par défaut (i18next, anglais disponible), comme le demande le skill ?
