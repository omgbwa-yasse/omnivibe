# Changelog

## 0.2.0 — 2026-12-21
### Ajouté
- Délais de procédure paramétrables (`DeadlineRule`) : durée en jours, jours ouvrés ou mois, report au jour ouvré suivant, base légale ; 5 modèles livrés.
- Calcul de l'échéance à partir d'un délai et d'un point de départ, jours fériés du module Présences pris en compte s'il est installé ; aperçu `GET /legal/due-date`.
- Écran **Référentiels** (`/legal/settings`) pour les types, juridictions et délais ; API `POST /legal/references/{types|jurisdictions|rules}`.
- Catalogue français des messages du serveur.

### Migration
- `0002_deadline_rules` : nouvelle table et champs `rule`, `start_on` sur les délais. Relancer `legal_defaults` pour installer les délais modèles.

## 0.1.0 — 2026-12-21
### Ajouté
- Types de dossier et juridictions (valeurs par défaut idempotentes).
- Dossiers contentieux, précontentieux, réglementaires et de conseil :
  - parties (Contacts), équipe, journal ;
  - risque et provision (RG04), revue périodique ;
  - suspension, clôture avec issue et reprise de provision, réouverture, annulation.
- Demandes de conseil par tout salarié, prise en charge, avis obligatoire à la clôture.
- Audiences (tenue, renvoi chaîné, annulation), délais de procédure, frais.
- Confidentialité :
  - un dossier confidentiel n'est visible que par le responsable, l'équipe, le demandeur et l'administrateur ;
  - un simple demandeur ne voit pas les champs internes.
- Rappels quotidiens `legal_daily` (délais, retards, audiences, revues), notifications N01–N07, rapports R01–R05, 6 indicateurs, recherche globale.

### Migrations
- `0001_initial`.
