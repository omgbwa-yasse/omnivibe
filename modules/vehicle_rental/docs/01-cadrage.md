# 63 Location de véhicules — Cadrage (v0.2)

Cadrage du groupe validé le 22/12/2026 (`docs/groupe-transport.md`).

| # | Information | Décision |
|---|---|---|
| 1 | Module | 63 Location de véhicules (`vehicle_rental`) |
| 2 | Type | Module vertical (Transport et logistique) |
| 3 | Problème | Véhicules indisponibles sans raison connue, dommages non refacturés, cautions mal suivies, contraventions payées par le loueur |
| 3b | Objectifs mesurables | Taux d'utilisation par catégorie (R01, R04) ; dommages refacturés au retour (R03) ; chaque caution restituée ou retenue avec un motif ; aucune contravention sans décision |
| 4 | Utilisateurs | Agent de comptoir, chef d'agence, gestionnaire de flotte, convoyeur, administrateur du module ; client (portail via l'add-on `rental_online`) |
| 5 | Requiert | 9 Contacts, 17 Ventes (factures), 21 Contrats (contrat-cadre d'entreprise, facultatif par location) |
| 5b | Facultatif | 49 Garage : chaque immobilisation ouvre un ordre de réparation ; la livraison de l'OR remet le véhicule en location (RG18) |
| 6 | Add-ons | `rental_online` (réservation publique), `rental_gps` (télématique via 36 Flotte) |
| 7 | Contraintes | Âge et ancienneté du permis ; assurance et contrôle technique valides jusqu'au retour ; franchise plafonnant la refacturation des dommages ; contravention refacturée avec la preuve de la location ; données personnelles des conducteurs (125) |
| 8 | Périmètre v0.2 | Agences et allers simples ; catégories (code ACRISS), saisons, dégressivité ; options et rachats de franchise ; conducteurs et liste de refus ; réservation → contrat ; conducteurs additionnels ; prolongation ; états des lieux signés ; dommages et barème ; caution ; contraventions ; transferts entre agences ; immobilisations reliées au garage ; sinistres ; rapports R01–R04 ; tâche quotidienne |
| 8b | Hors périmètre | Réservation en ligne et paiement (add-on), télématique (add-on), revenue management, location longue durée avec loyers mensuels (relève de 21 Contrats) |
| 9 | Volumes | 20 à 500 véhicules par agence ; 10 à 300 contrats par jour |

## Hypothèses
- La caution est enregistrée (préautorisation, espèces, mobile money) mais pas encaissée par Omni : le mouvement d'argent reste dans 20 Caisse ou chez le prestataire de paiement.
- La refacturation d'une contravention suppose que la loi permet au loueur de la refacturer ou de désigner le conducteur ; les deux voies existent (`recharge`, `designate`).

## Points ouverts (sans blocage)
- VERIFY : délais de désignation du conducteur selon le pays (paramètre à ajouter au pack pays si besoin).
