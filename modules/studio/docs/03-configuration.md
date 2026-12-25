# 81 Omni Studio — Étape 3 : configuration

Aucun réglage fonctionnel livré par le manifeste (`settings: []`) : Studio se configure par les **droits**, le **code des modules** et la **clé de publication** de l'installation.

## Droits

| Action | Droit | Portée |
|--------|-------|--------|
| Concevoir un module (objets, champs, règles) | `studio.design` | entité |
| Empaqueter, proposer à la publication | `studio.publish` | entité |
| Installer ou mettre à jour un paquet | `studio.install` | entité |
| Relire et publier un paquet | administrateur de l'installation (`is_superuser`) | installation |
| Consulter, saisir, modifier, supprimer un objet | `studio.<module>.<objet>.view/add/change/delete` | entité |
| Voir les données personnelles | `studio.<module>.<objet>.view_personal` | entité |

- Les droits par objet sont créés avec l'objet et **accordés aux postes qui conçoivent** (`_grant_designers`) ; les autres postes les reçoivent par le paramétrage habituel des droits.
- Séparation des devoirs : `publish` et la modération (`is_superuser`) sont distincts ; un concepteur ne publie jamais son propre paquet.

## Codes et objets

- **Code de module** : `x_…` ajouté automatiquement s'il manque ; minuscules, chiffres et `_`, 2 à 49 caractères, commençant par une lettre ; immuable (RG02).
- **Objets natifs lisibles** (jamais modifiés, RG01) : `omni_contacts.contact`, `omni_products.product`, `omni_tasks.task`, `omni_correspondence.mail`, `omni_archives.document`.
- Un objet d'extension (`extends`) exige que la fiche native appartienne à la même entité ; un champ « lien » vers un objet natif est en lecture seule.
- **Numérotation** : préfixe d'objet (10 caractères au plus) + séquence sans trou par entité.

## Paquets

| Élément | Valeur |
|---------|--------|
| Format | `omni-studio-package/1` |
| Empreinte | SHA-256 du document canonique (JSON trié, sans espaces) |
| Signature | Ed25519, clé de l'installation |
| Licences acceptées | `LGPL-3.0-or-later`, `MIT`, `Apache-2.0`, `CC-BY-4.0`, `GPL-3.0-or-later`, `LicenseRef-Proprietary` |
| Version | SemVer `MAJEUR.MINEUR.CORRECTIF` |
| Publication | paquet `LicenseRef-Proprietary` refusé pour la communauté |

- **Clé de publication** : générée à la première empaquetage (`publisher_key`), privée chiffrée au repos par le noyau (`encrypt_json`), empreinte SHA-256 publique. Une clé par installation ; la sauvegarde de la base suffit à la conserver.
- **Installation** : la signature et l'empreinte sont vérifiées avant toute écriture ; un module du même code doit venir du même éditeur et d'une version strictement supérieure.
- **Mise à jour** : champs ajoutés, modifiés ou archivés ; un changement de type incompatible est refusé dès qu'un enregistrement existe (élargissements compatibles admis).
- **Duplication** : un module installé est en lecture seule ; la duplication crée un module local éditable, sans les paquets publiés.

## Recherche et assistant IA

- Chaque objet Studio est enregistré dans la **recherche globale** (champs `searchable`, données personnelles masquées sans droit).
- Les outils de l'assistant IA (`studio_list`, `studio_get`, `studio_create`) sont déclarés par le module ; ils respectent les droits et le masquage du noyau.
- Aucune tâche planifiée propre.

## Variables du serveur

- `OMNI_PUBLIC_API_URL` : adresse publique de l'API, utilisée par l'interface pour le téléchargement des paquets (relais).
- Aucune variable propre à Studio ; l'édition (Community) est celle du noyau.

## Ordre de configuration recommandé

1. Accorder `studio.design` aux postes concepteurs ; `studio.publish` et `studio.install` aux responsables.
2. Créer le module (`x_…`), puis ses objets et champs ; vérifier les droits par objet.
3. Ajouter les règles, tester l'application générée et la recherche.
4. Empaqueter en `0.1.0`, proposer ; l'administrateur relit et publie.
5. Sur une autre entité : installer, puis dupliquer pour adapter.
