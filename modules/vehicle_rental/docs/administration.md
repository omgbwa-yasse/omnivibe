# 63 Location de véhicules — Guide d'administration

## Ordre de mise en service
1. **Catégories et tarifs** : tarif journalier, km inclus, prix du km supplémentaire, caution, **franchise**, âge minimal, ancienneté du permis. Contrôle C01 bloquant, C04 conseillé.
2. **Agences** puis **allers simples autorisés** (avec leurs frais), si vous rendez les véhicules ailleurs qu'au départ.
3. **Saisons** (coefficient en %, ex. 120 pour +20 %) et **dégressivité** (livrée : 7 j −10 %, 28 j −25 %).
4. **Options et assurances** : prix par jour ou par location, plafond de jours, nombre d'unités ; pour un rachat de franchise, la franchise qui s'applique avec l'option.
5. **Barème des dommages** : coûts forfaitaires repris quand l'agent choisit un type de dommage.
6. **Flotte** : chaque véhicule avec sa catégorie et son agence, puis ses **documents** (assurance, contrôle technique) : sans assurance valide jusqu'au retour, le départ est refusé (P07).
7. **Paramètres** (`/settings`, module Location de véhicules) : P03 carburant, P04 tolérance, P06 permis, P08 délai de restitution des cautions, P10 frais de contravention, P11 franchise, P15 délai de confirmation, P16 lien avec le garage.

## Configurations types

| Loueur | Réglages conseillés |
|---|---|
| Petite agence unique | Pas d'agence ni d'aller simple ; P08 = 0 (restitution manuelle) ; P16 selon la présence du garage |
| Réseau d'agences | Agences, allers simples, transferts ; P08 = 7 ; P17 = 1 |
| Location avec chauffeur | Option « Chauffeur » ; P06 sans effet (le client ne conduit pas) : créer le chauffeur comme conducteur |

## Exploitation
- Tâche `vehicle_rental_daily` (6 h) : `python manage.py vehicle_rental_daily`.
- Lien garage : avec le module 49 installé, chaque immobilisation ouvre un ordre de réparation au nom de l'entité ; sa livraison rend le véhicule disponible.
- Migration 0002 (v0.1 → v0.2) : conducteurs créés à partir des contrats, cautions créées pour les contrats déjà ouverts, documents d'assurance créés à partir de « assuré jusqu'au ». Rien n'est supprimé.
