# 01 — Cadrage : 36 Livraisons et flotte (`fleet`)

| # | Élément | Décision |
|---|---------|----------|
| 1 | Module | 36 Livraisons et flotte — module transversal (groupe 6 Opérations) |
| 2 | Type | Module ; nom technique `fleet` |
| 3 | Problème | Véhicules de l'entreprise suivis sur tableur, papiers expirés découverts au contrôle, consommation non surveillée, livraisons sans preuve ni suivi |
| 3 | Objectifs | Aucun véhicule ne part avec un document obligatoire expiré ; chaque livraison a une preuve (signature, nom) ou un motif d'échec ; consommation anormale signalée ; coût au kilomètre connu |
| 4 | Utilisateurs | Gestionnaire de flotte, répartiteur (planifie les tournées), chauffeur (téléphone, sa tournée), direction (rapports), client (lien de suivi) |
| 5 | Dépendances | Noyau seulement. Contacts (9) facultatif : destinataire choisi parmi les contacts. Ventes (6) facultatif : la livraison garde la référence du document d'origine |
| 6 | Add-ons | Facultatifs : `fleet_gps` (positions temps réel), `fleet_optimizer` (optimisation d'itinéraire), `fleet_billing` (frais de livraison facturés), `fleet_maintenance` (bons de travail dans le module 35) |
| 7 | Contraintes | Documents obligatoires selon le pays (assurance, visite technique, carte grise, vignette, licence de transport) : liste de valeurs livrée, complétée par les packs pays. Permis de conduire et catégories |
| 8 | MVP | Véhicules, chauffeurs, documents et échéances, relevés kilométriques, carburant et anomalies, dépenses, sinistres, entretiens périodiques, livraisons, tournées, preuve de livraison, suivi public, rapports |
| 8 | Hors MVP | GPS temps réel, optimisation automatique d'itinéraire, cartes, télématique, gestion des pneus |
| 9 | Volumes | 5 à 300 véhicules ; 20 à 2 000 livraisons par jour et par entité |

Hypothèses : une livraison appartient à une seule tournée à la fois ; une tournée = un véhicule + un chauffeur + une date. Les distances sont en kilomètres, les volumes en litres et m³, les montants dans la devise de l'entité.

Distinctions : le module 93 « Coursier » sert les entreprises de messagerie (commandes de clients tiers) ; le 63 « Location de véhicules » loue des véhicules ; le 49 « Garage » répare des véhicules de clients. Le 36 gère **la flotte de l'entreprise et ses propres livraisons**.
