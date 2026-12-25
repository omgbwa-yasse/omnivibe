# 118 Audit interne — Configuration

## Paramètres
| Code | Clé | Libellé | Type | Défaut | Validation | Effet |
|------|-----|---------|------|--------|-----------|-------|
| P01 | `numbering.audit_pattern` | Format du numéro de mission | Gabarit | `{TYPE}-{YYYY}-{SEQ:3}` | Contient `{SEQ}` ; verrouillé après la première mission de l'année | RG01 |
| P02 | `independence.block_own_unit` | Interdire d'auditer sa propre unité | Booléen | Oui | — | RG02 |
| P03 | `report.require_responses` | Réponses obligatoires avant le rapport définitif | Booléen | Oui | — | RG07 |
| P04 | `actions.reminder_days` | Rappels avant l'échéance d'une action (jours) | Texte | `14,3` | Entiers de 0 à 90 séparés par des virgules | F12 |
| P05 | `response.days` | Délai de réponse de l'audité (jours) | Entier | 15 | 1 à 90 | RG12 |
| P06 | `followup.verification_required` | Vérification des actions par l'auditeur | Booléen | Oui | — | RG09 |
| P07 | `planning.cycle_months` | Cycle d'audit par défaut d'un domaine (mois) | Entier | 36 | 1 à 120 | R04 |

Tous les paramètres sont réglés au niveau de l'entité par `internal_audit.admin`, dans Paramètres → Audit interne.

## Listes de valeurs
| Liste | Valeurs livrées | Champs |
|-------|-----------------|--------|
| Types d'audit | Conformité (CONF), Financier (FIN), Opérationnel (OPS), Systèmes d'information (SI), Qualité ISO 9001 (QUA). Chacun a un programme type de 3 à 5 questions | code, libellés, préfixe, norme de référence, programme type (une question par ligne), actif |
| Domaines auditables | Aucun : l'univers est propre à chaque entité | code, libellés, unité, propriétaire, risque (faible, moyen, élevé, critique), cycle en mois (vide = P07), date du dernier audit, description, actif |

Les deux listes se gèrent dans **Audit interne → Référentiels** (`internal_audit.manage`). Un élément utilisé s'archive en décochant « Actif » ; il ne se supprime pas.

## Séquence
| Séquence | Gabarit | Jetons | Remise à zéro |
|----------|---------|--------|---------------|
| `audit` | P01 | `{TYPE}` (préfixe du type), `{YYYY}`, `{YY}`, `{MM}`, `{SEQ:n}`, `{ENTITY}` | Annuelle |

## Contrôles « configuré »
| Code | Contrôle | Bloquant |
|------|----------|----------|
| C01 | Au moins un type d'audit actif | Oui |
| C02 | Gabarit de numérotation valide | Oui |
| C03 | Au moins un responsable de l'audit (`internal_audit.manage`) | Non |
| C04 | Au moins un domaine auditable actif | Non |

## Postes types
| Poste | Droits |
|-------|--------|
| Auditeur | `internal_audit.audit` |
| Responsable de l'audit interne | tous les droits du module |
| Directeur, comité d'audit | `internal_audit.view`, `internal_audit.report` |
| Audité | aucun droit : il voit ses missions et ses actions parce qu'il y est désigné |

## Valeurs par défaut
`internal_audit_defaults --entity <id>` installe les 5 types d'audit et leur programme type. La commande est idempotente par code et ne remplace jamais une personnalisation.

## Ordre de configuration recommandé
1. Activer le module et installer les valeurs par défaut.
2. Donner les droits (responsable, auditeurs, comité).
3. Saisir l'univers d'audit avec le risque et le cycle de chaque domaine.
4. Créer le plan de l'année, y rattacher les missions, l'approuver.
5. Si le module Qualité est actif, donner aux auditeurs le droit `quality.declare`.
