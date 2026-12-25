# 126 Recouvrement — spécification

## Rôle
Suivre les créances clients échues (compte 411 de la comptabilité) et piloter leur recouvrement : balance âgée, dossiers par client, relances graduées par scénario, promesses de paiement et échéanciers, litiges, passage au contentieux.

## Dépendances
Requiert `contacts` et `accounting`. Ne crée aucune écriture : lit les écritures validées du compte client (préfixe P05) par tiers, avec lettrage FIFO des crédits sur les débits.

## Objets
| Classe | Rôle |
|---|---|
| Scenario / Step | Scénario de relance : étapes à J+n après l'échéance la plus ancienne, canal (courriel, SMS, courrier, appel), objet, texte avec variables, étape d'escalade |
| Case | Dossier par client : solde échu, plus ancienne échéance, niveau atteint, chargé, état (relances en cours, promesse, litige, contentieux, soldé) |
| Reminder | Relance préparée (à envoyer, envoyée, annulée), texte rendu |
| Promise | Promesse ou mensualité d'échéancier (en attente, tenue, non tenue, annulée) |
| Dispute | Litige (ouvert, réglé) qui suspend les relances |

## Règles
- RG01 Un dossier s'ouvre si l'échu dépasse P04 (montant minimum) après P03 jours de grâce ; il se solde automatiquement quand l'échu tombe à zéro.
- RG02 Au plus une relance par dossier et par jour ; jamais pendant un litige, une promesse en cours ou au contentieux.
- RG03 Une promesse est tenue si les règlements reçus depuis sa création (moins les promesses antérieures) couvrent son montant à la date promise ; sinon elle est non tenue et les relances reprennent (événement promise_broken).
- RG04 Une étape d'escalade propose le contentieux ; le passage reste une décision humaine.
- RG05 Les relances citent les intérêts de retard (P01, taux annuel) et l'indemnité forfaitaire (P02).
- DSO = créances / ventes des 90 derniers jours × 90.

## Envoi des relances
- Canal courriel : « Envoyer par courriel » expédie vraiment le message par la configuration SMTP de la messagerie (module 5 ; console en développement). Adresse : celle saisie sur le dossier, sinon celle du contact (référence client = identifiant du contact, ou même nom). Sans adresse ou en cas d'erreur SMTP, la relance reste « à envoyer » avec le motif ; l'envoi groupé rapporte les échecs client par client.
- Courrier, appel, SMS : marqués envoyés par le chargé (pas de passerelle SMS dans Omni).
- P06 : le traitement de nuit envoie lui-même les relances courriel.

## Paramètres
P01 `interest_rate`, P02 `fixed_indemnity`, P03 `grace_days` (3), P04 `min_overdue` (1000), P05 `account_prefix` (411), P06 `reminders.auto_email` (non). Contrôles : C01 scénario par défaut actif, C02 compte client présent.

## Droits
`collections.view_collections`, `collections.manage`, `collections.escalate`, `collections.admin`.

## Événements
`collections.case_opened`, `reminder_sent`, `promise_broken`, `case_escalated`, `case_closed`.

## Traitement planifié
`run_dunning` (commande `collections_run`) chaque nuit ; bouton « Lancer les relances » dans l'écran.

## Écrans
`/collections` balance âgée et indicateurs, `/collections/cases` et fiche dossier, `/collections/reminders` relances à envoyer, `/collections/scenarios`.

## Tests
`modules/collections/tests/test_collections.py` : 12 tests (envoi courriel, envoi automatique, ouverture, seuils, relance unique par jour, promesse tenue et non tenue, échéancier, litige, contentieux, clôture automatique, balance âgée et DSO, cloisonnement).
