# 49 Garage — Configuration (v0.2)

## 3.1 Paramètres

| Code | Clé | Libellé | Type | Défaut | Portée | Section |
|---|---|---|---|---|---|---|
| P01 | `numbering.order_pattern` | Format du numéro des OR | Gabarit (`{SEQ}` obligatoire, verrouillé après usage) | `OR-{YYYY}-{SEQ:5}` | Entité | Numérotation |
| P02 | `labour.hourly_rate` | Taux horaire par défaut | Décimal ≥ 0 | 10 000 | Organisation, entité | Général |
| P03 | `quote.approval_threshold` | Devis accepté obligatoire au-delà de | Décimal ≥ 0 | 50 000 | Organisation, entité | Devis |
| P04 | `warranty.days` | Garantie par défaut (jours) | Entier 0–1095 | 90 | Organisation, entité | Garantie |
| P05 | `service.interval_km` | Intervalle d'entretien sans plan (km) | Entier | 10 000 | Organisation, entité | Entretien |
| P06 | `invoice.tax_rate` | Taux de taxe des factures (%) | Décimal 0–100 | 19,25 | Organisation, entité | Général |
| P07 | `quote.validity_days` | Validité d'un devis (jours) | Entier 1–365 | 30 | Organisation, entité | Devis |
| P08 | `quote.tolerance_percent` | Dépassement toléré du devis (%) | Décimal 0–100 | 10 | Organisation, entité | Devis |
| P09 | `qc.required` | Contrôle qualité obligatoire | Booléen | Oui | Organisation, entité | Qualité |
| P10 | `qc.independent` | Contrôleur indépendant | Booléen | Oui | Organisation, entité | Qualité |
| P11 | `sublet.margin_percent` | Marge de sous-traitance (%) | Décimal 0–200 | 15 | Organisation, entité | Général |
| P12 | `reminder.lead_days` | Rappel N jours avant | Entier 0–120 | 14 | Organisation, entité | Entretien |
| P13 | `reminder.lead_km` | Rappel N km avant | Entier 0–10 000 | 500 | Organisation, entité | Entretien |
| P14 | `workshop.hours_per_day` | Heures par pont et par jour | Décimal 1–24 | 9 | Entité | Planning |
| P15 | `courtesy.free_days` | Jours de courtoisie offerts | Entier 0–60 | 3 | Organisation, entité | Courtoisie |
| P16 | `courtesy.day_price` | Prix d'un jour au-delà | Décimal | 15 000 | Organisation, entité | Courtoisie |
| P17 | `vin.check_digit` | Vérifier le chiffre de contrôle du VIN | Booléen | Non | Organisation, entité | Général |
| P18 | `order.default_days` | Délai de restitution proposé (jours) | Entier 0–60 | 2 | Organisation, entité | Planning |
| P19 | `service.interval_months` | Intervalle d'entretien sans plan (mois) | Entier 0–60 | 12 | Organisation, entité | Entretien |
| P20 | `warranty.km` | Limite km des garanties (0 = aucune) | Entier | 0 | Organisation, entité | Garantie |

Modifiables par `garage.admin` ; résolution utilisateur → unité → entité → organisation → défaut (socle).

## 3.2 Listes de valeurs livrées (`defaults.py`, idempotent)

| Liste | Valeurs | Règles |
|---|---|---|
| Métiers et taux | Mécanique 10 000, Électricité et diagnostic 12 000, Carrosserie 11 000, Peinture 11 000 (XAF, exemples) | Archivables, jamais supprimés si utilisés |
| Ponts | Pont élévateur 1 et 2, Fosse, Poste diagnostic | Idem |
| Barème | Vidange (0,8 h), filtres (0,5 h), plaquettes AV (1,2 h), distribution (4 h), diagnostic (1 h), batterie (0,3 h), climatisation (1 h), parallélisme (0,8 h), révision complète (2,5 h) avec leurs garanties | Temps à adapter |
| Plans d'entretien | Standard (10 000 km / 12 mois), Usage sévère (5 000 km / 6 mois) avec vidange, filtres, révision toutes les 2, distribution toutes les 6 | — |
| Points de contrôle | Réception : carrosserie, vitrage, pneus, intérieur, papiers ; Contrôle : essai routier, fuites, voyants, serrage, propreté | — |

Les valeurs sont installées à la création d'une entité, par la migration 0002 (taux mécanique pour les entités déjà équipées) et par la démo.

## 3.3 Séquences

| Séquence | Gabarit | Remise à zéro | Sans trou |
|---|---|---|---|
| OR | P01 | Annuelle | Oui (verrou de ligne, même transaction) |

## 3.6 Contrôles « module configuré »

| Code | Contrôle | Bloquant | Correction |
|---|---|---|---|
| C01 | Au moins un taux horaire actif non nul | Oui | `/apps/garage?r=rates` |
| C02 | Au moins un pont actif | Non | `/apps/garage?r=bays` |
| C03 | Barème renseigné | Non | `/apps/garage?r=operations` |
| C04 | Points de contrôle qualité si P09 | Non | `/apps/garage?r=inspection-points` |

## 3.8 Interfaces et add-ons

- Interface publique : `services.open_repair_order` (F15). Événement retour : `garage.order.delivered` avec `source_ref`.
- 18 Achats facultatif : sans lui, la commande de pièce est refusée avec un message et la pièce se réceptionne à la main.
- Add-ons prévus : `garage_insurance`, `garage_appointments` (hors MVP).

## 3.10 Tâche planifiée

`garage_daily` (6 h) : rappels d'entretien dus (RG17), expiration des devis (RG08).
