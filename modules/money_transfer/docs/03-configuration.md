# 98 Transfert d'argent et change — Configuration (v0.2)

## 3.1 Paramètres

| Code | Clé | Défaut | Effet |
|------|-----|--------|-------|
| P01 | `numbering.transfer_pattern` | `{YY}{SEQ:8}` | MTCN |
| P02 | `rate.max_age_hours` | 24 | RG03 |
| P03 | `aml.hold_on_alert` | oui | F02 : alerte ⇒ attente |
| P04 | `payout.max_attempts` | 3 | RG07 |
| P05 | `cancel.refund_fee` | non | RG10, RG19 |
| P06 | `cancel.free_minutes` | 30 | RG10 |
| P07 | `fx.declaration_threshold` | 1 000 000 | RG12, R08 |
| P08 | `currency.local` | XAF | Change |
| P09 | `numbering.exchange_pattern` | `CHG-{YYYY}-{SEQ:6}` | Bordereau |
| P10 | `transfer.expiry_days` | 30 | RG19 |
| P11 | `kyc.sender_id_from` | 0 (toujours) | RG23 |
| P12 | `amend.fee` | 1 000 | RG20 |
| P13 | `till.tolerance` | 0 | RG18 |
| P14 | `agent.licence_required` | oui | RG24 |

## 3.2 Listes livrées (`defaults.py`, idempotent)

Devises (XAF, XOF, EUR, USD, GBP, CNY, NGN avec plafonds au comptoir), motifs d'envoi (commerce et « autre » exigent un justificatif), pièces d'identité (CNI, passeport, carte de séjour, carte consulaire). Le réseau, les corridors, les grilles et les cours sont propres à chaque opérateur et ne sont pas livrés.

## 3.3 Contrôles de configuration

| Code | Bloquant | Contrôle |
|------|----------|----------|
| C01 | oui | Au moins un agent actif qui peut envoyer |
| C02 | oui | Chaque corridor actif a une grille de frais |
| C03 | oui | Un cours publié pour chaque corridor à deux devises |
| C04 | non | Une liste de sanctions chargée dans le pack LBC/FT |

## 3.4 Droits

`send_transfer`, `pay_transfer`, `cancel_transfer`, `review_transfer` (conformité), `publish_rate`, `manage_network`, `manage_commissions`, `view_reports`, `admin`. Postes proposés : caissier, caissier de change, responsable conformité, responsable réseau, comptable, administrateur.
