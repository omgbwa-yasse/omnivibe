# 14 Archivage — Étape 6 : diagramme de classes

Statut : validé (29/11/2026).

```mermaid
classDiagram
  class FilingNode {
    Entity entity
    string code
    string title
    int retention_years
    FinalAction final_action
    bool is_active
  }
  class Document {
    <<OmniModel>>
    string title
    date document_date
    bool confidential
    Status status
    datetime closed_at
    date disposal_due_on
    datetime disposed_at
    text disposal_reason
    string source_type
    string source_id
    string source_label
  }
  class DocumentVersion {
    int number
    file file
    string filename
    string mime_type
    int size
    string sha256
    datetime uploaded_at
    User uploaded_by
  }
  FilingNode "*" --> "0..1" FilingNode : parent
  Document "*" --> "1" FilingNode : node
  Document "1" --> "1..*" DocumentVersion : versions
```

| Classe | Champ | Type | Contraintes | Sensible | Description |
|--------|-------|------|-------------|----------|-------------|
| FilingNode | code | char(30) | unique par entité | non | Cote (ex. « 1.2 Courrier ») |
| FilingNode | title | char(200) | — | non | Intitulé de la rubrique |
| FilingNode | parent | FK FilingNode | même entité | non | Rubrique parente |
| FilingNode | retention_years | int ≥ 0 | requis pour la configuration | non | Durée de conservation après clôture |
| FilingNode | final_action | enum destroy/keep/review | requis | non | Sort final |
| FilingNode | is_active | bool | — | non | Une rubrique utilisée se désactive, ne se supprime pas |
| Document | title | char(255) | non vide | **oui si confidentiel** | Titre |
| Document | node | FK FilingNode | active, même entité ; PROTECT | non | Classement |
| Document | document_date | date | — | non | Date du document |
| Document | confidential | bool | — | non | Accès restreint |
| Document | status | enum active/closed/destroyed/kept | services seulement | non | Cycle de vie |
| Document | closed_at / disposal_due_on | datetime / date | calculés à la clôture | non | Départ et échéance de conservation |
| Document | disposed_at / disposal_reason | datetime / text | renseignés au sort final ; motif obligatoire pour détruire | non | Trace du sort final |
| Document | source_type / source_id / source_label | char | index | non | Objet d'un autre module (ex. un courrier), sans clé étrangère |
| DocumentVersion | number | int | unique par document | non | 1, 2, 3… |
| DocumentVersion | file | fichier | vidé à la destruction | **oui si confidentiel** | Contenu |
| DocumentVersion | filename, mime_type, size | — | type autorisé, ≤ 20 Mo | non | Métadonnées techniques |
| DocumentVersion | sha256 | char(64) | gardé après destruction | non | Preuve d'intégrité |
