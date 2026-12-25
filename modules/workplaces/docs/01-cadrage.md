# 137 Espaces de travail — Cadrage

Statut : **validé** (23/12/2026, « oui, valide le cadrage, finalise »).

## Objet
Donner à un groupe de personnes un lieu commun : qui en fait partie et avec quels droits, les documents de
travail, les échanges et les nouvelles. Source : Shelve (`workplace_categories`, `workplace_templates`,
`workplaces`, `workplace_members`, `workplace_invitations`, `workplace_folders`, `workplace_documents`,
`workplace_bookmarks`, `workplace_activities`, `workplace_conversations`, `workplace_messages`, …).

## Acteurs
| Acteur | Rôle |
|---|---|
| Propriétaire | Crée l'espace, le confie à un autre, le ferme |
| Administrateur de l'espace | Gère membres, groupes, droits, cycle de vie |
| Éditeur / contributeur / lecteur | Travaille dans l'espace selon son rôle |
| Personne externe | Ouvre un document par un lien de partage |
| Administrateur du module | Modèles, catégories, paramètres ; voit tous les espaces (`view_all`) |

## Périmètre
Inclus : espaces, modèles, membres, groupes, invitations, demandes, dossiers, documents versionnés, verrous,
droits par nœud, partages, favoris, recherches, conversations, forum, actualités, activité.
Exclus (v0.1) : édition en ligne simultanée, visioconférence, versement vers 14 Archivage (add-on prévu
`workplaces_archives`), messagerie instantanée transverse (module 15).

## Sous-domaines
SD01 Référentiels · SD02 Espaces · SD03 Membres · SD04 Documents · SD05 Échanges · SD06 Tâche planifiée.
