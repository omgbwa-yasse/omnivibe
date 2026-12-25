# 135 Accueil des visiteurs — Étape 3 : diagrammes d'états

Statut : **validé** (29/11/2026). Référence : `docs/02-activites.md`.

Les états sont des énumérations fermées (`TextChoices`). L'anonymisation n'est **pas** un état : c'est un horodatage (`anonymized_at`) qui efface les champs personnels sans changer le statut de la visite.

## 1. Visite (`Visit`)

```mermaid
stateDiagram-v2
  [*] --> on_site: enregistrer l'arrivée
  on_site --> checked_out: enregistrer le départ
  on_site --> denied: refuser l'accès
  on_site --> cancelled: annuler la saisie
  checked_out --> [*]
  denied --> [*]
  cancelled --> [*]
  note right of checked_out
    Aucune réouverture : une nouvelle visite est nécessaire.
  end note
```

### Transitions

| De | Vers | Déclencheur (action) | Permission | Condition | Événement |
|----|------|----------------------|------------|-----------|-----------|
| — (création) | `on_site` | A07 enregistrer l'arrivée | `visitors.add_visit` | Contact, site et hôte actifs ; aucune visite `on_site` pour ce visiteur | `visitor.arrived` |
| `on_site` | `checked_out` | A09 enregistrer le départ | `visitors.checkout_visit` | Heure de départ ≥ heure d'arrivée | `visitor.checked_out` |
| `on_site` | `denied` | A11 refuser l'accès | `visitors.deny_visit` | Motif obligatoire | `visitor.denied` |
| `on_site` | `cancelled` | A12 annuler la saisie | `visitors.change_visit` | Motif obligatoire ; avant le départ | `visitor.visit_cancelled` |

### Transitions interdites

- `checked_out`, `denied` ou `cancelled` → `on_site` : une visite close ne se rouvre pas ; il faut créer une nouvelle visite.
- `checked_out` → `denied` ou `cancelled` : une visite déjà terminée ne change plus de statut.
- `denied` → `checked_out` : un refus n'est pas un départ.
- Toute transition sur une visite anonymisée qui réintroduirait des données personnelles.
- Deux visites `on_site` simultanées pour le même visiteur.

## 2. Site d'accueil (`VisitorSite`)

```mermaid
stateDiagram-v2
  [*] --> active: créer
  active --> inactive: désactiver
  inactive --> active: réactiver
```

### Transitions

| De | Vers | Déclencheur (action) | Permission | Condition | Événement |
|----|------|----------------------|------------|-----------|-----------|
| — (création) | `active` | Créer | `visitors.manage_site` | Nom et adresse renseignés | — |
| `active` | `inactive` | Désactiver | `visitors.manage_site` | Aucune visite `on_site` sur ce site | — |
| `inactive` | `active` | Réactiver | `visitors.manage_site` | — | — |

### Transitions interdites

- Suppression d'un site : il est désactivé, jamais effacé (les visites passées y font référence).
- Désactivation d'un site avec des visiteurs encore sur place.
- Création d'une visite sur un site `inactive`.

## 3. Règles transverses

- **Anonymisation** : efface le nom instantané, la société instantanée, la pièce d'identité, la plaque et les notes ; conserve les dates, le site, l'hôte et les statistiques. Le Contact n'est jamais modifié.
- **Badge** : libéré au départ ou à l'annulation ; un badge `denied` n'est jamais attribué.
- **Notification** : `visitor.arrived` est émis une seule fois, après le commit de l'arrivée.
- **Liste d'évacuation** : seules les visites `on_site` y figurent ; une visite `checked_out` disparaît immédiatement.
- **Export** : un CSV ne contient jamais les champs anonymisés et exige `visitors.export_visit`.
