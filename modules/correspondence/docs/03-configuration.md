# 116 Correspondances — Spécification de la configuration (reprise)

Statut : **implémenté** (29/11/2026), reprise selon la version du skill à 11 étapes. Moteur commun du noyau : `omni.core.settings`, `omni.core.sequences`, `omni.core.configuration`.

## Paramètres

| Code | Clé | Libellé | Type | Défaut | Portée | Modifiable par | Validation | Effet | Verrouillé après usage |
|------|-----|---------|------|--------|--------|----------------|------------|-------|------------------------|
| P01 | `numbering.incoming_pattern` | Format du numéro des courriers entrants | Gabarit | `IN-{YYYY}-{SEQ:5}` | Entité | `correspondence.admin` | Contient `{SEQ}` une fois ; jetons connus ; 40 caractères au plus | Numérotation A01 | Oui, dès le premier courrier entrant de l'année |
| P02 | `numbering.outgoing_pattern` | Format du numéro des courriers sortants | Gabarit | `OUT-{YYYY}-{SEQ:5}` | Entité | `correspondence.admin` | Idem | Numérotation A02 | Oui, dès le premier courrier sortant de l'année |
| P03 | `deadline.default_days` | Délai de traitement par défaut (jours) | Entier | 15 | Organisation, entité | `correspondence.admin` | 0 à 365 ; 0 = aucune échéance automatique | Échéance d'un courrier entrant enregistré sans échéance | Non |

Les valeurs par défaut de P01 et P02 reproduisent la numérotation d'avant la reprise : aucun numéro existant ne change.

## Séquences

| Séquence | Gabarit | Jetons | Remise à zéro | Portée | Sans trou |
|----------|---------|--------|---------------|--------|-----------|
| `correspondence.incoming` | P01 | `{ENTITY}`, `{YYYY}`, `{YY}`, `{MM}`, `{SEQ:n}` | Annuelle | Entité | Oui (verrou de ligne dans la transaction d'enregistrement) |
| `correspondence.outgoing` | P02 | Idem | Annuelle | Entité | Oui |

La migration `0002_core_sequences` a repris les compteurs de l'ancien modèle `MailCounter` (retour arrière possible).

## Contrôles « module configuré »

| # | Contrôle | Bloquant | Message |
|---|----------|----------|---------|
| C01 | Au moins une unité peut recevoir du courrier | Oui | « Créez au moins une unité destinataire du courrier. » |
| C02 | Formats de numérotation valides | Oui | « Les formats de numérotation doivent contenir {SEQ}. » |

## Droits

Nouveau droit `correspondence.admin` (paramètres et numérotation), donné au Secrétaire général dans les données de démonstration.

## Points ouverts (à traiter avec la spécification fonctionnelle détaillée)

- Listes de valeurs : canaux de réception et priorités sont aujourd'hui des énumérations fermées ; les transformer en listes de valeurs par entité (types de courrier avec délai propre, qui surchargerait P03).
- Jours ouvrés : P03 compte des jours calendaires ; le calcul en jours ouvrés attend le calendrier de l'entité (modules 4 et 10).
- Modèles : accusé de réception (add-on `correspondence_receipt`) et notifications attendent les modules 121 et 5.
