# 03 — Configuration du module 78 Planning d'équipes

Source de vérité : `omni_manifest.yaml` (paramètres), `settings.py` (lecture typée, contrôles), `defaults.py` (valeurs livrées), `country_packs/cm/shifts.py` (pack pays).

## 3.1 Paramètres

Portée : organisation puis entité ; modifiables par `shifts.admin` (écran Paramètres du noyau). Aucun n'est verrouillé après usage : une nouvelle valeur s'applique aux contrôles suivants, pas aux plannings déjà verrouillés.

| Code | Clé | Libellé | Type | Défaut | Bornes | Section | Effet |
|------|-----|---------|------|--------|--------|---------|-------|
| P01 | `roster.default_days` | Durée proposée d'un nouveau planning | Entier (jours) | 7 | 1–93 | Général | Pré-remplissage F05 |
| P02 | `roster.publish_notice_days` | Rappel d'un planning non publié | Entier (jours avant le début) | 7 | 0–60 (0 = jamais) | Notifications | Tâche quotidienne |
| P03 | `swaps.enabled` | Échanges entre employés | Booléen | Oui | — | Général | F11 refusé si non |
| P04 | `work.legal_weekly_hours` | Durée légale hebdomadaire | Décimal (h) | 40 (pack CM) | 1–80 | Règles | RG10, rapport R03 |
| P05 | `rest.daily_hours` | Repos minimal entre deux quarts | Entier (h) | 11 | 0–24 | Règles | RG05 |
| P06 | `rest.weekly_hours` | Repos hebdomadaire consécutif | Entier (h) | 24 (pack CM) | 0–72 | Règles | RG06 |
| P07 | `max.daily_hours` | Durée maximale par jour | Entier (h) | 10 | 1–24 | Règles | RG07 |
| P08 | `max.weekly_hours` | Durée maximale par semaine | Entier (h) | 48 | 1–84 | Règles | RG08 |
| P09 | `night.range` | Plage de nuit | Texte `HH:MM-HH:MM` | 22:00-06:00 (pack CM) | — | Règles | Heures de nuit (R04) |
| P10 | `rules.blocking` | Repos et maxima bloquants | Booléen | Oui | — | Règles | RG05–RG08 : erreur (oui) ou avertissement (non) |
| P11 | `roster.max_days` | Durée maximale d'un planning | Entier (jours) | 93 | 7–366 | Général | RG15 |
| P12 | `privacy.keep_years` | Conservation des quarts | Entier (années) | 5 | 1–30 | Données personnelles | Purge (S29) |

Les valeurs marquées « pack CM » viennent du pack Cameroun et portent la mention **VERIFY** : elles doivent être confirmées par un juriste (Code du travail, loi 92/007, art. 80, 81, 88).

## 3.2 Données de référence

| Liste | Livré par défaut | Champs | Règles |
|-------|------------------|--------|--------|
| Types de quart (`ShiftType`) | J (journée), M (matin), AM (après-midi), N (nuit), AST (astreinte) | Code, nom, début, fin, pause, couleur, nature travail / astreinte | Fin < début = finit le lendemain (RG02) ; archivable, non supprimable si utilisé (T6) |
| Postes de travail (`WorkPost`) | — | Code, nom, unité, qualification requise | Qualification contrôlée par RG11 si le module Formation est présent |
| Équipes (`Team`, `TeamMember`) | — | Code, nom, unité, membres avec décalage dans le cycle | Un employé peut appartenir à plusieurs équipes |
| Cycles de rotation (`RotationCycle`, `CycleDay`) | 3X8, 2X12, 5-2 | Code, nom, premier jour, séquence de 1 à 56 jours (type ou repos) | Au moins un jour travaillé |
| Besoins (`Requirement`) | — | Poste, type de quart, jour de semaine, effectif | Unicité poste × type × jour |

## 3.3 Séquences et modèles

Aucune séquence : un planning est identifié par son unité et sa période. Les messages N01–N05 passent par le module Notifications (règle `shifts_alert`).

## 3.4 Postes par défaut

| Poste | Droits |
|-------|--------|
| Chef d'équipe (`team_leader`) | view, approve, report |
| Planificateur (`planner`) | view, plan, publish, approve, report |
| Responsable RH (`hr_manager`) | view, plan, publish, approve, lock, report |
| Administrateur du planning (`shifts_admin`) | view, manage_reference, report, admin |

Périmètre conseillé : unité pour le chef d'équipe et le planificateur, entité pour les RH.

## 3.5 Contrôles « module configuré »

| Code | Contrôle | Bloquant | Correction |
|------|----------|----------|------------|
| C01 | Au moins un type de quart actif | Oui | Configuration → Installer les valeurs par défaut |
| C02 | Au moins un poste et un besoin | Non | Configuration → Postes, Besoins |
| C03 | Pack pays chargé pour l'entité | Non | Vérifier le pays de l'entité |

## 3.6 Valeurs par défaut (T11)

`defaults.install(entity_id)` (bouton de l'écran Configuration, commande `shifts_defaults`) crée les types de quart et les cycles du pack, par code, sans doublon et sans écraser une personnalisation. Il renvoie seulement les compteurs non nuls.

## 3.7 Pack pays et add-ons

- Pack Cameroun : P04, P05–P09, types de quart et cycles.
- Add-ons prévus, hors MVP : `shifts_auto` (optimisation) et `shifts_marketplace` (bourse aux quarts).
