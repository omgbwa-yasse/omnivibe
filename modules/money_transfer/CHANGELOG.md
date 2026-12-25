# Changelog — 98 Transfert d'argent et change

## 0.2.0 — 2026-12-22
- 20 classes (devises, motifs, pièces, correspondants, journal des fonds, approvisionnements, arrêtés de caisse, modifications, tentatives de paiement, bénéficiaires habituels, relevés de commissions, règlements).
- Règles RG01–RG24 ; cours publiés ; blocage après codes erronés ; expiration et remboursement ; plafonds par jour et par agent ; pièce de l'expéditeur (GAFI R16).
- Paramètres P10–P14, contrôles C01–C04, rapports R01–R08, traitement de nuit `money_transfer_daily`.
- Migration 0002 : les cours existants sont publiés au nom de leur auteur (ceux sans auteur restent à publier).

## 0.1.0
- Version initiale.
