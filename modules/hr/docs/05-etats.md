# 31 Dossiers RH — Diagrammes d'états

Toutes les transitions passent par `services/`. Une transition non listée lève `InvalidTransition` (HTTP 409).

## Employé

```mermaid
stateDiagram-v2
  [*] --> draft
  draft --> probation: activation contrat avec essai
  draft --> active: activation contrat sans essai
  probation --> active: confirmation (manuelle ou P06)
  probation --> left: rupture d'essai
  active --> suspended: suspension
  suspended --> active: reprise
  active --> left: sortie confirmée
  left --> probation: réembauche
  left --> active: réembauche
```

| De | Vers | Déclencheur | Permission | Condition | Auto |
|----|------|-------------|------------|-----------|------|
| draft | probation/active | `activate_contract` | hr.sign_contract | contrat signé, début ≤ jour | Oui (hr_daily) |
| probation | active | `confirm_probation` | hr.change_employee | essai en cours | Oui si P06 |
| active | suspended | `suspend` | hr.change_employee | contrat en vigueur | Non |
| active | left | `confirm_exit` | hr.approve_exit | sortie approuvée | Non |

Interdit : supprimer un employé autre que brouillon ; `left` → `suspended`.

## Contrat

```mermaid
stateDiagram-v2
  [*] --> draft
  draft --> signed: signer
  draft --> cancelled: annuler
  signed --> active: activer
  signed --> cancelled: annuler
  active --> terminated: sortie / fin
```

Champs modifiables : tous en `draft` ; aucun ensuite (changements par avenant).

## Avenant

`draft → approved → signed → applied`, `draft|approved → cancelled`. P10 = non : `draft → signed`. Avenant système (mouvement) créé directement `approved`. SoD1 : l'approbateur n'est pas l'auteur.

## Mouvement de carrière

`draft → submitted → approved → applied`, `submitted → rejected`, `draft|submitted|approved → cancelled`. Type hors P11 : `draft → applied`.

## Sortie

`draft → notified → approved → effective`, `draft|notified|approved → cancelled`. SoD2 : l'approbateur n'est pas l'auteur.

## Document

`valid → replaced` (nouveau document du même type), `valid → deleted`.

## Registre

`RegisterSnapshot` est immuable : `save` d'une ligne existante et `delete` lèvent une erreur.
