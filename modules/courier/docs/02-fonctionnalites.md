# 93 Coursier — Spécification fonctionnelle (v0.2)

## 1. Arbre des fonctionnalités

| Code | Fonctionnalité | MoSCoW | Cible |
|---|---|---|---|
| F01 | Zones, tarifs de zone à zone, niveaux de service | Doit | v0.2 |
| F02 | Prix : distance, zone, niveau, poids, minimum | Doit | v0.1 / v0.2 |
| F03 | Courses avec arrêts multiples et rendez-vous | Doit | v0.2 |
| F04 | Affectation manuelle ou au plus proche (charge, espèces, courses en cours) | Doit | v0.1 / v0.2 |
| F05 | Position du livreur, suivi en direct, historique | Doit | v0.1 / v0.2 |
| F06 | Remise : code, réceptionnaire, photo ; retard mesuré | Doit | v0.1 / v0.2 |
| F07 | Contre-remboursement (module 28) et remise des espèces avec écart | Doit | v0.1 / v0.2 |
| F08 | Tournées planifiées et ordre de passage | Devrait | v0.2 |
| F09 | Incidents, échecs et retours | Doit | v0.2 |
| F10 | Livreurs : documents, prise de service | Doit | v0.2 |
| F11 | Rémunération des livreurs | Doit | v0.2 |
| F12 | Marchands et reversements | Doit | v0.2 |
| F13 | Notes des clients | Devrait | v0.2 |
| F14 | Effacement des données des destinataires, tâche quotidienne | Doit | v0.2 |

## 2. Règles de gestion

| Code | Règle | Paramètre |
|---|---|---|
| RG01 | Prix = tarif de zone à zone s'il existe, sinon prise en charge + km × prix ; × coefficient du niveau ; + kg au-delà de P11 × P12 ; au moins P09 | P02–P04, P09, P11, P12 |
| RG02 | Livreur choisi, ou le plus proche disponible dans P05 km dont le véhicule porte le poids | P05 |
| RG03 | Au plus P06 courses simultanées ; fin de service impossible avec une course en cours | P06 |
| RG04 | Code du destinataire exigé (P07) ; nom du réceptionnaire et photo enregistrés | P07 |
| RG05 | Contre-remboursement enregistré et confirmé dans le module 28 | P10 |
| RG06 | Échec facturé P08 % du prix ; incident résolu avec une description | P08 |
| RG07 | Seul le livreur envoie sa position | — |
| RG08 | Distance par les arrêts ; arrêts fixés avant l'affectation ; livraison quand tous les arrêts sont faits ; espèces des arrêts ajoutées | — |
| RG09 | Pas de course avec espèces si le livreur dépasserait son plafond (ou P13) | P13 |
| RG10 | Remise : attendu vs reçu ; au-delà de P14 la remise est contestée et validée avec un motif | P14 |
| RG11 | Rémunération = livraisons × P15 + commission % du prix, livraisons non encore payées | P15 |
| RG12 | Reversement = espèces encaissées − prix des courses (si prélevés) − frais P16 % ; refusé si des espèces ne sont pas remises | P16 |
| RG13 | Retard si livraison après le délai promis du niveau de service | — |
| RG14 | Pas de prise de service avec un document expiré ; permis exigé pour les motorisés (P19) | P19 |
| RG15 | Tournée : ordre au plus proche voisin, démarrage = affectation de toutes ses courses ; clôture quand toutes sont terminées | — |
| RG16 | Note de 1 à 5 sur une course livrée | — |
| RG17 | Historique horodaté de chaque étape | — |
| RG18 | Nom et téléphone du destinataire effacés P17 jours après une course terminée | P17 |

## 3. Notifications

| Code | Événement | Destinataires |
|---|---|---|
| N01 | courier.cash.remitted | Comptable |
| N02 | courier.cash.over_limit | Répartiteur |

## 4. Rapports

| Code | Rapport | Service |
|---|---|---|
| R01 | Espèces à remettre par livreur | `cash_to_remit` |
| R02 | Performance : réussite, ponctualité, note | `performance` |

## 5. Droits par défaut

| Action | Répartiteur | Livreur | Administrateur |
|---|---|---|---|
| Créer, affecter, tournées | ✓ | — | ✓ |
| Enlever, livrer, échouer, arrêts | ✓ | ✓ | ✓ |
| Remises, rémunérations, reversements | — | — | ✓ |
| Paramètres | — | — | ✓ |
