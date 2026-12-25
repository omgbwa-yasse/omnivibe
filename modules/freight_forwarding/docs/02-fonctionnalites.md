# 65 Transit / logistique — Spécification fonctionnelle (v0.2)

## 1. Arbre des fonctionnalités

| Code | Fonctionnalité | MoSCoW | Cible |
|---|---|---|---|
| F01 | Référentiels : Incoterms, régimes et documents, lieux, compagnies, franchises, terminaux, tarif SH | Doit | v0.2 |
| F02 | Cotation et acceptation (ouvre le dossier) | Doit | v0.2 |
| F03 | Dossier import / export / transit par mode | Doit | v0.1 |
| F04 | Documents attendus selon le régime | Doit | v0.2 |
| F05 | Colisage et poids taxable | Doit | v0.2 |
| F06 | Suivi visible du client | Doit | v0.1 |
| F07 | Conteneurs ISO 6346 et franchises (surestaries, détention, magasinage) | Doit | v0.1 / v0.2 |
| F08 | Déclaration, liquidation et paiement des droits | Doit | v0.1 |
| F09 | Provisions du client | Doit | v0.2 |
| F10 | Débours avec pièces et prestations | Doit | v0.1 / v0.2 |
| F11 | Sous-traitance | Devrait | v0.2 |
| F12 | Transport de livraison et preuve de livraison | Doit | v0.2 |
| F13 | Clôture et facture, marge | Doit | v0.1 / v0.2 |
| F14 | Litiges marchandises | Devrait | v0.2 |
| F15 | Alertes de fin de franchise, tâche quotidienne | Doit | v0.2 |
| F16 | EDI douane | Pourrait | Add-on |

## 2. Règles de gestion

| Code | Règle | Paramètre |
|---|---|---|
| RG01 | Numéro de conteneur ISO 6346 valide ; conteneur seulement en maritime ou ferroviaire ; dates dans l'ordre ; franchise reprise du tarif de la compagnie | — |
| RG02 | Code SH de 6 à 10 chiffres ; taux repris de la ligne tarifaire ; droits = valeur × taux ; TVA sur (valeur + droits + autres taxes) | — |
| RG03 | Bon à enlever seulement si toutes les déclarations sont payées ; droits payés → débours | — |
| RG04 | Surestaries = (sortie du terminal ou restitution ou aujourd'hui − déchargement) − franchise, tarif de la compagnie par paliers, sinon P02 / P03 | P02, P03 |
| RG05 | Clôture : débours sans taxe, prestations taxées, estimations exclues, provisions déduites ; débours avec pièce | P04 |
| RG06 | Chaque étape ajoute un événement de suivi | — |
| RG07 | Documents exigés par le régime reçus avant la déclaration ; régime cohérent avec le sens | — |
| RG08 | Poids taxable = max(poids brut, volume × facteur) : aérien P10, routier P11, maritime 1 000 | P10, P11 |
| RG09 | Incoterm maritime refusé hors maritime ; une cotation ne facture pas le fret ou l'assurance payés par l'autre partie | — |
| RG10 | Cotation envoyée avec date de validité ; acceptée avant échéance, elle ouvre le dossier avec ses lignes en estimations | P05, P06 |
| RG11 | Magasinage = (sortie − déchargement) − franchise du terminal × tarif par taille | — |
| RG12 | Détention = (restitution − sortie) − franchise de détention de la compagnie | — |
| RG13 | Avec P07, les droits ne sont payés que si la provision disponible les couvre ; solde = provisions − débours | P07 |
| RG14 | Sous-traitance terminée avec la facture fournisseur → débours au coût ou prestation au prix de revente ; pas de clôture avec une sous-traitance ouverte | — |
| RG15 | Livraison après le bon à enlever (sauf export) ; départ = sortie du conteneur ; livraison avec le nom du réceptionnaire, coût facturé | — |
| RG16 | Litige après livraison ; réserve tardive signalée (P09) ; montant réglé ≤ montant réclamé | P09 |
| RG17 | Alerte quand la franchise finit dans P08 jours, conteneur encore au terminal | P08 |
| RG18 | Marge = prestations − leur coût ; comparaison avec la cotation | — |

## 3. Notifications

| Code | Événement | Destinataires | Canal |
|---|---|---|---|
| N01 | freight_forwarding.container.free_time_ending | Agent d'opérations | In-app, email |

## 4. Rapports

| Code | Rapport | Service |
|---|---|---|
| R01 | Suivi client du dossier | `tracking` |
| R02 | Débours, prestations, marge | `margin` |
| R03 | Dossiers par statut et mode | `files_by_status` |
| R04 | Exposition aux franchises (surestaries, détention, magasinage) | `free_time_exposure` |

## 5. Droits par défaut

| Action | Déclarant | Agent d'opérations | Administrateur |
|---|---|---|---|
| Dossiers, documents, conteneurs, livraisons | ✓ | ✓ | ✓ |
| Déclarations, paiement des droits | ✓ | — | ✓ |
| Bon à enlever, facturation | — | ✓ | ✓ |
| Cotations, sous-traitance, litiges | — | ✓ | ✓ |
| Référentiels et paramètres | — | — | ✓ |
