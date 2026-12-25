# 99 Tontines — Référentiel métier (v0.2)

## 1. Pratiques et cadre

| Source | Ce qu'elle impose ou décrit |
|--------|-----------------------------|
| Usages des tontines d'Afrique centrale et de l'Ouest (njangi, djangui, tontine « à enchères », susu) | Mains multiples, rang fixe ou tiré au sort, enchères (le lot va au plus offrant, la décote reste dans la caisse), avaliste du bénéficiaire, caisse de solidarité (décès, maladie, naissance), prêts de la caisse, amendes, bureau élu |
| Règlement intérieur de l'association (statuts, souvent écrits) | Montant de la main, calendrier, amendes, quorum, exclusion, sort des mains en cas de départ |
| OHADA — Acte uniforme sur le droit commercial (gage, cautionnement) et droit commun des obligations | L'avaliste est une caution : il répond des cotisations restantes d'un membre servi qui fait défaut |
| CEMAC / UMOA — réglementation de la microfinance (COBAC, BCEAO) | Une tontine qui collecte l'épargne du public ou prête à des non-membres relève de la microfinance : le module se limite aux membres (prêts réservés aux membres) |

### Matrice de couverture

| Pratique | Couverture | Élément |
|----------|------------|---------|
| Mains multiples, rang, tirage, enchères | Oui | `TontineMember.hands`, `allocation`, `Bid` (RG04, RG06) |
| Avaliste | Oui | `TontineMember.guarantor` (RG07), dettes reportées sur l'avaliste (RG14, RG19) |
| Bureau élu | Oui | `Officer` (RG21) |
| Présence, quorum, procuration | Oui | `Attendance` (RG22) |
| Amendes typées | Oui | `PenaltyType`, `Penalty` (RG15) |
| Dettes de cotisation | Oui | `Debt` (RG05, RG19) |
| Versement du lot, retenues | Oui | `Payout` (RG11) |
| Cession de main, échange de rang | Oui | `HandTransfer` (RG12), `RankSwap` (RG13) |
| Exclusion, départ | Oui | cycle de `TontineMember` (RG14) |
| Caisse, prêts, aides | Oui | `FundMovement`, `Loan`, `LoanRepayment`, `AidType`, `AidRequest` (RG16–RG18) |
| Clôture du cycle, partage de la caisse, nouveau cycle | Oui | `ClosureLine`, action `renew` (RG20) |
| Paiement mobile des cotisations | Non | Saisi comme mode de paiement ; encaissement par le module 28 hors périmètre |

## 2. Logiciels de référence

| Produit | Ce qui est repris |
|---------|-------------------|
| Applications de njangi (Njangi App, Tontine.io, Mon Tontine) | Calendrier des bénéficiaires, rappels, enchères, caisse |
| Logiciels d'associations (gestion des cotisations) | Présences, amendes, procès-verbaux, bureau |
| Logiciels de microfinance (module 66) | Prêts, échéances, avaliste, retards |

## 3. Classes (19)

| Sous-domaine | Classes |
|--------------|---------|
| SD01 Paramétrage | `PenaltyType`, `AidType` |
| SD02 Constitution | `Tontine`, `TontineMember`, `Officer` |
| SD03 Séances | `Session`, `Attendance`, `Contribution`, `Penalty`, `Debt` |
| SD04 Bénéficiaire | `Bid`, `Payout`, `HandTransfer`, `RankSwap` |
| SD05 Caisse | `FundMovement`, `Loan`, `LoanRepayment`, `AidRequest` |
| SD06 Clôture | `ClosureLine` |
