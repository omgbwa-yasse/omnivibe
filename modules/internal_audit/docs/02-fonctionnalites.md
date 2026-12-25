# 118 Audit interne — Fonctionnalités

## Arbre
| Code | Fonctionnalité | Priorité |
|------|----------------|----------|
| F01 | Référentiels : types d'audit (préfixe, norme, programme type), univers d'audit | Doit — MVP |
| F02 | Plan annuel : création, rattachement des missions, approbation | Doit — MVP |
| F03 | Créer une mission (dans le plan ou hors plan) | Doit — MVP |
| F04 | Composer l'équipe, contrôler l'indépendance | Doit — MVP |
| F05 | Lancer la mission : le programme type est copié | Doit — MVP |
| F06 | Programme de travail : ajouter des contrôles, noter le résultat | Doit — MVP |
| F07 | Constats | Doit — MVP |
| F08 | Rapport provisoire, réponses de l'audité, rapport définitif | Doit — MVP |
| F09 | Clôture et annulation | Doit — MVP |
| F10 | Journal de mission | Doit — MVP |
| F11 | Plans d'action : réalisation par le porteur, vérification par l'auditeur | Doit — MVP |
| F12 | Rappels quotidiens (actions, réponses en retard) | Doit — MVP |
| F13 | Non-conformité Qualité depuis un constat | Devrait — MVP si le module 38 est activé |
| F14 | Rapports R01–R04 et indicateurs | Doit — MVP |

## Grille standard (objet Audit ; les autres objets suivent la même logique)
| # | Décision |
|---|----------|
| S01 Création | Oui. Type, titre et responsable de mission obligatoires ; unité et audité repris du domaine auditable |
| S02 Modification | Oui. Champs de cadrage modifiables jusqu'au rapport provisoire ; opinion et conclusion en rapport provisoire |
| S03 Duplication | Non : le programme type joue ce rôle |
| S04 Archivage | Les missions closes restent consultables ; les référentiels s'archivent |
| S05 Suppression | Interdite : annulation motivée |
| S06 Numérotation | `{TYPE}-{YYYY}-{SEQ:3}` (P01), sans trou, remise à zéro annuelle |
| S07 Vues de liste | Filtres par statut, plan et « mes missions » |
| S09 Recherche | Numéro et titre (module 122) |
| S12 Export | API JSON ; PDF via le module 121 (hors MVP) |
| S13 Pièces jointes | Add-on `audit_documents` |
| S14 Discussion | Journal (F10) |
| S15 Historique | Journal du noyau sur chaque écriture |
| S17 Notifications | N01–N07 |
| S21 Validation | Rapport définitif émis par le responsable de l'audit seulement |
| S22 Multi-entité | Cloisonnement par entité et par unité |
| S25 Rapports | R01–R04 |
| S26 Tâches planifiées | `internal_audit_daily` |
| S27 API et événements | Oui |
| S29 Données personnelles | Aucune donnée sensible hors noms des personnes ; documents de travail réservés à l'équipe |
| S32 Type configurable | `AuditType` |
| S37 Garde-fou | Référentiels utilisés : archivage seulement ; missions jamais supprimées |

## Fiches

### F02 — Plan annuel
- **Acteur** : responsable de l'audit (`internal_audit.manage`).
- **Déroulement** :
  1. Il crée le plan de l'année (un seul par année et par entité).
  2. Il y rattache des missions.
  3. Il approuve le plan, ce qui enregistre qui l'a approuvé et quand.
- **Règles** :
  - RG10 : une mission ne se rattache qu'à un plan de son entité.
  - Le plan approuvé reste modifiable ; chaque ajout est inscrit au journal de la mission.
- **Critère d'acceptation** : étant donné un plan en brouillon, quand le responsable l'approuve, alors son statut devient « approuvé » et on connaît son approbateur.

### F03 / F04 — Créer une mission, composer l'équipe
- **Acteur** : responsable de l'audit.
- **Déroulement** :
  1. Il choisit le type, le domaine (facultatif), l'unité auditée, l'audité, le responsable de mission et l'équipe.
  2. Il précise les dates prévues, les objectifs, le périmètre et les critères.
- **Règles** :
  - RG01 : numéro attribué à la création.
  - RG02 (indépendance) : si P02 est activé, aucun membre de l'équipe ne doit avoir de poste actif dans l'unité auditée.
  - RG03 : l'audité ne peut pas faire partie de l'équipe.
  - RG04 : la date de fin prévue suit la date de début.
- **Notification** : N01 à l'audité et à l'équipe.
- **Critères d'acceptation** :
  - Étant donné un auditeur rattaché à l'unité Achats, quand on le met dans l'équipe d'un audit des Achats, alors le système refuse avec le motif « indépendance ».
  - Étant donné l'audité, quand on l'ajoute à l'équipe, alors c'est refusé.

### F05 — Lancer la mission
- **Acteurs** : responsable de mission, équipe, responsable de l'audit.
- **Déroulement** : la mission passe de « planifiée » à « terrain ». Le programme type du type d'audit est copié en points de contrôle « à faire ».
- **Critère d'acceptation** : un type avec 3 questions types donne 3 points de contrôle au lancement.

### F06 — Programme de travail
- **Acteur** : équipe, pendant le terrain.
- **Résultats possibles** : conforme, non conforme, observation, sans objet.
- **Règles** :
  - RG05 : le rapport provisoire exige qu'aucun point ne reste « à faire ».
  - Les notes et les résultats ne sont visibles que de l'équipe, du responsable de l'audit et de l'administrateur.

### F07 — Constats
- **Acteur** : équipe, pendant le terrain ou le rapport provisoire.
- **Champs** :
  - titre, condition (ce qui a été constaté), critère (la règle), cause, effet ;
  - gravité : majeur, mineur, observation, piste d'amélioration ;
  - recommandation, point de contrôle d'origine (facultatif).
