# 49 Garage — Cadrage (v0.2)

Validé le 22/12/2026 avec le groupe Transport ([docs/groupe-transport.md](../../../docs/groupe-transport.md)).

| # | Information | Valeur |
|---|-------------|--------|
| 1 | Numéro et nom | 49 Garage (`garage`) |
| 2 | Type | Module vertical (kit `omni/vertical.py`, écrans génériques `/apps/garage`) |
| 3 | Problème et objectifs | Atelier sans suivi : devis oubliés, pièces non facturées, garanties perdues. Objectifs : 100 % des pièces sorties facturées ; aucune promesse de restitution dépassée sans alerte ; taux de charge des ponts et efficacité des mécaniciens mesurés ; rappels d'entretien envoyés sans saisie |
| 4 | Utilisateurs | Réceptionnaire (accueil, devis, livraison), chef d'atelier (planning, contrôle qualité), mécaniciens (pointage), magasinier (pièces), caissier (facture), client (accepte le devis, signe l'état des lieux) |
| 5 | Modules requis | 9 Contacts, 17 Ventes (facture), 19 Stock (pièces). Facultatif : 18 Achats (commande des pièces manquantes) |
| 6 | Add-ons | `garage_insurance` (expertise, franchise, facture à l'assureur), `garage_appointments` (prise de rendez-vous en ligne via 11) — hors MVP |
| 7 | Contraintes | VIN ISO 3779 ; accord du client sur devis au-delà d'un seuil (P03) ; garanties pièces et main-d'œuvre ; preuve de l'état du véhicule à la réception |
| 8 | MVP | Réception signée, devis versionnés, opérations au barème, pointage, ponts, pièces et commandes, sous-traitance, contrôle qualité, livraison facturée, garanties et retours, rappels d'entretien, campagnes de rappel, véhicules de courtoisie, rendez-vous atelier |
| 8b | Hors MVP | Diagnostic OBD connecté, carrosserie avec expertise d'assurance, application mobile du mécanicien, photos (le socle Documents servira) |
| 9 | Volumes | 10 à 80 ordres par jour et par atelier ; 1 000 à 30 000 véhicules clients |

## Dépendances légères

Le garage ne lit ni n'écrit dans les tables des autres modules : facture par `omni.vertical.bill` (17), mouvements de stock par `stock_move` (19), commande fournisseur par `purchase` (18, facultatif). Les modules 63 Location et 64 Voyageurs mettent leurs véhicules à l'atelier par l'interface `services.open_repair_order` et sont prévenus par l'événement `garage.order.delivered`.

## Points ouverts

- Photos de l'état des lieux : à brancher sur le module Documents (14) quand il sera installé chez le client.
- Barème constructeur (temps officiels) : saisi par le client ; aucune base de données de temps n'est livrée.
