# 66 Microfinance — Configuration (v0.2)

## 3.1 Paramètres

Tous déclarés dans `omni_manifest.yaml`, lus par `get_setting` (cascade entité → organisation → défaut), modifiables par `microfinance.admin`, tracés.

| Code | Clé | Défaut | Portée | Effet |
|------|-----|--------|--------|-------|
| P01 | `numbering.member_pattern` | `SOC-{SEQ:6}` | Entité (verrouillé après usage) | Numéro de sociétaire |
| P02 | `numbering.account_pattern` | `EP-{YYYY}-{SEQ:6}` | Entité (verrouillé) | Numéro de compte |
| P03 | `numbering.loan_pattern` | `CR-{YYYY}-{SEQ:5}` | Entité (verrouillé) | Numéro de crédit |
| P04 | `loan.max_debt_ratio` | 33 | Org., entité | RG11 |
| P05 | `rounding.decimals` | 0 | Org. | Arrondi des montants (0 pour le FCFA) |
| P06 | `loan.max_active` | 1 | Org., entité | RG10 |
| P07 | `approval.four_eyes` | oui | Org., entité | RG12 |
| P08 | `repayment.order` | pénalités, intérêts, capital | Org., entité | RG14 |
| P09 | `repayment.allow_prepayment` | oui | Org., entité | RG14 |
| P10 | `write_off.min_days` | 360 | Org., entité | RG13 |
| P11 | `shares.min_count` | 1 | Org., entité | RG19 |
| P12 | `shares.unit_price` | 5 000 | Org. (verrouillé) | F02 |
| P13 | `savings.dormant_months` | 12 | Org., entité | RG21 |
| P14 | `analysis.capacity_ratio` | 50 % | Org., entité | RG22 |
| P15 | `exposure.max_per_member` | 0 (aucun) | Org., entité | RG25 |
| P16 | `cash.require_session` | oui | Org., entité | RG15 |
| P17 | `cash.tolerance` | 0 | Org., entité | RG16 |
| P18 | `analysis.required` | oui | Org., entité | RG22 |
| P19 | `credit.delegation_amount` | 500 000 | Org., entité | RG23 |
| P20 | `reschedule.capitalize_interest` | non | Org., entité | RG28 |
| P21 | `reschedule.max_count` | 1 | Org., entité | RG28 |
| P22 | `group.min_members` | 3 | Org., entité | RG34 |
| P23 | `kyc.min_level` | standard | Org., entité | RG19 |
| P24 | `reversal.same_day_only` | oui | Org., entité | RG29 |
| P25 | `numbering.committee_pattern` | `CC-{YYYY}-{SEQ:3}` | Entité | Séances du comité |
| P26 | `guarantee.realize_days` | 90 | Org., entité | RG26 |

Paramètres du pack `compliance_finance` utilisés : taux d'usure et blocage, seuil du PAR, barème de classement. Pack `compliance_aml` : seuils de vigilance, score de correspondance des listes.

## 3.2 Listes de valeurs (livrées par `defaults.py`)

| Liste | Valeurs par défaut | Règles |
|-------|--------------------|--------|
| Agences | Siège | Archivables ; C03 |
| Guichets | (aucun : rattachés à une agence) | C05 si P16 |
| Secteurs d'activité | Agriculture, commerce, artisanat, services, transport, habitat, consommation, éducation, santé | Archivables |
| Objets de crédit | Marchandises, équipement, campagne agricole, scolarité, habitat, santé, véhicule | Liés à un secteur |
| Types de garantie | Caution, nantissement d'épargne, dépôt, gage d'équipement (décote 50 %), biens du ménage (70 %), titre foncier (30 %) | Décote paramétrable |
| Schémas comptables | Une ligne par opération (17), comptes vides | C04 non bloquant |
| Produits d'épargne | Épargne à vue (minimum 5 000), épargne bloquée 12 mois (4,5 %, pénalité 50 %) | T1 |
| Produits de crédit | Petit commerce, solidaire (quinzaine, groupes), scolaire, campagne agricole (différé 6) | T1 |

Les valeurs sont des points de départ : chaque EMF ajuste taux et seuils à sa politique de crédit et au taux d'usure de sa zone. Attention : frais et assurance prélevés d'avance pèsent lourd sur le TEG des crédits courts (un crédit de 3 mois à 15 % avec 1,5 % de frais dépasse 24 %).

## 3.3 Séquences

Sociétaires (P01, sans remise à zéro), comptes (P02, annuelle), crédits (P03, annuelle), séances de comité (P25, annuelle). Attribution sans trou sous verrou de ligne.

## 3.6 Contrôles « module configuré »

| Code | Contrôle | Bloquant |
|------|----------|----------|
| C01 | Au moins un produit de crédit actif | Oui |
| C02 | Barème de classement du pack prudentiel installé | Oui |
| C03 | Au moins une agence active | Oui |
| C04 | Schémas comptables complets (si la comptabilité est installée) | Non |
| C05 | Au moins un guichet actif (si P16) | Oui |

## 3.7 Ordre de configuration recommandé

1. Packs : barème de classement, taux d'usure, listes de sanctions et seuils de vigilance.
2. Agences et guichets (coffre compris).
3. Paramètres : parts sociales (P11, P12), délégation (P19), capacité (P14), tolérance de caisse (P17).
4. Produits d'épargne et de crédit.
5. Types de garantie (décotes), secteurs, objets.
6. Schémas comptables (si module 25) : comptes du plan RCSFD ou PCEMF.
7. Postes et droits (matrice de 02 §7).

## 3.10 Valeurs par défaut idempotentes

`defaults.install(entity)` : `seed` par code, ne crée que ce qui manque, ne remplit que les champs vides ; testé (`assert_defaults_idempotent`).
