# Modules fondamentaux du noyau : analyse et plan (mode reprise)

Date : 2026-12-21. **Statut : plan validé et livré (v1.0.0 des quatre modules).** Modules concernés : 1 Organisations, 2 Utilisateurs et accès, 3 Registre, 6 Audit et sécurité.

## 1. Inventaire

| Module | Dossier `modules/` | Ce qui existe déjà dans `omni/` | Manque |
|--------|--------------------|----------------------------------|--------|
| 1 Organisations | Coquille (apps.py, models vides) | `Organisation`, `Entity`, `Unit`, `Position`, `Assignment` (omni/core/models.py) ; API entités en lecture + création par superutilisateur ; ressource `units` | API et écrans pour unités (arbre), postes, affectations ; unité/poste actifs ou archivés ; responsable d'unité ; code d'unité ; événements `org.*` ; garde-fous de suppression ; valeurs par défaut ; audit des changements |
| 2 Utilisateurs | Coquille | Connexion par jeton, 2FA TOTP + codes de secours, règle 2FA par organisation, `Grant` (droit poste/utilisateur, portée, refus, dates), moteur `permissions.py` | Gestion des comptes (création, désactivation, réinitialisation du mot de passe), droits par poste (matrice poste × permission), délégations et intérims datés (champ `delegated_by` présent mais inutilisé), catalogue des permissions déclarées par les manifestes, « que peut faire X ? », révocation des jetons, groupes |
| 3 Registre | Coquille | Manifestes, graphe de dépendances, `check-deps`, activation par entité (`activation.py`), API `/modules` | Fiche module (dépendances, dépendants, add-ons, paramètres, contrôles de configuration, événements), refus de désactiver un module dont un autre activé dépend, état « configuré » agrégé par entité |
| 6 Audit | Coquille | `AuditLog` + `audit.log()` / `history()`, utilisés par les modules métier | Consultation du journal (filtres, export CSV), journal des connexions (réussies, échouées, 2FA), journal non modifiable (refus update/delete), purge selon durée de conservation paramétrable, historique par objet exposé en API |

Décision d'architecture proposée : **les modèles restent dans `omni/core`** (ils sont référencés par toutes les migrations existantes ; les déplacer casserait les bases installées). Les modules 1, 2, 3 et 6 portent les **services, API, paramètres, contrôles, événements, écrans et tests**. Les nouveaux modèles propres à un module (ex. `LoginEvent`) vivent dans ce module.

## 2. Écarts avec les règles Omni

- Écritures sur l'organisation sans journal ni événement (création d'entité dans `omni/api.py`).
- Aucune notion d'actif/archivé sur Unit et Position : une unité supprimée emporte ses postes et affectations (CASCADE) → perte de l'historique des droits.
- `Assignment.delegated_by` jamais exploité ; pas de règle d'intérim.
- `AuditLog` modifiable et supprimable par l'admin Django.
- Pas de liste des permissions disponibles : les droits se saisissent en texte libre (`permission` CharField).

## 3. Périmètre proposé (MVP)

