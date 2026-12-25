# 124 Facturation Omni Cloud — Étape 1b : référentiel, normes et sous-domaines

Statut : **à valider**.

## 1b.1 Normes et référentiels

| Norme / référentiel | Élément | Couverture | Champ, fonction ou exclusion |
|---------------------|---------|------------|------------------------------|
| PCI DSS v4.0 | Aucune donnée de carte stockée ou transmise par Omni | Oui | Pages ou champs hébergés du prestataire ; Omni ne garde qu'un jeton et les 4 derniers chiffres |
| Authentification forte (3-D Secure / DSP2 en Europe) | Paiement par carte authentifié | Oui | Délégué au prestataire (Stripe, Flutterwave, PayPal) |
| ISO 4217 | Devises | Oui | `currency` sur prix, factures, paiements |
| ISO 3166 | Pays du client (prix, taxes) | Oui | `BillingAccount.country` |
| OHADA (Acte uniforme, comptabilité) et lois fiscales nationales | Numérotation sans trou, mentions obligatoires, avoir plutôt que suppression | Oui | Séquence via `legal_number` (121), avoirs, factures non modifiables une fois émises |
| Webhooks signés (HMAC du prestataire) | Authenticité des notifications de paiement | Oui | Vérification par passerelle, idempotence par identifiant d'événement |
| ISO 20022 / prélèvements (SEPA, PAD Canada) | Prélèvements récurrents | Partiel | Via Stripe ; pas de fichier bancaire direct au MVP |
| Facture électronique (Peppol, formats nationaux) | Format structuré | Exclu MVP | Add-on `billing_einvoicing` |
| Lois sur les données personnelles | Données de facturation | Oui | Champs personnels déclarés, conservation légale (10 ans OHADA) |

## 1b.2 Logiciels de référence

