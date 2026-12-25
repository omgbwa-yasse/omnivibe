# Contacts — guide d'administration

Destinataire : l'administrateur de l'installation.

## Configuration

Le module n'a **aucun paramètre ni prérequis** : il est utilisable dès son activation (Configuration → Contacts affiche « Aucun prérequis »).

## Droits à attribuer

| Droit | Pour qui |
|-------|----------|
| `contacts.view_contact` | Toute personne qui doit choisir un expéditeur ou un destinataire |
| `contacts.add_contact`, `change_contact` | Secrétariat, agents du courrier |
| `contacts.archive_contact`, `merge_contact` | Une ou deux personnes chargées de la qualité du fichier |
| `contacts.view_personal_data` | Seulement les postes qui ont besoin des coordonnées des personnes physiques |

Sans `view_personal_data`, le courriel, le téléphone, l'adresse et les notes des personnes physiques sont masqués, y compris dans l'API.

## Bonnes pratiques

- **Doublons** : fusionner plutôt qu'archiver ; la fusion déplace les courriers vers la fiche conservée.
- **Étiquettes** : convenir d'une liste courte par entité (ex. « Administration », « Fournisseur », « Usager »).
- **Suppression** : impossible par conception ; archiver une fiche obsolète.

## Données de démonstration

`python manage.py seed_correspondence_demo` crée la mairie, ses postes et des contacts (dont un doublon à fusionner).
