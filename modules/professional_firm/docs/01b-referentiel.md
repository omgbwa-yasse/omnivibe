# 68 Cabinet juridique / comptable — Référentiel métier (v0.2)

## 1. Cadre

| Texte | Ce qu'il impose |
|-------|-----------------|
| Règlements intérieurs des barreaux (Cameroun, UEMOA) | Conflits d'intérêts, convention d'honoraires, plafond de l'honoraire de résultat, fonds de tiers séparés (CARPA ou compte séquestre) |
| Ordres des experts-comptables (ONECCA, OECCA) | Lettre de mission, indépendance, délais déclaratifs |
| Règlement CEMAC LBC/FT, loi uniforme UMOA | Avocats et comptables sont des professions assujetties : identification du client et des bénéficiaires effectifs, personnes politiquement exposées, conservation |
| Actes uniformes OHADA | Juridictions (CCJA), délais de procédure |

### Matrice de couverture

| Exigence | Couverture | Élément |
|----------|------------|---------|
| Conflits d'intérêts tracés et levées motivées | Oui | `ConflictCheck`, `MatterParty` (RG01, RG14) |
| Lettre de mission signée | Oui | `EngagementLetter` (RG02, RG13) |
| Identification LBC/FT | Oui | `ClientCheck` (RG12), R07 |
| Fonds de tiers séparés par client | Oui | `TrustTransaction` (RG06, RG18), R05 |
| Honoraire de résultat plafonné | Oui | RG10 |
| Temps, débours, justificatifs | Oui | `TimeEntry`, `Disbursement` (RG04, RG05, RG21) |
| Pré-facturation et ajustements motivés | Oui | `BillLine` (RG16) |
| Délais récurrents (fiscal, social) | Oui | `Deadline.recurrence` (RG19) |
| Déclaration de soupçon | Non | Pack `compliance_aml` |

## 2. Logiciels de référence

Logiciels de gestion de cabinet (dossiers, temps, pré-factures, comptes clients séquestres, agenda des délais) : feuilles de temps par code d'activité, pré-facture revue par l'associé, taux de réalisation, balance âgée.

## 3. Classes (20)

| Sous-domaine | Classes |
|--------------|---------|
| SD01 Paramétrage | `PracticeArea`, `ActivityCode`, `ExpenseType`, `Court`, `Rate` |
| SD02 Clients et dossiers | `ClientCheck`, `Matter`, `MatterParty`, `MatterTeam`, `ConflictCheck`, `EngagementLetter`, `Phase`, `MatterDocument`, `Deadline` |
| SD03 Temps et frais | `TimeEntry`, `Disbursement` |
| SD04 Fonds et facturation | `TrustTransaction`, `Bill`, `BillLine`, `BillPayment` |
