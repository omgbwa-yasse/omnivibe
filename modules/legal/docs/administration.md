# Affaires juridiques — Guide d'administration

## Ordre de mise en route
1. Activer le module pour l'entité (il requiert **Contacts**).
2. Installer les valeurs par défaut : `python manage.py legal_defaults --entity <id>`. La commande crée 6 types de dossier et 7 juridictions. On peut la relancer : elle ne crée rien en double et ne remplace aucun libellé modifié.
3. Attribuer les droits :

| Poste type | Droits |
|------------|--------|
| Tout salarié | `legal.request` |
| Juriste | `request`, `handle`, `view` |
| Responsable juridique | tous, dont `manage` et `admin` |
| Direction financière | `request`, `view`, `report` |

Un juriste rattaché à une filiale ou à un service peut recevoir `handle` et `view` **à l'unité** : il ne voit alors que les dossiers de cette unité.

4. Vérifier l'état de configuration (C01 à C04).

## Confidentialité
- Un dossier **confidentiel** n'est visible que par son responsable, les membres de son équipe, son demandeur et les titulaires de `legal.admin`. `legal.view` et `legal.manage` ne suffisent pas.
- Le demandeur d'un conseil voit sa question, l'avis, l'issue et les notes non internes. Il ne voit ni montants, ni risque, ni parties, ni frais, ni journal d'audit.
- L'administration Django n'affiche que le numéro et l'état des dossiers, en lecture seule.

## Paramètres
| Code | Clé | Défaut | Effet |
|------|-----|--------|-------|
| P01 | `numbering.matter_pattern` | `{TYPE}-{YYYY}-{SEQ:4}` | Numéro ; `{TYPE}` = préfixe du type. Verrouillé dès le premier dossier de l'année. |
| P02 | `advice.type_code` | `advice` | Type affecté aux demandes de conseil (il doit être de nature *conseil*). |
| P03 | `deadlines.reminder_days` | `15,7,1` | Jours avant un délai où un rappel part. |
| P04 | `closing.drop_open_deadlines` | Non | À la clôture, abandonne les délais restés ouverts au lieu de refuser. |
| P05 | `hearings.reminder_days` | 1 | Rappel d'audience N jours avant (0 = le jour même). |
| P06 | `risk.provision_required` | Oui | Refuse un risque « probable » sans provision (IAS 37, SYSCOHADA). |
| P07 | `review.default_days` | 90 | Périodicité de revue d'un dossier si son type n'en fixe pas (0 = pas de revue). |

## Tâche planifiée
`legal_daily`, chaque jour à 7 h, envoie :
- les rappels de délais (P03) ;
- les alertes de délais dépassés, au responsable du délai, à l'équipe et aux responsables juridiques ;
- les rappels d'audience (P05) ;
- les rappels de revue de risque.

Chaque élément n'est rappelé qu'une fois par jour. Réévaluer le risque d'un dossier repousse sa prochaine revue.

## Intégrations
- **Comptabilité** (add-on) : s'abonner à `legal.provision_changed`, qui donne la nouvelle provision, l'ancienne et la devise. À la clôture, la provision est remise à zéro.
- **Autres modules** : `modules.legal.services.matters.request_advice(actor=, entity_id=, title=, question=)` ouvre une demande de conseil.
- **Tableaux de bord** : 6 indicateurs `legal.*`.

## Référentiels
Onglet **Référentiels** de Juridique, visible des responsables (`legal.manage`) : types de dossier, juridictions et délais de procédure. Chaque ligne s'ouvre pour être modifiée ; décocher « Actif » l'archive. API : `POST /api/v1/legal/references/{types|jurisdictions|rules}` (création ou mise à jour par code).

**Avant la mise en service, relisez les délais modèles** : leurs durées sont indicatives et doivent être alignées sur le code de procédure applicable. Renseignez la base légale de chacun. Pour que les jours fériés soient exclus du calcul, déclarez-les dans le module Présences.

Aperçu d'une échéance : `GET /api/v1/legal/due-date?rule=<id>&start=AAAA-MM-JJ`.

## Langue
Les messages d'erreur et de notification du serveur sont traduits en français (`locale/fr`). Après toute modification du catalogue, lancez `python tools/compilemessages.py`.
