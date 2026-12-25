# 121 Moteur de documents — spécification fonctionnelle

Statut : **livré** (29/11/2026), version 0.1.0.

## Cadrage

- **Type** : module du noyau, sans dépendance ; tout module peut l'utiliser.
- **Problème** : chaque module écrivait ses PDF en dur (bordereau d'élimination), sans en-tête ni mentions de l'entité, et aucun texte n'était adaptable par le client.
- **MVP** : en-tête et mentions par entité, modèles de texte livrés par les modules et adaptables par entité, PDF A4, numérotation légale (moteur de séquences du noyau).
- **Hors MVP** (add-ons) : mise en page riche (HTML → PDF, logo, polices), signature électronique, modèles bureautiques.

## Fonctionnalités

| Code | Fonctionnalité | Activité |
|------|----------------|----------|
| F01 | Remplir un texte avec des champs `{{ … }}` | A01 |
| F02 | Produire le texte d'un modèle (courriel, notification) | A02 |
| F03 | Produire un PDF avec l'en-tête de l'entité | A03 |
| F04 | Numérotation légale sans trou | A04 |
| F05 | Saisir l'en-tête et les mentions obligatoires | A05 |
| F06 | Adapter un modèle pour l'entité | A06 |
| F07 | Revenir au texte livré | A07 |
| F08 | Lister les modèles et prévisualiser (brouillon ou version enregistrée) | A08 |

## Règles de gestion

| Code | Règle |
|------|-------|
| RG01 | Seuls les champs `{{ nom }}` / `{{ a.b }}` sont reconnus ; `{% %}` et `{# #}` sont refusés ; un champ inconnu du contexte devient vide. |
| RG02 | Un modèle adapté n'utilise que les champs déclarés par le module, plus `entity.*` et `today`. |
| RG03 | La version de l'entité, si elle existe et est active, remplace le texte livré. |
| RG04 | Un code de modèle appartient à un seul module. |
| RG05 | En-tête : 4 lignes au plus ; mentions : 3 lignes au plus (place réservée au pied de page). |
| RG06 | Les PDF sont produits par le serveur et relayés par Next.js : le jeton ne quitte jamais le serveur ; `nosniff`. |
| RG07 | Chaque modification d'en-tête ou de modèle est journalisée. |

## Classes

- `Letterhead` (une par entité) : nom imprimé, lignes d'en-tête, mentions obligatoires.
- `DocumentTemplate` : entité, code, objet, texte, actif ; unique (entité, code).
- `TemplateSpec` (en mémoire, déclaré par les modules) : code, module, nom, objet, texte, champs, exemple.

## Configuration

Pas de paramètre. C01 (non bloquant) : mentions obligatoires saisies.

## Droits

`documents.admin` : en-tête, mentions, modèles, aperçu. Lire l'en-tête et la liste des modèles : tout utilisateur de l'entité.
