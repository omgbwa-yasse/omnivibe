# 16 Workflows — Étape 1 : cadrage

Statut : **validé** (29/11/2026). Le module existe à l'état de squelette (`models.py` vide, manifeste minimal).

## 1. Récapitulatif

| # | Information | Valeur retenue |
|---|-------------|----------------|
| 1 | Module | 16 Workflows, identifiant `workflows` |
| 2 | Type | Module transversal (Collaboration). Fournit le moteur de circuits d'approbation utilisé par les autres modules et add-ons (ex. `correspondence_routing` de 116) |
| 3 | Problème résolu | Les approbations se font par email ou papier : aucune trace fiable, circuits différents selon les personnes, délais invisibles, pas de formulaire commun |
| 3 | Utilisateurs | Demandeur (tout agent), approbateurs (responsables, direction, secrétaire général), administrateur des circuits, auditeur |
| 4 | Modules requis | 12 Tâches (profondeur 1) : chaque étape active crée une tâche pour l'approbateur |
| 5 | Add-ons | Moteur de circuits **intégré** au module (obligatoire). Facultatifs (catalogue § 15) : éditeur visuel, signature dans le circuit. L'add-on `correspondence_routing` (116) devient installable quand Workflows est configuré |
| 6 | Contraintes | Séparation des tâches (le demandeur ne peut jamais approuver sa propre demande) ; journal immuable ; données de formulaire sensibles ; aucune exécution de code dans les formulaires |
| 7 | Périmètre MVP | Voir § 2 |

## 2. Périmètre MVP

**Inclus** :

- **définitions de circuit** : nom, code, description, version, actif ; formulaire dynamique composé de champs typés (texte, texte long, nombre, date, booléen, liste) avec obligatoire et options ; étapes ordonnées avec un approbateur (personne ou unité) ;
- **soumission d'une demande** : référence `WF-2026-00001`, sujet, valeurs du formulaire validées côté serveur ;
- **étapes séquentielles** : activation de l'étape courante, création d'une tâche pour l'approbateur (module 12), approbation ou rejet avec commentaire ; le rejet termine la demande ; l'approbation de la dernière étape approuve la demande ;
- **annulation** par le demandeur tant que la demande est en cours ;
- **tableaux de bord** : « À approuver », « Mes demandes », « Toutes les demandes » selon les droits ;
- **historique complet** : qui a soumis, qui a décidé, quand, avec quel commentaire ;
- **liste de contrôle** : au moins un circuit actif (`circuits_defined`).

**Add-on livré avec** : aucun. L'add-on existant `correspondence_routing` sera adapté après le module (point ouvert).

**Exclus** : éditeur visuel, signature électronique, délégation d'approbation, demande de modification (renvoi au demandeur), approbations parallèles ou à plusieurs approbateurs, conditions dynamiques, SLA et escalade, pièces jointes (module 14).

## 3. Décisions prises par défaut (à corriger si besoin)

1. **Droits** : `workflows.view_instance` (ses demandes et celles où il est ou a été approbateur), `workflows.submit`, `workflows.approve` (étape courante), `workflows.cancel` (demandeur), `workflows.manage_definition` (créer, publier, désactiver), `workflows.view_all` (audit, direction), `workflows.view_sensitive_instance` (champs marqués sensibles dans le formulaire).
2. **Séparation des tâches** : le demandeur ne peut jamais être approbateur d'une étape de sa propre demande ; un approbateur ne peut pas décider deux fois la même étape ; le rejet est définitif (le demandeur soumet une nouvelle demande).
3. **Formulaire** : schéma JSON validé à la publication ; types fermés ; validation serveur à la soumission ; aucune formule, aucun script, aucun champ calculé.
4. **Approbateur** : une personne (compte) ou une unité. Si c'est une unité, tout membre portant `workflows.approve` dans cette unité peut décider, mais la décision est nominative. La tâche est affectée à l'unité.
5. **Tâches** : créées à l'activation de l'étape (`source_type = workflows.step`), terminées à la décision. La tâche est un rappel : l'annuler ne décide pas l'étape, qui reste en attente dans Workflows.
6. **Versionnement** : une définition publiée est immuable. La modifier crée une nouvelle version ; les nouvelles demandes utilisent la version active, les demandes en cours gardent celle avec laquelle elles ont été soumises.
7. **Référence** : séquence par entité et par année, verrouillée en transaction (`WF-2026-00001`).
8. **Pas de suppression** : une définition est désactivée, jamais effacée ; une demande est annulée ou rejetée, jamais effacée.
9. **Clé UUID** (`OmniModel`).

## 4. Hypothèses

- H1. Un circuit a au moins une étape ; chaque étape a exactement un approbateur (personne ou unité).
- H2. Les étapes sont séquentielles, jamais parallèles.
- H3. Une demande appartient à l'entité du demandeur ; les approbateurs doivent avoir un poste actif dans cette entité.
- H4. Les valeurs du formulaire sont figées après la soumission ; aucune modification en cours de circuit.
- H5. Le circuit ne peut pas approuver une demande sans passer par l'étape courante, même si l'approbateur est aussi le demandeur (interdit par la séparation des tâches).

## 5. Points ouverts

1. **Renvoi pour modification** : utile en pratique, mais hors MVP ; faut-il l'ajouter dès la première version ?
2. **Délégation** : un approbateur absent doit-il pouvoir déléguer temporairement son étape ? (hors MVP).
3. **Approbations parallèles ou quorum** : hors MVP ; à prévoir si un circuit doit être approuvé par plusieurs personnes simultanément.
4. **`correspondence_routing`** : l'add-on existant (imputation d'un courrier via un circuit) est un squelette ; faut-il l'implémenter dans ce lot pour valider l'intégration 16 ↔ 116 ?
5. **Signature dans le circuit** : add-on facultatif ; dépend d'une signature électronique (non disponible aujourd'hui).
