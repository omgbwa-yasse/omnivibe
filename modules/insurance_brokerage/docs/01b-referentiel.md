# 67 Courtage en assurance — Référentiel métier (v0.2)

## 1. Cadre réglementaire

| Texte | Ce qu'il impose |
|-------|-----------------|
| Code CIMA, art. 12 | Déclaration du sinistre dans les 5 jours ouvrés (2 jours pour le vol) |
| Code CIMA, art. 13 | La garantie ne prend effet qu'après paiement de la prime (sauf crédit accordé par l'assureur) |
| Code CIMA, livre V (intermédiaires) | Agrément du courtier, mandat du client, tenue des fonds reçus pour le compte des assureurs et des assurés, reversement des primes et des indemnités, registre des opérations |
| Règlement CIMA relatif à la LBC/FT dans le secteur des assurances | Identification du client, vigilance (pack `compliance_aml` si activé) |
| Conventions de courtage avec chaque compagnie | Taux de commission par branche, délais de reversement |

### Matrice de couverture

| Exigence | Couverture | Élément |
|----------|------------|---------|
| Mandat du client | Oui | `Mandate` (RG12) |
| Garanties, plafonds, franchises | Oui | `CoverageType`, `PolicyCover` (RG13) |
| Pas de garantie avant paiement | Oui | RG04, échéancier `PremiumInstallment` (RG14) |
| Encaissements tracés | Oui | `PremiumPayment` + facture du module 17 (RG15) |
| Attestations | Oui | `Certificate` (RG16) |
| Ristourne à la résiliation | Oui | RG17 |
| Reversement des primes aux compagnies | Oui | `Remittance` (RG07, RG08) |
| Reversement des indemnités aux assurés | Oui | `ClaimPayment` (RG20), R06 |
| Pièces du dossier sinistre | Oui | `ClaimDocumentType`, `ClaimDocument` (RG19) |
| Délai de déclaration | Oui | RG10 |
| Réclamations | Oui | `Complaint` (RG21) |
| Apporteurs d'affaires | Oui | `Introducer`, `IntroducerCommission` (RG18) |
| États CIMA (états statistiques annuels) | Non | Propres aux compagnies ; R08 donne la production du courtier |

## 2. Logiciels de référence

Logiciels de courtage (gestion de portefeuille, cotations multi-compagnies, bordereaux, sinistres) : comparatif d'offres, échéancier, attestations, relances, bordereaux de reversement, suivi des sinistres jusqu'au paiement de l'assuré.

## 3. Classes (22)

| Sous-domaine | Classes |
|--------------|---------|
| SD01 Paramétrage | `Branch`, `CoverageType`, `ClaimDocumentType`, `Insurer`, `CommissionRate`, `Introducer` |
| SD02 Clients et cotations | `Mandate`, `Quote`, `Offer`, `Complaint` |
| SD03 Polices | `Policy`, `PolicyCover`, `InsuredItem`, `Endorsement`, `Certificate` |
| SD04 Primes | `PremiumInstallment`, `PremiumPayment`, `Remittance`, `IntroducerCommission` |
| SD05 Sinistres | `Claim`, `ClaimDocument`, `ClaimPayment` |
