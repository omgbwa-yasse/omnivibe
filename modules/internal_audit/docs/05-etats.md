# 118 Audit interne — États

## Mission (`Audit`)
```mermaid
stateDiagram-v2
  [*] --> planned
  planned --> fieldwork : start
  fieldwork --> reporting : draft_report
  reporting --> issued : issue_report
  issued --> closed : close
  planned --> cancelled : cancel
  fieldwork --> cancelled : cancel
```
| De | Vers | Service | Permission | Condition |
|----|------|---------|------------|-----------|
| — | planned | `create_audit` | `manage` | RG01–RG04, RG10 |
| planned | fieldwork | `start_audit` | équipe avec `audit`, ou `manage` | programme type copié |
| fieldwork | reporting | `draft_report` | responsable de mission ou `manage` | RG05, opinion renseignée ; RG12 |
| reporting | issued | `issue_report` | `manage` | RG07, RG08 |
| issued | closed | `close_audit` | `manage` | RG09 |
| planned, fieldwork | cancelled | `cancel_audit` | `manage` | motif obligatoire |

**Transitions interdites** : tout retour en arrière, l'annulation d'un rapport provisoire ou émis, et la réouverture d'une mission close.

**Champs modifiables** :
- cadrage (titre, objectifs, périmètre, critères, dates, audité) en `planned` et `fieldwork` ;
- opinion et conclusion en `fieldwork` et `reporting` ;
- équipe en `planned` et `fieldwork`.

## Point de contrôle
`pending` → `conform` / `nonconform` / `observation` / `na`. Le résultat reste modifiable tant que la mission est en `fieldwork`.

## Constat
Il n'a pas d'état propre : il suit la mission. Il est créé et modifié en `fieldwork` et `reporting`, puis figé à l'émission. La réponse de l'audité est possible en `reporting`.

## Action (`AuditAction`)
```mermaid
stateDiagram-v2
  [*] --> open
  open --> implemented : implement (porteur)
  implemented --> verified : verify (équipe)
  implemented --> open : reject (équipe, motif)
```
- Une action se crée en `reporting` ou en `issued`.
- Les rappels sont envoyés automatiquement tant que l'action est `open`.
