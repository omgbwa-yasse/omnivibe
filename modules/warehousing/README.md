# 92 Entrepôt pour tiers (`warehousing`)

Logistique pour compte de tiers : zones et emplacements, contrats et grilles, articles clients (GTIN), avis d'arrivée, réception avec écarts et quarantaine, rangement guidé, réservations FEFO / FIFO, vagues, prélèvements, colis SSCC, inventaires tournants, facturation périodique avec relevé.

- Dépendances : ventes (17), stock (19, pour les entrepôts uniquement).
- Configuration : `docs/administration.md` ; contrôles C01–C03.
- Tâche planifiée : `python manage.py warehousing_daily`.
