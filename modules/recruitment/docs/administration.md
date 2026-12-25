# Recrutement — guide d'administration

## Ordre de configuration recommandé

1. **Activer le module** pour l'entité (registre) ; le module Dossiers RH doit l'être aussi.
2. **Recrutement → Configuration → Installer les valeurs par défaut** : motifs, sources, motifs de refus, pipeline standard (6 étapes), grille standard (5 critères), 5 modèles de messages, vivier général. Relancer ne crée aucun doublon et n'écrase rien.
3. **Postes** (module Organisation) : donner les droits de la matrice ci-dessous. Le contrôle C03 exige au moins un chargé de recrutement ; C04 signale l'absence d'approbateur des propositions.
4. **Paramètres** : vérifier surtout P02 (seuil d'approbation de la direction), P04 (conservation), P05 (avis masqués), P10 (message obligatoire).
5. **Relire les modèles de messages** puis cocher P14 (contrôle C05).
6. Dans les Dossiers RH, vérifier que les **types de salarié** et **types de contrat** existent : le formulaire d'embauche les propose.

## Droits

| Poste | Droits |
|-------|--------|
| Chargé de recrutement | `recruitment.view`, `request`, `manage`, `evaluate`, `hire`, `report`, `approve_requisition` |
| Direction | `recruitment.view`, `approve_requisition`, `approve_offer`, `report` |
| Administrateur recrutement | `recruitment.view`, `manage_reference`, `admin` |
| Manager (portée unité) | `recruitment.request`, `recruitment.evaluate` |
| Salarié | aucun droit requis pour postuler en interne ou coopter |

Le jury n'a pas besoin de droit : être désigné jury d'une offre ou d'un entretien suffit pour voir et évaluer ces candidatures (sans les coordonnées du candidat).

Séparations des tâches appliquées par le système : la personne qui valide une demande ne l'approuve pas en direction (RG02) ; le rédacteur d'une proposition ne l'approuve pas (D3).

## Paramètres

| Code | Clé | Défaut | Effet |
|------|-----|--------|-------|
| P01a | `numbering.requisition_pattern` | `DR-{YYYY}-{SEQ:4}` | N° de demande |
| P01b | `numbering.opening_pattern` | `OF-{YYYY}-{SEQ:4}` | N° d'offre |
| P02 | `requisition.direction_threshold` | 0 | Au-delà, la direction approuve ; 0 = toujours |
| P03 | `opening.without_requisition` | Non | Offre sans demande approuvée |
| P04 | `retention.months` | 24 | Anonymisation des candidats inactifs |
| P05 | `evaluation.blind` | Oui | Avis du jury masqués avant sa propre évaluation |
| P06a / P06b | `documents.extensions` / `documents.max_mb` | pdf,doc,docx,jpg,png / 5 | Pièces acceptées |
| P07 | `internal.inform_manager` | Oui | Manager informé quand son salarié passe en entretien |
| P08 | `applications.after_deadline` | Oui | Le chargé peut saisir après la date limite |
| P09 | `applications.stale_days` | 10 | Alerte candidatures sans mouvement |
| P10 | `closing.message_required` | Oui | Message obligatoire au refus |
| P11 | `export.include_evaluations` | Non | Évaluations dans l'export candidat |
| P12 | `internal.notify_employees` | Non | Notifier les salariés des offres internes |
| P13 | `offer.response_days` | 7 | Délai de réponse par défaut |
| P14 | `templates.reviewed` | Non | Modèles relus (C05) |

## Pipelines et grilles

- Un pipeline contient au moins 3 étapes, **une** étape de rôle `offer` et **une** étape `hired` placée en dernier. Il est copié sur chaque offre : le modifier ensuite n'affecte pas les offres existantes.
- Une grille compte de 1 à n critères pondérés de 1 à 5. Un critère contenant un motif de discrimination (âge, sexe, religion, origine, grossesse, situation familiale, handicap, syndicat…) déclenche un avertissement. Une grille déjà utilisée n'est plus modifiable : en créer une nouvelle.

## Tâche quotidienne

`python manage.py recruitment_daily` (planifiée à 6 h) : propositions échues → expirées ; rappel J-1 des entretiens au jury ; alerte des candidatures sans mouvement ; anonymisation des candidats inactifs depuis P04 mois (sauf candidature ouverte, embauche, salarié ou consentement vivier en cours).

## Configurations types

| Taille | Conseil |
|--------|---------|
| < 50 salariés | P02 = salaire plafond courant, P03 = Oui, un seul chargé qui est aussi approbateur de demandes ; une autre personne détient `approve_offer` |
| 50–500 | Valeurs par défaut ; managers en portée unité ; direction distincte |
| > 500 | P09 réduit à 5 jours, plusieurs pipelines (cadres, ouvriers, stages), P12 = Oui |
