# 125 Protection des données personnelles — Fonctionnalités

## Arbre
| Code | Fonctionnalité | Priorité |
|------|----------------|----------|
| F01 | Catégories de données (sensibles ou non) | Doit — MVP |
| F02 | Registre des traitements : créer, modifier, activer, retirer | Doit — MVP |
| F03 | Revue périodique du registre | Doit — MVP |
| F04 | Analyse d'impact : rédiger, soumettre, valider ou renvoyer | Doit — MVP |
| F05 | Enregistrer une demande d'une personne | Doit — MVP |
| F06 | Vérifier l'identité, confier, prolonger | Doit — MVP |
| F07 | Rechercher les données de la personne dans les modules | Devrait — MVP |
| F08 | Répondre, refuser, clore | Doit — MVP |
| F09 | Signaler une violation (tout salarié) | Doit — MVP |
| F10 | Évaluer et notifier une violation, clore | Doit — MVP |
| F11 | Rappels et alertes | Doit — MVP |
| F12 | Effacer l'identité des demandeurs après conservation | Doit — MVP |
| F13 | Rapports et indicateurs | Doit — MVP |

## Grille standard (résumé)
| # | Traitement | Demande | Violation |
|---|-----------|---------|-----------|
| S01 Création | DPO | DPO | Tout salarié avec `privacy.declare` |
| S02 Modification | Brouillon ou actif ; journalisée | Tant qu'elle n'est pas close | Tant qu'elle n'est pas close |
| S05 Suppression | Interdite : retrait | Interdite ; identité effacée après P09 | Interdite (art. 33 §5) |
| S06 Numérotation | P10 `TRT-{SEQ:4}` | P01 | P02 |
| S12 Export | Registre JSON (`GET /privacy/registry`) | — | — |
| S15 Historique | Journal du noyau | Journal | Journal |
| S17 Notifications | N06 | N01–N03 | N04, N05 |
| S29 Données personnelles | — | Nom et contact du demandeur masqués hors DPO et personne chargée ; effacés après P09 | Description visible du DPO et du déclarant |

## Fiches

### F02 — Registre des traitements
- **Acteur** : DPO (`privacy.manage`).
- **Champs (art. 30)** :
  - nom et finalité ;
  - base légale : consentement, contrat, obligation légale, intérêts vitaux, mission d'intérêt public, intérêt légitime ;
  - catégories de données et catégories de personnes ;
  - destinataires et sous-traitants ;
  - transferts hors zone (pays, garantie) ;
  - durée de conservation et mesures de sécurité ;
  - unité et propriétaire.
- **Statuts** : brouillon → actif → retiré.
- **Règles** :
  - RG02 : base légale obligatoire.
  - RG03 : une donnée sensible ou la case « AIPD requise » exige une AIPD validée pour activer le traitement.
  - RG04 : finalité et conservation obligatoires pour activer.
  - RG05 : un transfert hors zone exige une garantie.
  - RG13 : la prochaine revue est fixée à l'activation plus P06 mois.
- **Critère d'acceptation** : étant donné un traitement avec la catégorie « santé », quand on l'active sans AIPD validée, alors c'est refusé.

### F04 — Analyse d'impact
- **Déroulement** :
  1. Le DPO, ou le propriétaire du traitement, rédige la nécessité et la proportionnalité, les risques, les mesures et le risque résiduel.
  2. Il soumet l'analyse.
  3. Un DPO autre que l'auteur la valide ou la renvoie avec un motif (RG12).
- **Règle RG12** : un risque résiduel élevé impose de cocher « consultation préalable de l'autorité » avant la validation.
- **Une analyse par traitement** : elle est révisable. Une nouvelle version repasse en brouillon.

### F05–F08 — Demandes des personnes
- **Enregistrement** :
  - Type : accès, rectification, effacement, limitation, portabilité, opposition, retrait du consentement.
  - Champs : nom du demandeur, moyen de contact, canal, date de réception, description.
  - L'échéance vaut la réception plus P03 jours (RG06).
