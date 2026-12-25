# Interventions terrain — Guide d'administration

## Ordre de mise en route
1. Activer le module pour l'entité (il requiert **Contacts**).
2. Installer les valeurs par défaut : `python manage.py field_service_defaults --entity <id>`. Cela crée 5 types d'intervention (avec leurs listes de contrôle) et 6 motifs de visite manquée. La commande peut être relancée sans risque : elle ne crée rien en double et ne remplace aucune personnalisation.
3. Déclarer les techniciens (onglet **Techniciens**) : personne, agence, compétences, couleur.
4. Attribuer les droits (postes) :

| Poste type | Droits |
|------------|--------|
| Commercial, service client | `field_service.request` |
| Technicien | `field_service.execute` (+ `request`) |
| Planificateur | `request`, `view`, `dispatch`, `manage`, `report` |
| Responsable du service | tous, dont `admin` |

Un droit `view` ou `dispatch` donné **à l'unité** ne couvre que les interventions des techniciens de cette unité (une agence ne voit pas les interventions des autres).

5. Vérifier l'état de configuration (C01 à C04).

## Paramètres
| Code | Clé | Défaut | Effet |
|------|-----|--------|-------|
| P01 | `numbering.intervention_pattern` | `{TYPE}-{YYYY}-{SEQ:5}` | Numéro des interventions ; `{TYPE}` = préfixe du type. Verrouillé dès la première intervention de l'année. |
| P02 | `schedule.default_minutes` | 60 | Durée du créneau quand le type n'en a pas. |
| P03 | `schedule.allow_overlap` | Non | Autorise deux interventions simultanées pour un même technicien. |
| P04 | `checkin.max_distance_m` | 500 | Au-delà de cet écart entre la position d'arrivée et le site, l'arrivée est marquée « hors site ». 0 = pas de contrôle. |
| P05 | `completion.signature_default` | Oui | Valeur par défaut de « signature exigée » pour un nouveau type. |
| P06 | `reminders.enabled` | Oui | Relance quotidienne des interventions en retard. |

## Types d'intervention
Chaque type porte : code, libellés, **préfixe** (numéro), nature (corrective, préventive, installation, autre), **durée**, **compétence exigée** (le technicien doit l'avoir), **signature exigée**, **liste de contrôle**.

Liste de contrôle (API `POST /api/v1/field/types`) :
```json
[{"key": "safety", "label": "Consignes de sécurité respectées", "kind": "bool", "required": true},
 {"key": "reading", "label": "Mesure relevée", "kind": "number", "required": false}]
```
Natures de point : `bool` (case), `text`, `number`. Un point obligatoire doit être renseigné pour terminer.

## Tâche planifiée
`field_service_daily` chaque jour à 9 h : prévient les planificateurs des interventions planifiées avant le jour courant et jamais commencées, et des demandes dont la date souhaitée est dépassée. Une seule relance par intervention et par jour.

## Données personnelles
- Adresse, téléphone, consignes d'accès et coordonnées du site, signature et position d'arrivée ne sont montrés qu'au technicien affecté et aux personnes ayant `view` ou `dispatch` ; le demandeur ne voit que le nom du site et la ville.
- La position du technicien n'est lue qu'une fois, quand il appuie sur « Je suis arrivé », et seulement s'il l'autorise dans son navigateur. Aucun suivi continu.
- La signature est enregistrée avec l'horodatage et une empreinte SHA-256 du rapport, des réponses et des pièces : toute modification ultérieure serait détectable.

## Intégrations
- **Facturation** (add-on) : s'abonner à `field_service.intervention_closed`, qui porte `billable` et `lines` (main-d'œuvre en heures, pièces avec coût unitaire).
- **Autres modules** (Helpdesk, Ventes…) : appeler l'interface publique `modules.field_service.services.interventions.request_intervention(..., source="helpdesk.ticket:<id>", system=True)`.
- **Tableaux de bord** : 5 indicateurs publiés (`field_service.*`).

## Configurations types
| Taille | Réglages |
|--------|----------|
| 1 à 5 techniciens | Droits à l'entité ; P04 à 0 si les sites n'ont pas de coordonnées |
| Plusieurs agences | Un technicien par agence (unité), droits `view`/`dispatch` à l'unité pour chaque chef d'agence |
| Contrôles réglementaires | Type « Contrôle » avec signature exigée et liste de contrôle complète |
