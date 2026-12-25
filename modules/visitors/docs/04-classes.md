# 135 Accueil des visiteurs — Étape 4 : diagramme de classes et dictionnaire de données

Statut : **validé** (29/11/2026). Références : `01-cadrage.md`, `02-activites.md`, `03-etats.md`.

Objets communs réutilisés, jamais recréés : `org.Entity`, utilisateur Django (`auth.User`), `contacts.Contact` (module 9) pour le visiteur (personne) et sa société (organisation). La visite conserve un **instantané** du nom et de la société : le Contact reste la fiche maître, jamais dupliquée ni modifiée par l'anonymisation.

```mermaid
classDiagram
  class Entity
  class User
  class Contact
  class VisitorSite {
    +UUID id
    +str name
    +str address
    +bool is_active
  }
  class Visit {
    +UUID id
    +Status status
    +str purpose
    +datetime arrived_at
    +datetime departed_at
    +str badge_number
    +int companions
    +str vehicle_plate
    +str id_type
    +str id_number
    +str notes
    +str visitor_name
    +str visitor_company
    +str deny_reason
    +str cancel_reason
    +datetime anonymized_at
  }
  Entity "1" --> "*" VisitorSite
  VisitorSite "1" --> "*" Visit
  Contact "1" --> "*" Visit : visitor
  Contact "0..1" --> "*" Visit : company
  User "1" --> "*" Visit : host
  User "0..1" --> "*" Visit : recorded_by
```

## Dictionnaire de données

| Classe | Champ | Type | Obligatoire | Défaut | Contraintes | Sensible | Modifiable selon l'état | Description |
|--------|-------|------|-------------|--------|-------------|----------|-------------------------|-------------|
| VisitorSite | id | UUID | Oui | auto | PK | Non | — | `OmniModel` |
| VisitorSite | entity | FK Entity | Oui | — | cloisonnement | Non | Non | |
| VisitorSite | name | texte 120 | Oui | — | unique (entity, name) | Non | Oui | |
| VisitorSite | address | texte 300 | Non | | | Non | Oui | |
| VisitorSite | is_active | booléen | Oui | vrai | désactivation : aucune visite `on_site` | Non | Oui | |
| Visit | id | UUID | Oui | auto | PK | Non | — | |
| Visit | entity | FK Entity | Oui | — | entité du site et de l'hôte | Non | Non | |
| Visit | site | FK VisitorSite | Oui | — | site actif à l'arrivée ; même entité | Non | Non | |
| Visit | visitor | FK Contact | Oui | — | `kind = person` ; même entité ; `PROTECT` | **Oui** | Non | Fiche maître (H1) |
| Visit | visitor_name | texte 160 | Oui | nom du Contact | instantané à l'arrivée | **Oui** | Effacé à l'anonymisation | Intégrité du registre |
| Visit | company | FK Contact | Non | — | `kind = company` ; même entité | Non | Non | H1 |
| Visit | visitor_company | texte 160 | Non | société du Contact | instantané | **Oui** | Effacé à l'anonymisation | |
| Visit | host | FK User | Oui | — | compte actif de l'entité | Non | Oui avant le départ | Prévenu à l'arrivée |
| Visit | purpose | texte 200 | Oui | — | non vide | **Oui** | Oui avant le départ | Motif de visite |
| Visit | arrived_at | datetime | Oui | maintenant | | Non | Non | A07 |
| Visit | departed_at | datetime | Au départ | | `>= arrived_at` | Non | Non | A09 |
| Visit | status | `on_site` / `checked_out` / `denied` / `cancelled` | Oui | `on_site` | transitions `03-etats.md` | Non | Par les services | |
| Visit | badge_number | texte 20 | Non | | unique (site, badge) parmi les visites `on_site` | Non | Oui avant le départ | Libéré au départ |
| Visit | companions | entier | Oui | 0 | `>= 0` | Non | Oui avant le départ | Accompagnants |
| Visit | vehicle_plate | texte 20 | Non | | | **Oui** | Effacé à l'anonymisation | Facultatif |
| Visit | id_type | `national_id` / `passport` / `driver_license` / `other` | Non | | | **Oui** | Effacé à l'anonymisation | Pièce d'identité |
| Visit | id_number | texte 60 | Non | | | **Oui** | Effacé à l'anonymisation | Masqué sans droit |
| Visit | notes | texte 2 000 | Non | | | **Oui** | Effacé à l'anonymisation | Consignes d'accueil |
| Visit | deny_reason | texte 500 | Au refus | | motif obligatoire | Non | Non | A11 |
| Visit | cancel_reason | texte 500 | À l'annulation | | motif obligatoire | Non | Non | A12 |
| Visit | anonymized_at | datetime | À l'anonymisation | | | Non | Non | Efface les champs personnels |
| Visit | recorded_by | FK User | Oui | auteur | | Non | Non | Agent d'accueil |
| Visit | created_at, updated_at | datetime | Oui | auto | | Non | Non | `OmniModel` |

## Contraintes et index

- Un visiteur n'a qu'une seule visite `on_site` à la fois : index unique partiel sur `(visitor)` avec
  `status = 'on_site'` (H3).
- Un badge n'est attribué qu'à une visite `on_site` par site : index unique partiel sur `(site, badge_number)`
  avec `status = 'on_site'` et `badge_number <> ''`.
- `VisitorSite(entity, name)` unique ; `departed_at >= arrived_at` (CheckConstraint).
- Index : `Visit(entity, status)`, `Visit(site, status)`, `Visit(host, status)`, `Visit(arrived_at)`,
  `Visit(visitor, arrived_at)`.
- Aucune suppression : une visite est clôturée, refusée, annulée ou anonymisée ; un site est désactivé.

## Configuration

- Paramètre `visitors.retention_months` (entier, 12 ; 0 = conservation illimitée) : au-delà, la commande
  `visitors_anonymise` efface les champs personnels et pose `anonymized_at` sans changer le statut.
- Aucune liste de valeurs propre au module : les types de pièce sont une liste fermée du code.
- Pas de séquence : une visite n'a pas de numéro métier, seulement son UUID ; le badge est un numéro libre.
