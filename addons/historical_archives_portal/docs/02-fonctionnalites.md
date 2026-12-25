# Portail des archives historiques — fonctionnalités et règles

## Côté public (`/portail/<entité>`)
- **Accueil** : titre, présentation et horaires (P42 à P44), actualités, documents mis en avant, liens vers les pages.
- **Recherche** : plein texte sur l'intitulé, la cote, la portée et contenu et les producteurs. Filtres : fonds, niveau, période, présence de fichiers. Résultats paginés. Chaque recherche est journalisée (SearchLog), sans aucune donnée personnelle.
- **Notice** : sections ISAD(G), fichiers consultables et sous-unités.
- **Fichiers** : la copie de consultation est servie en priorité. Le téléchargement est autorisé par défaut (P41).
- **Espace lecteur** : inscription, connexion, demandes, annulation, déconnexion.

## Règles de gestion
| Règle | Énoncé |
|---|---|
| RG40 | Une unité n'apparaît sur le portail que si elle est publiée, communicable (délai échu), et si tous ses ancêtres sont publiés. |
| RG41 | Une unité non visible renvoie 404 : on ne révèle pas son existence. |
| RG42 | Portail fermé (P40) : toute l'API publique renvoie 404. Au-delà de P45 requêtes par minute et par IP : 429. |
| RG43 | Inscription : e-mail unique par entité, mot de passe d'au moins P47 caractères, acceptation du règlement. Le mot de passe est stocké haché. |
| RG44 | Connexion : seul un compte validé ou actif se connecte. Le jeton est valable P46 jours. |
| RG45 | Activation à la première venue en salle, sur présentation d'une pièce d'identité : crée la fiche Contact et le Lecteur du module 136. |
| RG48 | Seul un compte actif peut déposer une demande. |
| RG49 | La demande porte sur une unité visible. Une dérogation peut porter sur une unité publiée mais pas encore communicable. |
| RG50 | La date de venue est future et tombe dans les P48 jours. |
| RG51 | Au plus P49 demandes ouvertes par compte. |
| RG52 | Une demande acceptée crée la demande de communication approuvée ou la commande de reproduction du module 136. |

## Paramètres (étendent le module 136)
| Code | Clé | Défaut |
|---|---|---|
| P40 | portal.enabled | false |
| P41 | portal.allow_download | true |
| P42–P44 | portal.title, portal.intro, portal.hours | — |
| P45 | portal.rate_limit | 120 / min |
| P46 | portal.token_days | 30 |
| P47 | portal.password_min | 10 |
| P48 | portal.booking_days | 60 |
| P49 | portal.max_open_requests | 10 |
