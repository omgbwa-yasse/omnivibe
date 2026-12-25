# Changelog

## 0.1.1 — 2026-12-21
### Ajouté
- Catalogue français des messages du serveur (`locale/fr`).

## 0.1.0 — 2026-12-21
### Ajouté
- Sites clients, types d'intervention avec liste de contrôle, techniciens et compétences, motifs de visite manquée (valeurs par défaut idempotentes).
- Cycle de l'intervention : demande, planification sans chevauchement (P03) et contrôle de compétence, trajet, arrivée avec contrôle de distance (P04), fin avec rapport, liste de contrôle, pièces, signature ou absence motivée et empreinte SHA-256, visite manquée, validation, annulation.
- Planning du jour par technicien et file des demandes, vue « Ma journée » pour téléphone avec signature au doigt.
- Visibilité par technicien, demandeur et unité du technicien ; champs personnels masqués au demandeur.
- Notifications N01–N04, relance quotidienne `field_service_daily`, rapports R01–R04, 5 indicateurs pour les tableaux de bord, recherche globale.
- Événement `field_service.intervention_closed` avec les lignes facturables.

### Migrations
- `0001_initial`.