- **Instruction** :
  - Vérifier l'identité : par qui, quand, par quel moyen (RG07).
  - Confier la demande à une personne qui a le droit `privacy.handle`.
  - Prolonger une seule fois, de P04 jours au plus, avec un motif communiqué au demandeur.
  - Rechercher les données (F07) : les modules déclarés (Contacts, utilisateurs, et d'autres par extension) renvoient les fiches correspondant à l'e-mail, au téléphone ou au nom.
- **Issue** :
  - Répondre : réponse obligatoire ; identité vérifiée sauf pour une opposition ou un retrait de consentement.
  - Refuser : le motif est obligatoire (RG08).
  - La demande passe ensuite à « close ».
- **Critère d'acceptation** : étant donné une demande d'accès dont l'identité n'est pas vérifiée, quand on y répond, alors c'est refusé.

### F09–F10 — Violations
- **Signalement** : tout salarié avec `privacy.declare` signale une violation. Le DPO reçoit N04.
- **Évaluation (DPO)** :
  - nature : confidentialité, intégrité, disponibilité ;
  - catégories de données touchées, nombre approximatif de personnes ;
  - conséquences et mesures prises ;
  - niveau de risque : aucun, risque, risque élevé.
- **Échéance** : la date de découverte plus P05 heures (RG10).
- **Règles (RG11)** :
  - risque ≥ « risque » ⇒ notification à l'autorité (date et référence) avant la clôture ; une notification après l'échéance exige un motif de retard ;
  - risque élevé ⇒ communication aux personnes, ou motif d'exemption (art. 34 §3).
- **Critère d'acceptation** : étant donné une violation à risque, quand on la clôt sans notification, alors c'est refusé.

### F11 — Rappels
La commande `privacy_daily` envoie au plus un message par jour et par objet :
- demandes à échéance dans P07 jours (N02), puis en retard (N03) ;
- violations ouvertes dont l'échéance tombe dans moins de 24 h ou est dépassée (N05) ;
- traitements dont la revue est échue (N06).

### F12 — Effacement
Les demandes closes depuis plus de P09 mois perdent le nom, le contact et la description du demandeur. Le numéro, le type, les dates et l'issue restent pour la preuve.

## Règles de gestion
| Code | Règle | Paramètre |
|------|-------|-----------|
| RG01 | Numéros uniques sans trou | P01, P02 |
| RG02 | Base légale obligatoire | — |
| RG03 | Donnée sensible ou AIPD requise ⇒ AIPD validée pour activer | — |
| RG04 | Finalité et conservation obligatoires pour activer | — |
| RG05 | Transfert hors zone ⇒ garantie | — |
| RG06 | Échéance = réception + P03 ; une prolongation ≤ P04, motivée | P03, P04 |
| RG07 | Identité vérifiée avant réponse (sauf opposition, retrait du consentement) | — |
| RG08 | Refus motivé | — |
| RG09 | Personne chargée = membre avec `privacy.handle` | — |
| RG10 | Échéance de notification = découverte + P05 heures | P05 |
| RG11 | Clôture d'une violation : notifications faites ou justifiées | — |
| RG12 | AIPD validée par un autre que l'auteur ; risque résiduel élevé ⇒ consultation préalable | — |
| RG13 | Revue du traitement tous les P06 mois | P06 |
| RG14 | Données du demandeur masquées hors DPO et personne chargée, effacées après P09 | P09 |

## Notifications
| Code | Événement | Destinataires |
|------|-----------|---------------|
| N01 | `privacy.request_assigned` | Personne chargée |
| N02 | `privacy.request_due_soon` | Personne chargée, ou les DPO |
| N03 | `privacy.request_overdue` | Personne chargée et DPO |
| N04 | `privacy.breach_declared` | DPO |
| N05 | `privacy.breach_deadline` | DPO |
| N06 | `privacy.review_due` | Propriétaire du traitement, ou les DPO |
| N07 | `privacy.dpia_submitted` | DPO |

## Rapports
| Code | Rapport |
|------|---------|
| R01 | Registre : traitements actifs, par base légale, avec données sensibles, avec transferts, revues échues, AIPD manquantes |
| R02 | Demandes : par type et par issue, ouvertes, en retard, taux de réponse dans le délai, délai moyen |
| R03 | Violations : nombre, par risque, notifiées, taux de notification dans le délai |

## Droits par défaut
| Action | Salarié | Propriétaire du traitement | Personne chargée | DPO | Direction |
|--------|---------|---------------------------|------------------|-----|-----------|
| Signaler une violation (`declare`) | ✓ | ✓ | ✓ | ✓ | — |
| Lire le registre (`view`) | — | ✓ | ✓ | ✓ | ✓ |
| Rédiger l'AIPD de son traitement | — | ✓ | — | ✓ | — |
| Traiter les demandes confiées (`handle`) | — | — | ✓ | ✓ | — |
| Tout gérer (`manage`) | — | — | — | ✓ | — |
| Rapports (`report`) | — | — | — | ✓ | ✓ |
