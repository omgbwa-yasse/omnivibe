# 92 Entrepôt pour tiers — Spécification fonctionnelle (v0.2)

## 1. Arbre des fonctionnalités

| Code | Fonctionnalité | MoSCoW | Cible |
|---|---|---|---|
| F01 | Zones, types d'emplacement, emplacements hiérarchiques (allée, rack, niveau) | Doit | v0.2 |
| F02 | Contrats et grilles (stockage, manutention, commandes, lignes, surface, prestations) | Doit | v0.1 / v0.2 |
| F03 | Articles clients (GTIN, conditionnement, condition de stockage, durée de vie) | Doit | v0.1 / v0.2 |
| F04 | Avis d'arrivée, arrivée à quai, réception | Doit | v0.1 / v0.2 |
| F05 | Écarts et quarantaine | Doit | v0.2 |
| F06 | Rangement guidé | Doit | v0.2 |
| F07 | Déplacements, blocages et libérations | Doit | v0.1 / v0.2 |
| F08 | Commandes : réservation FEFO / FIFO, prélèvement, colis, expédition | Doit | v0.1 / v0.2 |
| F09 | Prélèvement ligne à ligne, prélèvement partiel | Doit | v0.2 |
| F10 | Vagues de préparation et liste de prélèvement | Devrait | v0.2 |
| F11 | Étiquettes SSCC | Doit | v0.2 |
| F12 | Inventaires tournants | Doit | v0.2 |
| F13 | Facturation périodique et relevé | Doit | v0.1 / v0.2 |
| F14 | Alertes de péremption, tâche quotidienne | Doit | v0.2 |
| F15 | Portail client et EDI | Pourrait | Add-on |

## 2. Règles de gestion

| Code | Règle | Paramètre |
|---|---|---|
| RG01 | Rangement sur un emplacement débloqué, de capacité (palettes) et de poids suffisants, dans une zone compatible avec la condition de stockage ; zone de quarantaine réservée au stock bloqué ; réception seulement sous contrat actif | — |
| RG02 | Date de péremption obligatoire pour un article suivi ; sortie FEFO, sinon FIFO ; durée de vie minimale de la commande respectée | P05 |
| RG03 | Jamais plus que le disponible (stock libre − réservé) | — |
| RG04 | Palettes-jours = somme quotidienne des palettes occupées (arrondi à la palette par article), ajustements d'inventaire compris | — |
| RG05 | Une commande ou une réception ne porte que les articles de son client | — |
| RG06 | Facture = stockage + manutention + lignes de grille + prestations | — |
| RG07 | Pas de période facturée deux fois | — |
| RG08 | GTIN et SSCC à clé de contrôle GS1 valide ; SSCC construit avec le préfixe GS1 | P07 |
| RG09 | Écart quantité au-delà de la tolérance, avarie et durée de vie courte enregistrés ; marchandise avariée ou à durée de vie courte en quarantaine | P05, P06 |
| RG10 | Rangement guidé : emplacement contenant déjà l'article, sinon le moins rempli compatible | — |
| RG11 | Réservation à l'allocation ; prélèvement partiel libère le reste ; annulation libère tout ; vague clôturée quand toutes ses commandes sont prélevées | — |
| RG12 | Inventaire : toutes les lignes comptées ; écart au-delà de P09 % justifié ; ajustement tracé ; stock réservé jamais sous sa réservation | P08, P09 |
| RG13 | Prestation annexe sur une ligne de grille « prestation » du même contrat, période non facturée | — |
| RG14 | Stock bloqué ou en quarantaine non réservable ; blocage impossible si réservé ; stock périmé non libérable | — |
| RG15 | Avec P10, expédition seulement avec colis ; colis sur commande prélevée | P10 |
| RG16 | Minimum mensuel : complément si le total est inférieur | — |

## 3. Notifications

| Code | Événement | Destinataires |
|---|---|---|
| N01 | warehousing.stock.expiring | Responsable d'entrepôt, client (relevé) |

## 4. Rapports

| Code | Rapport | Service |
|---|---|---|
| R01 | Stock du client par article, lot, emplacement | `inventory` |
| R03 | Occupation par zone | `occupancy` |
| R04 | Exactitude d'inventaire | `count_accuracy` |
| R05 | Commandes par statut | `orders_by_status` |
| R06 | Liste de prélèvement d'une vague | `pick_list` |

## 5. Droits par défaut

| Action | Opérateur | Responsable d'entrepôt | Administrateur |
|---|---|---|---|
| Réceptionner, ranger, déplacer | ✓ | ✓ | ✓ |
| Préparer, expédier | ✓ | ✓ | ✓ |
| Compter | ✓ | ✓ | ✓ |
| Valider un inventaire | — | ✓ | ✓ |
| Contrats, grilles, facturation | — | ✓ | ✓ |
| Paramètres | — | — | ✓ |
