# 81 Omni Studio — Étape 1 : cadrage

Statut : **à valider** (29/11/2026).

## Récapitulatif

| # | Information | Décision |
|---|-------------|----------|
| 1 | Module | 81 Omni Studio (`studio`) |
| 2 | Type | Module du noyau (constructeur sans code) |
| 3 | Problème et objectifs | Couvrir les métiers absents du catalogue sans développement : un administrateur crée ses **propres modules** (objets, champs, écrans, règles, rapports, modèles) et peut les **publier pour la communauté**. Objectifs : un module simple créé en moins d'une heure ; 0 modification des modules natifs ; un module Studio s'installe ailleurs sans perte |
| 4 | Utilisateurs | Concepteur Studio (crée et modifie ses modules) ; administrateur (publie, installe, droits) ; utilisateurs finaux (utilisent les modules créés) ; communauté (télécharge, note, signale) |
| 5 | Modules requis | 3 Registre, 7 API (catalogue). Facultatifs à l'exécution : 5 Notifications, 121 Documents, 122 Recherche, 123 Import (utilisés s'ils sont installés) |
| 6 | Add-ons | Facultatifs : `studio_portal` (exposer des objets à des externes), `studio_maps` (vue carte). Les outils MCP des objets Studio sont générés (catalogue § 11) |
| 7 | Contraintes | Aucun code exécutable dans un module Studio (formules dans un langage borné, sans accès au système) ; licence choisie à la publication ; données personnelles déclarées par champ |
| 8 | MVP | Modules, objets, champs typés, relations (vers objets Studio **et lecture** d'objets natifs), listes de valeurs, écrans liste / fiche / formulaire / Kanban, règles « quand… alors… », rapports simples, versions et publication, import d'un paquet. **Hors MVP** : place de marché payante (partage des revenus), cartes, portail |
| 9 | Volumes | 1 à 50 modules Studio par organisation ; jusqu'à 100 000 enregistrements par objet |

## Décision structurante (utilisateur, 29/11/2026)

**Studio ne modifie que les modules qu'il a créés.** Conséquences :

| Le catalogue prévoyait | Décision retenue |
|------------------------|------------------|
| « Ajouter des champs à n'importe quel module existant » | **Écart assumé** : aucun champ ajouté aux tables natives. À la place, un **objet d'extension** Studio peut référencer un objet natif (ex. « Fiche complémentaire » liée à un contact) : il est affiché comme un onglet sur la fiche native par un point d'extension en lecture, sans changer le module natif |
| Règles sur les modules natifs | Une règle Studio peut **réagir** aux événements publics d'un module natif (bus) et agir sur des objets **Studio** uniquement ; agir sur un objet natif passe par les services publics de ce module avec les droits de l'utilisateur (outils MCP), jamais par écriture directe |

**Publication communautaire** : un module Studio s'exporte en paquet signé (manifeste Omni + définitions), versionné SemVer, avec licence, et s'installe chez d'autres clients ou sur la place de marché.

## Hypothèses

- H1. Les objets Studio sont stockés dans des **tables génériques** (enregistrements JSON validés par la définition) au MVP, avec index sur les champs déclarés recherchables ; une génération de tables physiques pourra suivre si les volumes l'exigent.
- H2. Les objets Studio passent par le même moteur de droits, d'audit, d'API, de recherche et d'import que les natifs (règle technique du catalogue).
- H3. Les formules utilisent un langage d'expressions borné (opérateurs, fonctions déclarées), évalué sans `eval`.

## Points ouverts

1. Faut-il une revue humaine avant publication publique (recommandé : oui, file de modération) ?
2. Licences proposées à la publication : LGPL-3.0, MIT, CC-BY-4.0, propriétaire (non publiable publiquement).