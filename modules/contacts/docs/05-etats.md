# 9 Contacts — Étape 5 : diagramme d'états

Statut : validé (« finalise », 29/11/2026).

## Objet `Contact`

L'état est dérivé de deux champs : `archived_at` (nul = actif) et `merged_into` (non nul = absorbé).

```mermaid
stateDiagram-v2
  [*] --> active : A01 create
  active --> active : A03 update
  active --> archived : A04 archive
  archived --> active : A05 restore
  active --> merged : A06 merge (fiche absorbée)
  merged --> [*]
```

| État | Définition |
|------|------------|
| `active` | `archived_at` nul |
| `archived` | `archived_at` renseigné, `merged_into` nul |
| `merged` | `merged_into` renseigné (donc archivée) — état final |

## Tableau des transitions

| De | Vers | Déclencheur | Permission | Condition | Événement |
|----|------|-------------|------------|-----------|-----------|
| — | active | `create` (A01) | `contacts.add_contact` | Pas de doublon possible, ou doublon confirmé | `contact.created` |
| active | active | `update` (A03) | `contacts.change_contact` | Le type ne change pas | `contact.updated` |
| active | archived | `archive` (A04) | `contacts.archive_contact` | Organisation sans personne active rattachée | `contact.archived` |
| archived | active | `restore` (A05) | `contacts.archive_contact` | Non absorbée par une fusion | `contact.restored` |
| active | merged | `merge` (A06), sur la fiche absorbée | `contacts.merge_contact` | Même entité, même type, conservée active et distincte | `contact.merged` |

## Transitions interdites (testées)

| Interdit | Raison |
|----------|--------|
| `update`, `archive`, `merge` sur une fiche archivée ou absorbée | Fiche hors service |
| `restore` d'une fiche active ou absorbée | Rien à réactiver / fusion définitive |
| Fusionner une fiche avec elle-même, avec une autre entité ou un autre type | Incohérent |
| Changer le type (personne ↔ organisation) | Les modules qui étendent la fiche en dépendent |
| Supprimer une fiche par l'API | Elle peut être référencée par n'importe quel module : on archive |
