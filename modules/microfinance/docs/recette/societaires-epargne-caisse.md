# Cahier de recette — Sociétaires, épargne, caisse (SD02, SD03, SD04)

Données de départ : valeurs par défaut installées, barème prudentiel installé ; agence « Siège », guichets G1, G2 et un coffre. Personnes :
- Clarisse, caissière (post_savings, operate_cash, disburse_loan, repay_loan) ;
- Hervé, chef caissier (validate_cash, reverse_operation) ;
- Martin, agent de crédit ;
- Odile, cheffe d'agence (tous droits).

Contacts « Awa Ngono » (vigilance renforcée) et « Paul Ndi » (vigilance simplifiée).

| # | Scénario | Actions | Résultat attendu | OK/KO |
|---|----------|---------|------------------|-------|
| S01 | Ouverture de caisse | Clarisse ouvre G1 avec 2 000 000 | Journée « Ouverte » ; une 2e ouverture par Clarisse est refusée (RG15) | |
| S02 | Création | Martin crée Awa Ngono à l'agence Siège | `SOC-000001`, statut Candidat | |
| S03 | Admission sans part | Odile admet Awa | Refus RG19 « Souscrivez au moins 1 part » | |
| S04 | Parts | Clarisse souscrit 2 parts | 10 000 encaissés dans la journée, capital 10 000 | |
| S05 | Admission | Odile admet Awa | Statut Actif, événement member.admitted | |
| S06 | Vigilance insuffisante | Paul Ndi (simplifiée) : parts puis admission | Refus RG19 (niveau requis : standard) | |
| S07 | Liste de sanctions | Un nom proche d'une entrée de liste de sanctions | Refus RG19, renvoi à la conformité | |
| S08 | Ouverture de compte | Compte à vue pour Awa | `EP-AAAA-000001`, solde 0 | |
| S09 | Dépôt | Clarisse dépose 100 000 | Solde 100 000 ; entrées de la journée +100 000 | |
| S10 | Retrait au-delà du minimum | Retrait de 96 000 | Refus RG02 « Solde disponible : 95 000 » | |
| S11 | DAT | Compte bloqué 12 mois, dépôt 1 000, retrait 500 | Refus RG03 ; « Rompre » verse le solde, pénalité 50 % des intérêts | |
| S12 | Extourne | Clarisse dépose 20 000 par erreur ; Hervé extourne sans motif, puis avec | Refus, puis ligne miroir −20 000 ; une 2e extourne est refusée | |
| S13 | Dormance | Compte sans opération depuis 13 mois, traitement de nuit | Dormant ; retrait refusé (RG21) ; un dépôt le réactive | |
| S14 | Transfert | Clarisse envoie 1 000 000 à G2 fermé, puis G2 ouvert | Réception refusée, puis acceptée ; sortie G1, entrée G2 | |
| S15 | Arrêté avec écart | Clarisse compte 1 000 de moins sans motif, puis avec motif | Refus RG16, puis Close avec écart −1 000 | |
| S16 | Validation | Clarisse valide sa journée ; Hervé valide | Refus (quatre yeux), puis Validée | |
| S17 | Sortie | Awa sort avec un compte ouvert ; puis après clôture du compte | Refus RG20 ; puis Sorti, parts remboursées en caisse | |
| S18 | Groupe | Groupe « GIC Espoir » avec 2 membres, puis 3 | Admission refusée (RG34), puis acceptée | |
| S19 | Cloisonnement | Un utilisateur de l'entité B ouvre la fiche d'Awa | Introuvable (404) | |
