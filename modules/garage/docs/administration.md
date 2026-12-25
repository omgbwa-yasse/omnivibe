# 49 Garage — Guide d'administration

## Ordre de mise en service

1. **Métiers et taux** (`Référentiels › Taux horaires`) : ajustez les taux livrés (mécanique, électricité, carrosserie, peinture). Contrôle C01 bloquant.
2. **Ponts et postes** : un enregistrement par pont élévateur, fosse, banc, cabine. Ils servent au planning (rendez-vous) et à la règle « un OR par pont ».
3. **Barème des opérations** : temps barème, métier, garantie et pièces habituelles (`[{"product_code": "FLT", "quantity": 1}]`). Les opérations livrées sont des exemples.
4. **Plans d'entretien** : intervalles km / mois et opérations ; affectez un plan aux véhicules (sinon P05 et P19).
5. **Points de contrôle** : réception et contrôle qualité.
6. **Véhicules de courtoisie**, si vous en prêtez.
7. **Paramètres** (`/settings`, module Garage) : seuil d'accord du devis (P03), validité (P07), tolérance (P08), contrôle qualité (P09, P10), rappels (P12, P13), courtoisie (P15, P16), numérotation (P01, verrouillée après le premier OR).

## Configurations types

| Atelier | Réglages conseillés |
|---|---|
| Petit atelier (1–3 mécaniciens) | P03 = 100 000, P09 = oui, P10 = non (le patron contrôle) |
| Atelier de concession | P03 = 0 (devis toujours), P08 = 5, P10 = oui, P17 selon l'origine des véhicules |
| Atelier de flotte interne | P03 élevé, P09 = oui ; véhicules créés par l'interface des modules 63 et 64 |

## Exploitation

- Tâche `garage_daily` (6 h) : rappels d'entretien et expiration des devis. Lancement manuel : `python manage.py garage_daily`.
- Valeurs par défaut : installées à la création d'une entité ; relance sans doublon par l'assistant de configuration.
- Migration 0002 (v0.1 → v0.2) : aucune donnée supprimée ; garanties créées pour les OR déjà livrés ; taux « Mécanique » créé pour les entités qui avaient déjà des OR.
