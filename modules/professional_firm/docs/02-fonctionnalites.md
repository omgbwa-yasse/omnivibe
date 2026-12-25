# 68 — Fonctionnalités (v0.2)

| Code | Fonctionnalité | Règles |
|------|----------------|--------|
| F01 | Identifier le client, contrôler les conflits, signer la lettre de mission, ouvrir le dossier | RG01, RG02, RG12, RG13, RG14 |
| F02 | Saisir et valider le temps | RG04, RG05, RG11, RG15, RG20 |
| F03 | Débours | RG21 |
| F04 | Fonds clients : dépôt, imputation, paiement, remboursement, transfert | RG06, RG18 |
| F05 | Délais et audiences, récurrences | RG19 |
| F06 | Pré-facture, ajustements, note d'honoraires (module 17) | RG07–RG10, RG16 |
| F07 | Encaissements | RG17 |
| F08 | Clôture et archivage | RG03 |
| F09 | Rapports R01–R07, rappels quotidiens | — |

| Code | Règle |
|------|-------|
| RG01 | Ouverture après contrôle des conflits ; conflit levé seulement par un associé (droit `waive_conflict`) avec motif, tracé |
| RG02 | Lettre de mission signée exigée (P03) |
| RG03 | Clôture sans travail non facturé, sans fonds clients, sans délai ouvert |
| RG04 | Taux : personne × domaine, sinon personne, sinon P05 |
| RG05 | Temps sur dossier ouvert, pas dans le futur ni avant P06 jours ; arrondi P04 |
| RG06 | Solde de fonds clients jamais négatif ; retraits sur droit `trust_withdraw` |
| RG07–RG10 | Facture sur dossier ouvert ; forfait facturé une fois ; montant non nul ; honoraire de résultat convenu et plafonné (P07) |
| RG11 | Avec P11, seule l'équipe du dossier saisit du temps ; l'associé responsable rejoint l'équipe à l'ouverture |
| RG12 | Client identifié et approuvé (validité P15 mois, moitié pour un risque élevé ou une PPE) avant ouverture (P12) ; PPE et risque élevé : origine des fonds et droit `approve_kyc` ; approbateur ≠ auteur |
| RG13 | La lettre signée reprend le mode d'honoraires du dossier, référence du document exigée ; elle remplace la précédente |
| RG14 | Parties adverses et conseils adverses entrent dans la recherche de conflits ; chaque contrôle est enregistré |
| RG15 | Avec P13, le temps est validé par une autre personne |
| RG16 | Pré-facture : lignes de temps, forfait, débours ; tout ajustement est motivé ; débours au coût au plus |
| RG17 | Encaissement dans la limite du solde de la note |
| RG18 | Transfert de fonds uniquement entre dossiers du même client |
| RG19 | Délai réalisé une seule fois, avec son résultat ; un délai récurrent crée le suivant |
| RG20 | Temps rattaché à une phase ouverte du dossier ; avec P14, pas au-delà du budget de la phase |
| RG21 | Débours : TVA selon le type, justificatif à partir de P16, dossier ouvert |