| Fonction | Stripe Billing | Chargebee |   Abonnements | Décision Omni |
|----------|----------------|-----------|------------------|---------------|
| Plusieurs prestataires | Non (Stripe seul) | Oui | Oui | **Retenue** (passerelles) |
| Mobile money | Non | Non | Selon prestataire | **Retenue** (Flutterwave, CinetPay) |
| Prix par pays | Oui | Oui | Listes de prix | **Retenue** |
| Usage mesuré | Oui | Oui | Partiel | **Retenue** (IA, MCP, stockage, SMS) |
| Proratisation | Oui | Oui | Oui | **Retenue** (changement d'offre en cours de période) |
| Relances (dunning) | Oui | Oui | Partiel | **Retenue** |
| Suspension automatique | — | Oui | Non | **Retenue** (lecture seule, réversible) |

## 1b.3 Glossaire

| Terme | Définition | Nom technique |
|-------|------------|---------------|
| Compte de facturation | Organisation cliente vue par la facturation (pays, devise, adresse, taxe) | `BillingAccount` |
| Offre | Forfait (Essentiel, Métier, Institution) | `Plan` |
| Prix | Montant d'une offre, d'un module ou d'un usage, par pays, devise et période | `Price` |
| Article facturable | Module, add-on, compteur d'usage | `BillableItem` |
| Abonnement | Offre souscrite par un compte, avec ses lignes | `Subscription`, `SubscriptionItem` |
| Essai | Période gratuite avant le premier paiement | `Subscription.trial_ends_at` |
| Quota | Limite incluse (utilisateurs, stockage, jetons IA, appels MCP) | `Quota` |
| Relevé d'usage | Consommation mesurée sur une période | `UsageRecord` |
| Facture / avoir | Pièce émise, numérotée sans trou | `Invoice`, `InvoiceLine`, `CreditNote` |
| Passerelle | Pilote d'un prestataire de paiement | `PaymentGateway` (add-on) |
| Configuration de passerelle | Identifiants chiffrés, mode test / production, pays et devises | `GatewayAccount` |
| Moyen de paiement | Jeton du prestataire (carte, mandat, compte mobile money) | `PaymentMethod` |
| Paiement | Tentative et résultat d'un encaissement | `Payment`, `PaymentEvent` |
| Remboursement | Restitution totale ou partielle | `Refund` |
| Relance | Étape du cycle d'impayé | `DunningStep`, `DunningRun` |
| Remise / coupon | Réduction en pourcentage ou montant, durée | `Coupon`, `Discount` |
| Taxe | Taux par pays et type de client | `TaxRate` |

## 1b.4 Liste de profondeur

| # | Dimension | Couverture |
|---|-----------|------------|
| D01 | Référentiels | Offres, prix par pays, articles facturables, taxes, étapes de relance, passerelles |
| D02 | Types configurables | Articles facturables typés (forfait, module, add-on, usage) ; passerelles typées |
| D03 | Métadonnées | Exclue (champs fixes, normalisés) |
| D04 | Entrée | Inscription et essai, souscription, ajout de module depuis le registre, import des clients existants |
| D05 | Vie | Changement d'offre (proratisation), ajout / retrait de modules, utilisateurs supplémentaires, renouvellement |
| D06 | Physique | Exclue |
| D07 | Numérique | Factures PDF (121), reçus |
| D08 | Mouvements | Paiements, remboursements, avoirs, transferts entre passerelles |
| D09 | Opérations de masse | Facturation de fin de période par lot (Celery), relances par lot, export comptable |
| D10 | Sortie | Résiliation, export des données du client, fin d'accès, conservation légale des factures |
| D11 | Conformité | PCI DSS, mentions et numérotation légales, taxes, conservation 10 ans |
| D12 | Organisation | Un compte de facturation par organisation ; l'opérateur voit tous les comptes, le client le sien |
| D13 | Collaboration | Notes internes de l'opérateur sur un compte |
| D14 | Interopérabilité | API des prestataires, webhooks signés, export comptable (CSV, écritures SYSCOHADA vers le module 25) |
| D15 | Publication | Page de tarifs publique, portail de facturation du client |
| D16 | Recherche et IA | Recherche des comptes et factures ; détection d'anomalies d'usage : version suivante |
| D17 | Pilotage | Revenu récurrent mensuel (MRR), attrition, impayés, encaissements par passerelle, conversion des essais |
| D18 | Exploitation | Mode test des passerelles, rejeu des webhooks, idempotence, valeurs par défaut (offres et prix de la grille) |

## 1b.5 Carte des sous-domaines

| SD | Sous-domaine | Objets | Fonctions et règles clés |
|----|--------------|--------|--------------------------|
| SD01 | Catalogue commercial | `Plan`, `BillableItem`, `Price` (pays, devise, période, palier), `Quota` | Grille livrée (Essentiel, Métier, Institution) ; prix par pays ; modules obligatoires par la loi toujours gratuits |
| SD02 | Comptes clients | `BillingAccount` (organisation, pays, devise, adresse, numéro fiscal, contact facturation) | Un compte par organisation ; devise figée après la première facture |
| SD03 | Abonnements | `Subscription` (essai, actif, impayé, suspendu, résilié), `SubscriptionItem` | Essai → actif ; proratisation ; synchronisation avec l'activation des modules (3) |
| SD04 | Usage et quotas | `UsageRecord`, compteurs reçus par événements (IA, MCP, stockage, SMS) | Usage au-delà du quota facturé ou bloqué selon l'offre ; alerte à 80 % |
| SD05 | Facturation | `Invoice`, `InvoiceLine`, `CreditNote`, `TaxRate` | Numérotation sans trou (121), PDF, facture non modifiable après émission, avoir pour corriger |
| SD06 | Passerelles de paiement | `GatewayAccount` + add-ons Stripe, Flutterwave, CinetPay, PayPal, virement | Interface commune ; mode test ; choix proposé au client selon son pays et sa devise |
| SD07 | Paiements | `PaymentMethod`, `Payment`, `PaymentEvent`, `Refund` | Webhook signé et idempotent ; jamais de paiement validé sur le seul retour du navigateur ; rapprochement facture ↔ paiement |
| SD08 | Relances et suspension | `DunningStep`, `DunningRun` | Relances paramétrables ; suspension en lecture seule ; réactivation immédiate au paiement |
| SD09 | Remises | `Coupon`, `Discount` | Pourcentage ou montant, durée, plafond d'utilisations, partenaires |
| SD10 | Portail et pilotage | Portail du client (factures, moyens de paiement, offre), tableaux de bord de l'opérateur (MRR, attrition, impayés) | Exports comptables ; journal de chaque opération |

## 1b.6 Test de profondeur

- [x] D01–D18 couvertes ou exclues avec raison (D03, D06 exclues).
- [x] Chaque sous-domaine a un référentiel ou paramètre, un cycle de vie, un rapport ou export.
- [x] Matrice de conformité sans élément sans décision (facture électronique en add-on).
- [x] Comparaison : aucun manque non justifié.
- [x] Ordre de grandeur : **22 classes** (+ un pilote par passerelle).