### Module 1 — Organisations
- F01 Arbre des unités (créer, renommer, déplacer, archiver ; refus de cycle ; refus d'archiver une unité avec postes occupés).
- F02 Postes (créer, archiver ; refus si affectation active).
- F03 Affectations datées (affecter, mettre fin, intérim/délégation avec date de fin obligatoire).
- F04 Fiche entité éditable (nom, code, pays, devise, pack pays) par l'administrateur.
- Événements : `org.unit_created`, `org.unit_archived`, `org.position_created`, `org.assignment_started`, `org.assignment_ended`.
- Paramètres : P01 `assignment.max_interim_days` (défaut 90).
- Contrôles : C01 au moins une unité, C02 au moins un poste occupé.

### Module 2 — Utilisateurs et accès
- F01 Comptes : liste, création, désactivation (révoque les jetons), réinitialisation du mot de passe.
- F02 Catalogue des permissions (lu dans `permissions:` des manifestes chargés).
- F03 Droits : matrice poste × permission, refus explicites, portée entité/unité, dates de validité ; droits individuels.
- F04 Vue « droits effectifs » d'un utilisateur dans une entité.
- Permissions : `users.manage_accounts`, `users.manage_grants`, `users.view`.
- Événements : `user.created`, `user.deactivated`, `grant.changed`.
- Paramètres : P01 `password.min_length` (défaut 10).

### Module 3 — Registre
- F01 Fiche module (dépendances, dépendants, add-ons, paramètres, contrôles, état configuré par entité).
- F02 Désactivation refusée si un module activé en dépend (message citant les dépendants).

### Module 6 — Audit et sécurité
- F01 Consultation du journal : filtres (période, acteur, action, objet, entité), export CSV, cloisonné par droits (`audit.view`).
- F02 Journal des connexions : `LoginEvent` (succès, échec, 2FA requise, 2FA échouée, IP, agent).
- F03 Journal en ajout seul : admin en lecture seule, `save()` refusé sur ligne existante, `delete()` refusé.
- F04 Purge planifiée `audit_purge` selon P01 `retention.days` (défaut 3650 ; minimum 365).

### Interface (Next.js)
Pages `/organization` (arbre unités/postes/affectations), `/users` (comptes, droits, droits effectifs), `/modules/[name]` (fiche registre), `/audit` (journal et connexions).

### Hors périmètre (à décider)
SSO (SAML/OIDC), groupes d'utilisateurs, sauvegardes et chiffrement au repos (module 6), import en masse des comptes, prix par module (géré par cloud_billing).

## 4. Tests prévus
Services de chaque F (nominal + refus), cloisonnement entre entités, journal non modifiable, purge, catalogue de permissions, désactivation registre bloquée par dépendant, endpoints API (401/403/404/422).

## 5. Règles de gestion livrées

| Module | Code | Règle |
|--------|------|-------|
| 1 | RG01 | L'unité parente appartient à la même entité et est active |
| 1 | RG02 | Pas de cycle dans l'arbre des unités |
| 1 | RG03 | Archiver une unité : aucune sous-unité active, aucun poste occupé ; ses postes sont archivés avec elle |
| 1 | RG04 | Un poste occupé ne s'archive pas |
| 1 | RG05 | Un intérim a une date de fin, au plus P01 jours après son début (90 par défaut) |
| 1 | RG06 | Pas de chevauchement d'affectations d'une même personne au même poste |
| 1 | RG07 | Nul ne s'affecte lui-même (sauf administrateur de l'installation) |
| 1 | RG08 | Poste et compte actifs |
| 2 | RG01 | Mot de passe : longueur P01 (10 par défaut) et validateurs Django |
| 2 | RG02 | Un compte se gère depuis une entité dont il est membre |
| 2 | RG03 | On ne donne (ou ne retire) que les droits que l'on détient ; une interdiction peut toujours être posée |
| 2 | RG04 | Nul ne modifie son propre compte ou ses propres droits ; seul un administrateur touche un administrateur |
| 2 | RG05 | Périmètre « unité » réservé aux droits de poste |
| 3 | RG01 | Seul l'administrateur de l'installation active ou désactive un module |
| 3 | RG02 | Un module reste actif tant qu'un module actif de l'entité en dépend (message nominatif) |
| 6 | RG01 | Journal en ajout seul ; seule la purge de conservation supprime |
| 6 | RG02 | Lecture du journal limitée aux entités où l'on détient `audit.view_log` |
| 6 | RG03 | Connexions visibles pour les membres de l'entité où l'on détient `audit.view_logins` |

Tests : `modules/organizations/tests`, `modules/users/tests`, `modules/registry/tests`, `modules/audit/tests`.

## 6. Restant à faire
- Traductions Django (`.po`) des nouveaux messages d'erreur (l'interface Next.js est traduite).
- SSO, groupes, import des comptes en masse, sauvegardes et chiffrement (hors périmètre validé).
