# 117 Affaires juridiques — Configuration

## Paramètres
| Code | Clé | Type | Défaut | Validation | Effet |
|------|-----|------|--------|------------|-------|
| P01 | `numbering.matter_pattern` | Gabarit | `{TYPE}-{YYYY}-{SEQ:4}` | contient {SEQ} ; verrouillé après usage | RG01 |
| P02 | `advice.type_code` | Texte | `advice` | code d'un type actif | Type utilisé pour les demandes de conseil |
| P03 | `deadlines.reminder_days` | Texte | `15,7,1` | entiers 0–90 séparés par des virgules | Rappels N05 |
| P04 | `closing.drop_open_deadlines` | Booléen | Non | — | À la clôture, abandonne les délais ouverts au lieu de refuser |
| P05 | `hearings.reminder_days` | Entier | 1 | 0–30 | Rappel N04 avant l'audience |
| P06 | `risk.provision_required` | Booléen | Oui | — | RG04 |
| P07 | `review.default_days` | Entier | 90 | 0–730 ; 0 = pas de revue | Revue périodique si le type n'a pas de périodicité |

## Listes de valeurs
| Liste | Défauts | Champs |
|-------|---------|--------|
| Types de dossier | Contentieux (LIT), Précontentieux (PRE), Prud'hommes / social (SOC), Recouvrement (REC), Conseil (CON), Réglementaire (REG) | code, libellés, préfixe, nature, périodicité de revue (jours), actif |
| Juridictions | Tribunal de première instance, Tribunal de commerce, Tribunal du travail, Cour d'appel, Cour suprême / CCJA, Arbitrage, Médiation | code, libellés, actif |
| Délais de procédure (F06) | Appel 1 mois, opposition 15 jours, pourvoi 2 mois, conclusions 15 jours, paiement 8 jours ouvrés. **Ce sont des modèles** : vérifiez-les contre le droit applicable (un pack pays les remplace) | code, libellés, durée, unité (jours, jours ouvrés, mois), nature du délai, fait déclencheur, base légale, report au jour ouvré suivant, actif |

Les trois listes se gèrent dans **Juridique → Référentiels** (`legal.manage`). Un élément utilisé ne se supprime pas : on l'archive en décochant « Actif ». La nature d'un type déjà utilisé ne change plus ; son préfixe peut changer et s'applique aux numéros suivants.

### Calcul des échéances (RG F06)
- **Jours** : point de départ + durée ; le jour du point de départ ne compte pas.
- **Mois** : même quantième, ramené au dernier jour du mois s'il n'existe pas (31 janvier + 1 mois = 28 ou 29 février).
- **Jours ouvrés** : on ne compte ni samedi, ni dimanche, ni les jours fériés de l'entité.
- Si l'échéance tombe un week-end ou un jour férié et que la règle le prévoit, elle passe au jour ouvré suivant.
- Les jours fériés viennent du module Présences (33) s'il est installé ; sinon seuls les week-ends sont exclus.
- Une date d'échéance saisie à la main l'emporte toujours sur le calcul.

## Contrôles « configuré »
| Code | Contrôle | Bloquant |
|------|----------|----------|
| C01 | Un type de dossier actif | Oui |
| C02 | Gabarit valide | Oui |
| C03 | Le type des demandes de conseil (P02) existe et est de nature *conseil* | Non |
| C04 | Au moins un responsable juridique (`legal.manage`) | Non |

## Valeurs par défaut
`legal_defaults --entity` : 6 types, 7 juridictions et 5 délais modèles. Idempotent par code, ne remplace aucune personnalisation.