- **Règles** :
  - RG06 : référence F1, F2… dans la mission.
  - Une recommandation est obligatoire pour un constat majeur ou mineur.

### F08 — Rapport provisoire, réponses, rapport définitif
- **Rapport provisoire** :
  - Le responsable de mission le produit après avoir saisi l'opinion.
  - L'échéance des réponses est fixée à aujourd'hui plus P05 jours.
  - L'audité reçoit N02.
- **Réponse de l'audité** :
  - Pour chaque constat, il répond qu'il est d'accord et propose des actions (porteur, échéance).
  - S'il n'est pas d'accord, il accepte le risque et doit motiver sa réponse.
- **Rapport définitif** :
  - Le responsable de l'audit l'émet (N03).
  - Le domaine auditable reçoit la date du dernier audit.
- **Règles** :
  - RG07 : si P03 est activé, chaque constat majeur ou mineur doit avoir une réponse avant l'émission.
  - RG08 : un constat accepté doit avoir au moins une action.
- **Critère d'acceptation** : étant donné un constat majeur sans réponse, quand on émet le rapport, alors le système refuse et cite le constat.

### F09 — Clôture et annulation
- **Clôture** :
  - Responsable de l'audit, sur une mission « émise ».
  - RG09 : toutes les actions doivent être vérifiées. Si P06 est désactivé, réalisées suffit.
- **Annulation** : d'une mission planifiée ou en terrain, avec un motif.

### F11 — Plans d'action
- **Réalisation** : le porteur déclare l'action réalisée avec une preuve (texte), ce qui envoie N05 au responsable de mission.
- **Vérification** : l'auditeur vérifie.
  - S'il accepte, l'action est vérifiée.
  - S'il refuse, l'action est rouverte avec un motif.
- **Si P06 est désactivé** : une action réalisée compte comme vérifiée pour la clôture.

### F12 — Rappels
- **Chaque jour**, la commande `internal_audit_daily` envoie :
  - les rappels P04 jours avant l'échéance d'une action (N04) ;
  - l'alerte « action en retard » (N06) ;
  - l'alerte « réponses en retard » sur les rapports provisoires (N07).
- **Fréquence** : chaque élément est signalé au plus une fois par jour.

### F13 — Non-conformité Qualité
- **Qui et quand** : l'équipe, sur un constat majeur ou mineur, une fois le rapport provisoire produit.
- **Appel** : `create_nonconformity(source="audit", source_ref="internal_audit.finding:<id>")`.
- **Correspondance de gravité** : majeur → majeur, mineur → mineur.
- **Résultat** : le numéro de la non-conformité est conservé sur le constat.
- **Règles** :
  - Une seule non-conformité par constat.
  - Le module 38 doit être activé.
  - L'auditeur doit pouvoir déclarer des non-conformités.

## Règles de gestion
| Code | Règle | Paramètre |
|------|-------|-----------|
| RG01 | Numéro unique, sans trou | P01 |
| RG02 | Indépendance de l'équipe vis-à-vis de l'unité auditée | P02 |
| RG03 | L'audité n'est pas dans l'équipe | — |
| RG04 | Fin prévue ≥ début prévu | — |
| RG05 | Pas de rapport provisoire avec des points « à faire » | — |
| RG06 | Constats numérotés F1, F2… ; recommandation obligatoire si majeur ou mineur | — |
| RG07 | Réponses obligatoires avant émission | P03 |
| RG08 | Constat accepté ⇒ au moins une action | — |
| RG09 | Clôture après vérification des actions | P06 |
| RG10 | Plan unique par année ; mission dans un plan de la même entité | — |
| RG11 | Documents de travail (programme, notes) réservés à l'équipe, au responsable et à l'administrateur | — |
| RG12 | Délai de réponse = rapport provisoire + P05 jours | P05 |

## Notifications
| Code | Événement | Destinataires |
|------|-----------|---------------|
| N01 | `internal_audit.audit_planned` | Audité, équipe |
| N02 | `internal_audit.report_drafted` | Audité |
| N03 | `internal_audit.report_issued` | Audité, porteurs d'actions |
| N04 | `internal_audit.action_reminder` | Porteur |
| N05 | `internal_audit.action_implemented` | Responsable de mission |
| N06 | `internal_audit.action_overdue` | Porteur, responsable de mission |
| N07 | `internal_audit.response_overdue` | Audité, responsable de mission |

## Rapports
| Code | Rapport | Droit |
|------|---------|-------|
| R01 | Avancement du plan de l'année : missions par statut, taux de réalisation | `internal_audit.report` |
| R02 | Constats par gravité et par domaine sur une période (date d'émission) | `internal_audit.report` |
| R03 | Actions : ouvertes, en retard, réalisées, vérifiées ; taux de réalisation à l'heure | `internal_audit.report` |
| R04 | Couverture de l'univers : prochain audit dû par domaine, domaines en retard, tri par risque | `internal_audit.report` |

## Droits par défaut
| Action | Audité / porteur | Auditeur | Responsable de l'audit | Direction / comité | Administrateur |
|--------|------------------|----------|------------------------|--------------------|----------------|
| Voir ses missions (audité, porteur) | ✓ | ✓ | ✓ | ✓ | ✓ |
| Voir les rapports émis (`view`) | — | — | ✓ | ✓ | ✓ |
| Programme, constats (`audit` + équipe) | — | ✓ | ✓ | — | ✓ |
| Plan, missions, émission, clôture (`manage`) | — | — | ✓ | — | ✓ |
| Répondre, réaliser ses actions | ✓ | — | — | — | — |
| Rapports (`report`) | — | — | ✓ | ✓ | ✓ |
