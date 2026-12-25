# Profils d'accès par application et organigrammes (module 2, F05)

## Ce que fait la fonction
- Chaque application a trois profils standard : **Administrateur** (tous les droits), **Gestionnaire** (tout sauf les droits d'administration) et **Lecteur** (consultation). L'administrateur peut aussi créer ses propres profils.
- Un profil se donne à un **poste** de l'organigramme. Sa portée couvre soit toute l'entité, soit l'unité du poste seulement. Le titulaire du poste reçoit alors les droits du profil.
- Une organisation peut contenir plusieurs entités, chacune avec son organigramme et ses applications installées. La démo en montre deux : une quincaillerie et une boutique.

## Écrans
| Écran | Rôle |
|---|---|
| `/users/profiles` | La matrice des droits : une section par application, une colonne par profil. La ligne « Toute l'application » coche ou décoche tous les droits d'un coup. |
| `/organization` | Chaque poste affiche ses profils (« Stock · Gestionnaire »). Le bouton « + Application » donne un profil, le X le retire. |
| `/users/[id]` | Les droits effectifs, avec leur origine : profil, poste ou droit individuel. |
| `/users/rights` | Les droits attribués. Ceux qui viennent d'un profil portent son nom. |

## Règles
- RG03 : on ne donne que les droits qu'on détient soi-même.
- RG04 : un poste a un seul profil par application ; en donner un autre remplace le premier.
- RG06 : les profils standard sont créés au besoin et ne sont jamais écrasés.
- RG07 : un profil ne contient que des droits de son application.
- RG08 : modifier un profil met à jour les droits de tous les postes qui l'ont. Les droits donnés à la main ne sont pas touchés.
- Un profil standard ne peut pas être supprimé, ni un profil encore attribué.

## Catalogue des droits
- Les modules de base déclarent leurs droits dans `omni_manifest.yaml`.
- Les applications sectorielles (`omni/sector.py`) en ont trois chacune : `view`, `manage` et `operate`.

## API
- `GET/POST /api/v1/access-profiles?entity=`
- `PATCH/DELETE /api/v1/access-profiles/<id>`
- `GET/POST /api/v1/profile-assignments?entity=&position=`
- `DELETE /api/v1/profile-assignments/<id>`

## Démo
`python manage.py seed_access_profiles_demo` crée le « Groupe Ets Mbarga » avec deux entités, la quincaillerie et la boutique, et donne des profils à deux postes de la mairie. Comptes : `qui.gerant`, `qui.magasin`, `qui.vente`, `bou.gerante`, `bou.caisse`, tous avec le mot de passe `omni-demo`. La commande peut être relancée sans risque.

## Migration
`omni_users.0001_initial` ajoute trois tables et ne modifie aucune donnée existante.
