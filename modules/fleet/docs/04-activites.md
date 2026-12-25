# 04 — Activités

## Livraison et tournée
```mermaid
flowchart TD
  subgraph Répartiteur
    A01[Créer la livraison ⚡ fleet.delivery_created] --> A02[Créer la tournée : date, véhicule, chauffeur]
    A02 --> D1{RG03 documents ⚙ P08 · RG04 permis · RG05 unicité}
    D1 -- non --> X1[Refus motivé]
    D1 -- oui --> A03[Ajouter les livraisons]
    A03 --> D2{RG06 capacité}
    D2 -- non --> X2[Refus]
    D2 -- oui --> E1((⚡ fleet.round_planned → chauffeur))
  end
  subgraph Chauffeur
    E1 --> A04[Démarrer : km de départ, RG09]
    A04 --> A05{Pour chaque livraison}
    A05 -- remise --> A06[Nom + signature ⚙ P10 ⚡ fleet.delivery_delivered]
    A05 -- impossible --> A07[Motif ⚡ fleet.delivery_failed]
    A06 --> A08[Retour : km d'arrivée ⚡ fleet.round_completed]
    A07 --> A08
  end
  A07 --> D3{Tentatives < ⚙ P05 ?}
  D3 -- oui --> A09[Répartiteur : reprogrammer]
  D3 -- non --> X3[Échec définitif]
```

## Flotte
```mermaid
flowchart TD
  B01[Enregistrer document] --> T1[fleet_daily : échéance ⚙ P03] --> E2((⚡ document_expiring / expired))
  B02[Plein complet] --> C1{RG10 conso > réf + ⚙ P04 % ?} -- oui --> E3((⚡ fuel_anomaly))
  B03[Relevé km] --> C2{RG11 entretien proche ⚙ P06 P07} -- oui --> E4((⚡ service_due))
  B04[Sinistre déclaré] --> E5((⚡ incident_reported)) --> B05[Gestionnaire : clore]
```

| Code | Activité | Acteur | F | Service |
|------|----------|--------|---|---------|
| A01 | Créer une livraison | Répartiteur | F09 | `deliveries.create_delivery` |
| A02 | Créer une tournée | Répartiteur | F10 | `rounds.create_round` |
| A03 | Ajouter / retirer / ordonner | Répartiteur | F10 | `rounds.add_deliveries`, `remove_delivery`, `reorder` |
| A04 | Démarrer | Chauffeur | F10 | `rounds.start_round` |
| A06 | Livrer | Chauffeur | F11 | `deliveries.deliver` |
| A07 | Échec | Chauffeur | F11 | `deliveries.fail` |
| A08 | Retour | Chauffeur | F10 | `rounds.complete_round` |
| A09 | Reprogrammer | Répartiteur | F09 | `deliveries.reschedule` |
| B01 | Document | Gestionnaire | F04 | `fleet.add_document` |
| B02 | Plein | Gestionnaire, chauffeur | F06 | `usage.add_fuel` |
| B03 | Relevé | Gestionnaire, chauffeur | F05 | `usage.add_reading` |
| B04 | Sinistre | Gestionnaire, chauffeur | F07 | `usage.report_incident` |
