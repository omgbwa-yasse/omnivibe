# 49 Garage — Spécification fonctionnelle (v0.2)

Codes stables : F (fonctionnalité), RG (règle), P (paramètre, voir 03), N (notification), R (rapport).
RG01–RG07 viennent de la v0.1 ; RG08–RG20 sont nouvelles.

## 1. Arbre des fonctionnalités

| Code | Fonctionnalité | SD | Priorité | Cible |
|---|---|---|---|---|
| F01 | Véhicules clients : fiche, VIN contrôlé, plan d'entretien, historique | SD02 | Doit | MVP |
| F02 | Rendez-vous atelier par pont, sans chevauchement | SD03 | Doit | MVP |
| F03 | Arrivée d'un rendez-vous : ouverture de l'OR | SD03 | Doit | MVP |
| F04 | Réception : état des lieux signé, rappels constructeur affichés | SD03 | Doit | MVP |
| F05 | Ordre de réparation : cycle reçu → devis → accord → atelier → terminé → livré | SD04 | Doit | MVP |
| F06 | Devis versionné, accepté ou refusé, expiré la nuit | SD04 | Doit | MVP |
| F07 | Opérations au barème (métier, temps, garantie, pièces habituelles) | SD05 | Doit | MVP |
| F08 | Pointage des mécaniciens, temps passé | SD05 | Doit | MVP |
| F09 | Pièces : sortie de stock, demande, commande fournisseur, réception | SD05 | Doit | MVP |
| F10 | Sous-traitance envoyée, revenue, refacturée | SD05 | Doit | MVP |
| F11 | Contrôle qualité avant livraison | SD05 | Doit | MVP |
| F12 | Livraison : facture (17), garanties | SD04, SD06 | Doit | MVP |
| F13 | Retour sous garantie : décision, OR gratuit | SD06 | Doit | MVP |
| F14 | Rappels d'entretien (nuit) et envoi | SD06 | Doit | MVP |
| F15 | Interface : véhicule d'un autre module mis à l'atelier | SD04 | Doit | MVP |
| F16 | Véhicules de courtoisie : prêt, retour, jours facturés | SD07 | Devrait | MVP |
| F17 | Campagnes de rappel constructeur | SD06 | Devrait | MVP |
| F18 | Rapports R01–R04 et tableau de bord | — | Doit | MVP |
| F19 | Expertise et facture assureur | — | Pourrait | Add-on `garage_insurance` |
| F20 | Rendez-vous en ligne | — | Pourrait | Add-on `garage_appointments` |

## 2. Grille des fonctionnalités standard

| # | Ordre de réparation | Opération | Devis | Véhicule client | Prêt de courtoisie |
|---|---|---|---|---|---|
| S01 Création | Véhicule, kilométrage, plainte ; numéro P01 ; promesse P18 | OR ouvert ; depuis le barème | Transition « quote » ou action « requote » | Propriétaire, immatriculation, marque | OR ouvert, véhicule libre, permis |
| S02 Modification | Jusqu'à « terminé » (RG02) | Tant que l'OR est ouvert | Jamais (version figée) | Libre sauf kilométrage (calculé) | Retour par action |
| S03 Duplication | Non | Non | Nouvelle version | Non | Non |
| S04 Archivage | États finaux | Avec l'OR | Avec l'OR | Socle | Après retour |
| S05 Suppression | Interdite (T6) | Annulation (« à faire » seulement) | Interdite | Interdite | Interdite |
| S06 Numérotation | P01 sans trou | — | Version 1, 2… par OR | — | — |
| S07 Vues | Par état, pont, réceptionnaire, origine | Par OR, mécanicien, état | Par OR, état | Par immatriculation, propriétaire | Par véhicule, état |
| S09 Recherche | Numéro | Description | — | Immatriculation, VIN | — |
| S10 Actions groupées | — | — | Expiration de nuit | Scan d'une campagne | — |
| S11 Import | Module 34 | — | — | Module 34 | — |
| S12 Export | CSV du socle | Idem | Idem | Idem ; R01 | Idem |
| S13 Pièces jointes | Documents (14), hors MVP | — | — | — | — |
| S15 Historique | Journal d'audit à chaque transition | Pointages | Versions | R01 | — |
| S17 Notifications | N01–N03 | — | N02 | N05 | — |
| S18 Impression | Facture (17) | — | Devis (lignes figées) | — | — |
| S21 Validation | Accord du client (P03) ; contrôle quatre yeux (P10) | — | Accepté par | — | — |
| S22 Multi-entité | Cloisonné (T10) | Idem | Idem | Idem | Idem |
| S24 Portail | Add-on | — | Add-on | — | — |
| S26 Tâches planifiées | — | — | Expiration (nuit) | Rappels (nuit) | — |
| S27 API | REST + actions | Idem | Idem | Idem | Idem |
| S29 Données personnelles | — | — | Nom du signataire | Propriétaire | Permis |
| S32 Type configurable | Origine | Barème, métier | — | Plan d'entretien | — |
| S34 Emplacement | Pont | Pont | — | — | — |
| S35 Mouvements tracés | Sorties de stock | Pointages | — | — | Sortie / retour |
| S37 Garde-fou | Archivage | Annulation contrôlée | Version figée | Archivage | — |

