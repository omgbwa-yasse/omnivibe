# 9 Contacts — Étape 6 : diagramme de classes

Statut : validé (« finalise », 29/11/2026).

`Contact` est l'objet commun « tiers » (spec § 16). Les autres modules le **référencent** (`Mail.correspondent`) ou l'**étendent** (OneToOne : patient, élève, membre…) ; ils ne le recopient jamais.

```mermaid
classDiagram
  class OmniModel { <<abstract, noyau>> UUID id; Entity entity; created_at/by; updated_at/by }
  class Contact {
    Kind kind
    string name
    string normalized_name
    string job_title
    string email
    string phone
    string phone_digits
    string address
    string city
    string country
    list tags
    text notes
    datetime archived_at
    +state() active|archived|merged
  }
  OmniModel <|-- Contact
  Contact "*" --> "0..1" Contact : company (personne → organisation)
  Contact "*" --> "0..1" Contact : merged_into
  Mail "*" --> "1" Contact : correspondent (module 116)
```

## Dictionnaire de données

| Classe | Champ | Type | Obligatoire | Contraintes | Sensible | Description |
|--------|-------|------|-------------|-------------|----------|-------------|
| Contact | id | UUID | oui | clé primaire | non | Identifiant |
| Contact | entity | FK Entity | oui | cloisonnement | non | Entité propriétaire |
| Contact | kind | enum person/company | oui | non modifiable après création | non | Type |
| Contact | name | char(200) | oui | non vide | non | Nom complet ou raison sociale |
| Contact | normalized_name | char(200) | oui | calculé (minuscules, sans accents ni ponctuation) ; index (entity, normalized_name) | non | Dédoublonnage |
| Contact | company | FK Contact | non | organisation active de la même entité ; seulement pour une personne | non | Organisation de rattachement |
| Contact | job_title | char(120) | non | — | non | Fonction |
| Contact | email | email | non | — | **oui (personne)** | Courriel |
| Contact | phone | char(40) | non | — | **oui (personne)** | Téléphone |
| Contact | phone_digits | char(40) | non | calculé (chiffres seuls) ; index | non (jamais exposé) | Dédoublonnage |
| Contact | address | char(255) | non | — | **oui (personne)** | Adresse |
| Contact | city | char(120) | non | — | non | Ville |
| Contact | country | char(2) | non | ISO 3166-1 alpha-2 | non | Pays |
| Contact | tags | JSON (liste de textes) | non | — | non | Étiquettes |
| Contact | notes | text | non | — | **oui (personne)** | Notes |
| Contact | archived_at | datetime | non | nul = actif | non | Archivage |
| Contact | merged_into | FK Contact | non | si renseigné : `archived_at` renseigné (CheckConstraint) | non | Fiche qui l'a absorbée |
| Contact | created_by / updated_by | FK User | — | — | non | Auteurs |

Contraintes en base : `CheckConstraint(merged_into IS NULL OR archived_at IS NOT NULL)`, `CheckConstraint(kind = person OR company IS NULL)`. Index : `(entity, normalized_name)`, `(entity, phone_digits)`, `(entity, email)`, `(entity, archived_at)`.
