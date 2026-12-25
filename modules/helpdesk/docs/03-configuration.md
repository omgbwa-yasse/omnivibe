# 134 Helpdesk — Étape 3 : configuration

| Code | Clé | Défaut | Portée | Effet |
|------|-----|--------|--------|-------|
| P01 | `numbering.ticket_pattern` | `HD-{YYYY}-{SEQ:5}` | Entité, verrouillé après usage | RG01 |
| P02 | `numbering.asset_pattern` | `{TYPE}-{SEQ:5}` | Entité, verrouillé après usage | RG02 |
| P03 | `ticket.auto_close_days` | 7 (0 = jamais) | Entité | RG09 |
| P04 | `ticket.reopen_days` | 14 | Entité | RG09 |
| P05 | `sla.default_resolution_hours` | 72 | Entité | RG04 si aucune règle |
| P06 | `license.expiry_alert_days` | 30 | Entité | N05 |
| P07 | `ticket.create_task` | Non | Entité | Tâche (12) à l'affectation |
| P08 | `ticket.satisfaction` | Oui | Entité | Note à la clôture |

**Listes livrées (defaults.py, idempotent)** : catégories Matériel, Logiciel, Réseau et Internet, Comptes et accès, Messagerie, Impression, Téléphonie, Autre ; règles SLA générales par priorité (critique 1 h / 4 h, haute 4 h / 8 h, moyenne 8 h / 24 h, basse 24 h / 72 h) ; types d'équipement Ordinateur portable (PC, poste de travail), Ordinateur fixe (UC, poste), Écran (ECR), Imprimante (IMP), Téléphone (TEL), Équipement réseau (NET), Serveur (SRV), Autre (DIV).

**Séquences** : `helpdesk.ticket` (annuelle, sans trou), `helpdesk.asset` (jamais remise à zéro).

**Contrôles** : C01 au moins une catégorie active (bloquant) ; C02 au moins une règle SLA (bloquant) ; C03 gabarits valides (bloquant) ; C04 chaque catégorie a une équipe par défaut (non bloquant).

**Tâches planifiées** : `helpdesk_daily` à 2 h : clôture automatique (RG09), alertes de licences (N05).
