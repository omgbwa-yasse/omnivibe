# Groupe Immobilier et construction — approfondissement de 48, 61, 62, 100

Statut : **cadrage validé** le 23/12/2026 ; 48 Gestion locative en cours.

État de départ : les quatre modules existent en v0.1 sur le kit vertical (`omni/vertical.py`, écrans génériques `/apps`), avec 6 à 13 classes et une documentation partielle (01, 05, 06, api). Ils sont activés et ont une démo. Le skill les classe comme **sommaires** : il faut les porter au niveau d'un domaine complet (20 à 60 classes, référentiels, paramètres, documentation 01b → 07, recette).

Méthode : celle du groupe Transport. Chaque module garde son nom, ses données et ses URL. Une migration 0002 complète la v0.1 et reprend ses données ; aucune donnée n'est perdue.

Ordre proposé : **48 Gestion locative → 100 Copropriété → 61 Agence immobilière → 62 BTP**. La gestion locative d'abord : l'agence lui confie les biens loués (mandat de gestion) et la copropriété partage les lots et les propriétaires.

## 1. Cadrage

| # | | 48 Gestion locative (`property_rental`) | 100 Copropriété / syndic (`condominium`) |
|---|---|---|---|
| 1 | Type | Vertical | Vertical |
| 2 | Problème | Loyers impayés repérés tard, charges non régularisées, dépôts de garantie mal restitués, propriétaires sans relevé | Appels de fonds contestés, assemblées mal préparées, impayés de copropriétaires, travaux non suivis |
| 3 | Objectifs | Impayé relancé sous 5 jours ; régularisation annuelle des charges ; relevé de gérance mensuel au propriétaire | 100 % des appels répartis par clé ; procès-verbal d'assemblée produit le jour même ; recouvrement suivi par lot |
| 4 | Utilisateurs | Gestionnaire, comptable, technicien, propriétaire (relevé), locataire (quittance, demande) | Syndic, conseil syndical, comptable, copropriétaire |
| 5 | Requiert | 9 Contacts, 17 Ventes, 21 Contrats | 9 Contacts, 17 Ventes, 13 Comptabilité (écritures) |
| 6 | Add-ons | `rental_portal` (espace locataire), `rental_mobile_money` (paiement des loyers via 28) | `condo_vote_online` (vote à distance), `condo_portal` |
| 7 | Contraintes | Bail d'habitation ou professionnel selon le pays (pack) ; révision par indice ; dépôt de garantie plafonné ; quittance obligatoire | Tantièmes en millièmes ; majorités (simple, absolue, double) selon le pack pays ; fonds de travaux ; délai de convocation |
| 8 | MVP | Immeubles, lots et équipements ; propriétaires et mandats de gestion ; baux (durée, préavis, indexation, garants) ; état des lieux d'entrée et de sortie comparés ; appels de loyers et charges, quittances ; encaissements et lettrage ; relances graduées ; provisions et régularisation des charges ; révision annuelle ; dépôt de garantie (retenues motivées) ; incidents et interventions ; relevé de gérance et reversement au propriétaire ; honoraires | Immeuble, lots, tantièmes et clés de répartition ; budget prévisionnel voté ; appels de fonds trimestriels ; fonds de travaux ; dépenses par clé ; recouvrement et relances ; assemblées (convocation, ordre du jour, feuille de présence, pouvoirs, votes par majorité, procès-verbal) ; travaux votés et suivis ; conseil syndical ; régularisation annuelle par copropriétaire |
| 8b | Hors MVP | Portail locataire, signature électronique du bail | Vote en ligne, comptabilité complète du syndicat (via 13) |
| 9 | Volumes | 50 à 5 000 lots gérés | 5 à 200 immeubles, 10 à 500 lots chacun |