Lignes S08, S14, S16, S19, S20, S23, S25, S28, S30, S31, S33, S36, S38–S42 : fournies par le socle Omni (vues enregistrées, discussion, tâches, Studio, devise de l'entité, accessibilité) ou sans objet (pas de hors-ligne, de signature électronique qualifiée, de panier, de versions de fichiers, de quotas propres).

## 3. Fiches détaillées

### F04 — Réceptionner un véhicule
**Acteurs** : réceptionnaire (exécute), client (signe).
**Déclencheur** : OR à l'état « Reçu » ou « Devis envoyé ».
**Déroulement** : action « Réception » de l'OR : carburant en huitièmes, dommages constatés, objets laissés, points de contrôle, nom du signataire. Le signataire date la réception. La réponse liste les campagnes de rappel ouvertes du véhicule (RG18).
**Règles** : RG02, RG18. **Droits** : `garage.change_repairorder`.
**Acceptation** : étant donné un Corolla 2018 concerné par la campagne « Airbag passager », quand le réceptionnaire fait la réception, alors la campagne est signalée.

### F06 — Devis versionné
**Déroulement** : transition « quote » (première version) ou action « requote » (nouvelle version pendant les travaux). Chaque version fige les lignes et leur total ; la version ouverte précédente passe à « Remplacé ». L'accord se fait par la transition « approve » ou l'action « accept » sur la version, avec le nom de la personne qui accepte.
**Règles** : RG03, RG08, RG09. **Paramètres** : P03, P07, P08. **Événements** : `garage.order.quoted`, `garage.order.approved`, `garage.quote.revised`.
**Acceptation** : un devis expiré ne peut pas être accepté ; un dépassement de plus de P08 % du devis accepté bloque la fin des travaux jusqu'à l'accord d'une nouvelle version.

### F07 — Opération au barème
**Déroulement** : ajout d'une opération du barème : description, métier et temps barème repris ; une ligne de main-d'œuvre facturée est créée et suit l'opération ; « Pièces habituelles » ajoute les pièces prévues et crée une demande de pièce pour chaque pièce manquante.
**Règles** : RG02, RG12. **Acceptation** : une vidange au barème (0,8 h, mécanique à 10 000) crée une ligne de 8 000.

### F08 — Pointer
**Déroulement** : « Pointer » démarre le chronomètre du mécanicien sur l'opération ; « Dépointer » l'arrête et cumule le temps ; « Terminer » clôt l'opération.
**Règles** : RG10. **Acceptation** : un mécanicien déjà pointé ne peut pas pointer ailleurs.

### F09 — Pièces manquantes
**Déroulement** : demande de pièce (fournisseur, date attendue) ; « Commander » crée un bon de commande (18) ; l'OR passe « En attente de pièces » ; « Réceptionner » entre la pièce en stock et remet l'OR à l'atelier s'il n'attend plus rien.
**Règles** : RG12. **Acceptation** : l'OR ne peut reprendre tant qu'une pièce est attendue.

### F11 — Contrôle qualité
**Déroulement** : action « Contrôle qualité » sur un OR terminé : essai routier (km), points, résultat, remarques. Un échec renvoie l'OR à l'atelier avec la remarque comme motif.
**Règles** : RG14. **Paramètres** : P09, P10.

### F12 — Livrer
**Déroulement** : transition « deliver » : contrôle qualité réussi (P09), véhicule de courtoisie rendu (RG15) ; facture des lignes hors garantie (17) ; une garantie par ligne ayant une durée.
**Règles** : RG06, RG07, RG14, RG15. **Événement** : `garage.order.delivered` (consommé par 63 et 64 pour leurs véhicules).

### F13 — Retour sous garantie
**Déroulement** : déclaration (date, kilométrage, panne) ; acceptée, elle ouvre un OR d'origine « Retour sous garantie » dont toutes les lignes sont à zéro.
**Règles** : RG16.

### F14 — Rappels d'entretien
**Déroulement** : chaque nuit, un rappel par véhicule dont l'échéance (date ou km) arrive dans P12 jours ou P13 km, jamais deux fois pour la même échéance ; « Envoyer » émet `garage.service.due` (N05).
**Règles** : RG05, RG17.

### F15 — Interface pour les autres modules
`open_repair_order(entity_id, plate, complaint, mileage, owner, make, source, source_ref, actor)` : retrouve le véhicule par immatriculation (le crée avec le propriétaire fourni), ouvre un OR d'origine « Flotte interne » avec la référence de l'appelant.

### F16 — Véhicule de courtoisie
**Déroulement** : prêt (permis, kilométrage et carburant au départ) ; retour (kilométrage, carburant, dommages) ; les jours au-delà de P15 sont facturés au prix P16 sur l'OR.
**Règles** : RG15.

## 4. Règles de gestion

| Code | Règle | Paramètre | F |
|---|---|---|---|
| RG01 | Le kilométrage d'arrivée n'est jamais inférieur au dernier connu ; promesse de restitution = arrivée + P18 jours | P18 | F05 |
| RG02 | Lignes, opérations et réception modifiables seulement tant que l'OR n'est pas terminé | — | F04, F07 |
| RG03 | Au-delà de P03, un devis accepté est obligatoire avant de démarrer | P03 | F05, F06 |
| RG04 | Les pièces sortent du stock (19) à la fin des travaux | — | F09 |
| RG05 | Fin des travaux : kilométrage et date de relevé mis à jour ; prochaine échéance par le plan du véhicule, sinon P05 / P19 | P05, P19 | F01, F14 |
| RG06 | La livraison facture les lignes hors garantie (17) au taux P06 | P06 | F12 |
| RG07 | Une garantie par ligne livrée ayant une durée ; limite kilométrique P20 | P04, P20 | F12 |
| RG08 | Devis : version figée ; la nouvelle remplace l'ouverte ; seule la dernière version non expirée (P07) s'accepte | P07 | F06 |
| RG09 | Le total des travaux ne dépasse pas le devis accepté de plus de P08 % | P08 | F06 |
| RG10 | Un seul pointage en cours par mécanicien ; une opération pointée se dépointe avant d'être terminée ; l'OR ne se termine pas avec des opérations ouvertes | — | F08 |
| RG11 | Un pont ne porte qu'un OR à l'atelier à la fois | — | F05 |
| RG12 | « En attente de pièces » seulement avec une demande ouverte ; reprise quand rien n'est plus attendu ; commande au fournisseur via 18 s'il est installé | — | F09 |
| RG13 | La sous-traitance revient avant la fin des travaux ; sans prix saisi, coût + P11 % | P11 | F10 |
| RG14 | Livraison seulement après un contrôle qualité réussi (P09) fait par une personne qui n'a pas travaillé sur l'OR (P10) ; un échec renvoie l'OR à l'atelier | P09, P10 | F11 |
| RG15 | Un prêt à la fois par véhicule de courtoisie ; retour avant livraison ; jours au-delà de P15 facturés P16 | P15, P16 | F16 |
| RG16 | Retour sous garantie possible seulement dans la période et la limite km ; OR gratuit | — | F13 |
| RG17 | Un rappel par échéance, créé P12 jours ou P13 km avant | P12, P13 | F14 |
| RG18 | Campagne applicable si marque, modèle, années et début du VIN correspondent et qu'elle n'est pas close | — | F04, F17 |
| RG19 | Rendez-vous : pas dans le passé, pas de chevauchement sur un pont | — | F02 |
| RG20 | VIN de 17 caractères sans I, O, Q ; chiffre de contrôle si P17 ; année plausible ; immatriculation normalisée | P17 | F01 |

## 5. Notifications

| Code | Événement | Destinataires | Canaux | Désactivable |
|---|---|---|---|---|
| N01 | `garage.order.quoted` | Client (devis), réceptionnaire | In-app, email (module 5) | Administrateur |
| N02 | `garage.quote.revised` | Client, réceptionnaire | Idem | Administrateur |
| N03 | `garage.order.done` | Réceptionnaire (prévenir le client) | In-app | Administrateur |
| N04 | `garage.order.delivered` | Module appelant (63, 64) | Événement | Non |
| N05 | `garage.service.due` | Propriétaire du véhicule | Email (module 5) | Administrateur |

## 6. Rapports et indicateurs

| Code | Rapport | Mesure | Droits |
|---|---|---|---|
| R01 | Historique d'un véhicule (action « history ») | OR, garanties en cours, rappels ouverts | `garage.view_vehicle` |
| R02 | Entretiens dus (`service_due`) | Véhicules à échéance km ou date | `garage.view_vehicle` |
| R03 | Charge du jour (`workshop_load`) | Heures réservées par pont / P14 | `garage.view_booking` |
| R04 | Productivité (`productivity`) | Temps facturé / temps pointé par mécanicien | `garage.view_job` |

Tableau de bord (`dashboard.py`, temps réel) : véhicules à l'atelier, promesses dépassées, devis en attente, en attente de pièces, prêts à livrer, mécaniciens pointés, rendez-vous du jour, pièces commandées, courtoisie sortie, chiffre du mois, rappels à envoyer, entretiens échus.

## 7. Droits par défaut

| Action | Réceptionnaire | Mécanicien | Chef d'atelier | Magasinier | Administrateur |
|---|---|---|---|---|---|
| Créer et modifier un OR, devis, réception | ✓ | — | ✓ | — | ✓ |
| Démarrer, pointer, terminer (`work_repairorder`) | — | ✓ | ✓ | — | ✓ |
| Contrôle qualité (`check_repairorder`) | — | — | ✓ | — | ✓ |
| Livrer (`deliver_repairorder`) | ✓ | — | ✓ | — | ✓ |
| Pièces (demandes, commande, réception) | ✓ | — | ✓ | ✓ | ✓ |
| Décider un retour sous garantie | — | — | ✓ | — | ✓ |
| Référentiels et paramètres | — | — | — | — | ✓ |

Séparation des tâches : le contrôleur qualité n'a pas travaillé sur l'OR (P10).