| # | | 61 Agence immobilière (`real_estate_agency`) | 62 BTP / chantiers (`construction`) |
|---|---|---|---|
| 1 | Type | Vertical | Vertical |
| 2 | Problème | Mandats expirés non suivis, prospects perdus, commissions mal réparties | Dépassements découverts en fin de chantier, situations de travaux contestées, sous-traitants non contrôlés |
| 3 | Objectifs | Rapprochement automatique biens ↔ demandes ; délai de vente mesuré ; commissions calculées à la signature | Marge par chantier suivie chaque mois ; avancement facturé par situation ; retenue de garantie suivie |
| 4 | Utilisateurs | Négociateur, directeur d'agence, assistant, vendeur, acquéreur | Conducteur de travaux, chef de chantier, métreur, comptable, maître d'ouvrage |
| 5 | Requiert | 9 Contacts, 17 Ventes | 9 Contacts, 17 Ventes, 19 Stock, 15 Projets |
| 6 | Add-ons | `agency_portals` (diffusion annonces), `agency_estimation` | `construction_bim`, `construction_rental` (matériel) |
| 7 | Contraintes | Mandat écrit obligatoire, durée et exclusivité ; registre des mandats numéroté ; LCB-FT (via pack compliance_aml) | Retenue de garantie (5 %) ; révision des prix par index ; pénalités de retard ; réception avec réserves |
| 8 | MVP | Mandats (simple, exclusif, gestion) et registre ; biens avec caractéristiques, photos et diagnostics ; estimation ; annonces ; demandes acquéreurs et rapprochement ; visites avec compte rendu ; offres et contre-offres ; compromis puis acte ; commissions partagées entre négociateurs et agences ; transfert d'un mandat de gestion vers 48 | Chantiers et lots de travaux ; bibliothèque d'ouvrages et sous-détails de prix ; devis et avenants ; budget et engagements ; situations de travaux avec avancement, retenue de garantie et révision ; sous-traitants (agrément, paiement direct) ; journal de chantier ; pointage main-d'œuvre ; matériaux sortis du stock ; matériel affecté ; réception et levée des réserves ; décompte général définitif |
| 8b | Hors MVP | Multidiffusion automatique | Planning Gantt (via 15), maquette BIM |
| 9 | Volumes | 50 à 2 000 biens en portefeuille | 5 à 100 chantiers actifs |

## 2. Classes visées

| Module | v0.1 | Cible | Principaux ajouts |
|---|---|---|---|
| 48 Gestion locative | 6 | ≈ 24 | immeubles et lots, équipements, propriétaires et mandats, garants, état des lieux détaillé, encaissements et lettrage, relances, régularisation des charges, révisions, dépôt de garantie, relevés et reversements, honoraires |
| 100 Copropriété | 13 | ≈ 24 | fonds de travaux, recouvrement et relances, convocation et ordre du jour, présences et pouvoirs, majorités, conseil syndical, régularisation annuelle, contrats de l'immeuble |
| 61 Agence | 7 | ≈ 20 | registre des mandats, caractéristiques et diagnostics, estimations, annonces, demandes et rapprochement, contre-offres, compromis, partage de commissions |
| 62 BTP | 9 | ≈ 24 | lots de travaux, bibliothèque d'ouvrages, avenants, budget et engagements, révision des prix, pointage, matériel, réception et réserves, décompte définitif |

## 3. Normes et points à vérifier

| Référence | Module | Décision |
|---|---|---|
| Indices de révision (IRL, ICC ou indice national) | 48, 62 | Liste de valeurs d'indices saisis par le client ; formule de révision paramétrée |
| Majorités d'assemblée | 100 | Règles par pack pays (OHADA / loi locale) ; défaut : simple, absolue, double |
| Retenue de garantie, pénalités | 62 | Paramètres (taux, plafond, délai de libération) |
| Mandat et registre | 61 | Numérotation sans trou, durée paramétrée |
| Données personnelles | tous | Locataires, garants, acquéreurs : durée de conservation (125) |

À vérifier avant de figer les valeurs par défaut : plafond du dépôt de garantie et majorités applicables au Cameroun ; elles seront livrées comme paramètres modifiables, sans valeur légale.

## 4. Liens entre modules

- 61 → 48 : un mandat de gestion signé crée le bien et le mandat côté gestion locative (`real_estate_agency.management_mandate.signed`).
- 48 ↔ 100 : un lot loué dans une copropriété reçoit ses appels de fonds ; la part récupérable devient charge locative.
- 62 → 100 : des travaux votés peuvent être confiés à une entreprise suivie en chantier.
