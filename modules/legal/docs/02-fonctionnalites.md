# 117 Affaires juridiques — Fonctionnalités

## Arbre
| Code | Fonctionnalité | Priorité |
|------|----------------|----------|
| F01 | Types de dossier et juridictions | Doit |
| F02 | Ouvrir un dossier (contentieux, précontentieux, conseil, réglementaire) | Doit |
| F03 | Demander un conseil (tout salarié) et prise en charge | Doit |
| F04 | Parties et équipe | Doit |
| F05 | Audiences, résultat, renvoi | Doit |
| F06 | Délais de procédure et rappels | Doit |
| F07 | Frais | Doit |
| F08 | Risque, exposition et provision | Doit |
| F09 | Journal chronologique | Doit |
| F10 | Suspendre, clôturer (issue), réouvrir, annuler | Doit |
| F11 | Agenda (audiences et délais à venir) | Doit |
| F12 | Rapports et revue périodique | Devrait |

## Fiches

### F02 — Ouvrir un dossier
**Acteurs** : `legal.handle`. Champs : type (porte la nature et le préfixe), titre, description, unité concernée, responsable (juriste, soi-même par défaut), juridiction et référence (n° de rôle) pour un contentieux, rôle de l'entreprise (demandeur, défendeur, autre), montant réclamé, risque, provision, confidentiel. Numéro `{TYPE}-{YYYY}-{SEQ:4}` (P01). État « Ouvert ». **Critère** : quand une juriste ouvre un contentieux prud'homal, il porte le numéro LIT-2026-0001 et figure dans l'exposition.

### F03 — Demande de conseil
**Acteurs** : `legal.request` (tout salarié). Objet, question, unité, date de réponse souhaitée. Le dossier naît « Demandé », type de nature *conseil* (P02). Le demandeur voit sa demande, l'avis et l'issue, jamais les autres dossiers. N01 aux responsables juridiques. **Prise en charge** (`legal.manage`, ou `legal.handle` pour soi) : désigner le juriste → « Ouvert », N02 au juriste. **Clôture** : l'avis (texte) est obligatoire (RG07), N03 au demandeur.

### F04 — Parties et équipe
Ajouter une partie (contact du module 9) avec son rôle : partie adverse, avocat de l'entreprise, avocat adverse, huissier, expert, témoin, autre. Retirer une partie. Équipe : utilisateurs membres du dossier (accès aux dossiers confidentiels, RG02).

### F05 — Audiences
Ajouter une audience : date-heure, juridiction (défaut : celle du dossier), chambre/salle, nature (audience, mise en état, délibéré, expertise, médiation). **Tenir** : compte rendu obligatoire. **Renvoyer** : nouvelle date obligatoire, motif ; crée l'audience suivante liée (RG05). **Annuler** : motif. Rappel N04 la veille (P05) au responsable et à l'équipe.

### F06 — Délais
Titre, nature (appel, opposition, pourvoi, conclusions, paiement, autre), échéance, responsable. Rappels N05 à J-15, J-7, J-1 (P03) ; en retard : N06 quotidien au responsable du dossier et aux responsables juridiques. **Fait** (date) ou **Abandonné** (motif).

### F07 — Frais
Nature (honoraires, frais de justice, huissier, expert, condamnation, transaction, autre), montant, date, prestataire (contact), référence de facture, payé oui/non. Total par dossier ; rapport R03.

### F08 — Risque et provision
Risque : faible (*remote*), possible, probable. **RG04** : risque « probable » ⇒ provision > 0 (P06 ; désactivable). Toute modification du risque, de la provision ou du montant réclamé est journalisée avec l'ancienne valeur et émet `legal.provision_changed` (pour l'add-on comptable). Revue : date de prochaine revue = aujourd'hui + périodicité du type (P07 par défaut) ; N07 au responsable quand elle est atteinte.

### F09 — Journal
Notes datées (texte) ; chaque transition y ajoute une entrée automatique. Les notes « internes » sont cachées au demandeur d'un conseil.

### F10 — Fin de vie
**Suspendre** / **reprendre** (motif). **Clôturer** : issue (gagné, perdu, transaction, désistement, avis rendu, sans suite), montant de l'issue, résumé ; RG06 : pas d'audience planifiée à venir ni de délai ouvert (P04 : les délais ouverts peuvent être abandonnés automatiquement) ; la provision est remise à 0 (reprise) avec journal et événement. **Réouvrir** (`legal.manage`, motif). **Annuler** (dossier ouvert par erreur, motif).

### F11 — Agenda
Audiences et délais des 30 prochains jours (filtre), en retard en tête, pour les dossiers visibles.

### F12 — Rapports et revues
R01–R05 ; tâche quotidienne : rappels de délais, d'audiences et de revues.

## Règles
| Code | Règle | Paramètre |
|------|-------|-----------|
| RG01 | Numéro annuel sans trou, préfixe du type | P01 |
| RG02 | Dossier confidentiel : responsable, équipe et `legal.admin` seulement | — |
| RG03 | Visibilité : `view`/`manage` à l'entité ou à l'unité du dossier ; responsable, équipe ; demandeur pour sa demande | — |
| RG04 | Risque probable ⇒ provision > 0 | P06 |
| RG05 | Renvoi : nouvelle date postérieure, audience suivante liée | — |
| RG06 | Clôture : issue obligatoire, plus d'audience à venir ni de délai ouvert | P04 |
| RG07 | Conseil : l'avis est obligatoire pour clôturer | — |
| RG08 | Dossier clos ou annulé : lecture seule (sauf réouverture) | — |
| RG09 | Montants ≥ 0, en devise de l'entité | — |

## Notifications
| Code | Événement | Destinataires |
|------|-----------|---------------|
| N01 | legal.advice_requested | Responsables juridiques (`legal.manage`) |
| N02 | legal.matter_assigned | Juriste désigné |
| N03 | legal.matter_closed (conseil) | Demandeur |
| N04 | legal.hearing_reminder | Responsable et équipe |
| N05 | legal.deadline_reminder | Responsable du délai et du dossier |
| N06 | legal.deadline_overdue | Responsable, responsables juridiques |
| N07 | legal.review_due | Responsable du dossier |

## Rapports
| Code | Rapport | Mesure |
|------|---------|--------|
| R01 | Portefeuille | Dossiers ouverts par nature, état, risque, unité, responsable |
| R02 | Exposition et provisions | Montant réclamé et provisions des dossiers ouverts, par risque |
| R03 | Frais | Par nature, par prestataire, par dossier, sur la période |
| R04 | Agenda | Audiences et délais à venir, délais en retard |
| R05 | Issues | Dossiers clos par issue, taux de succès des contentieux, délai moyen de réponse aux conseils |

## Droits
| Action | Salarié | Juriste | Responsable juridique | Direction / finance |
|--------|---------|---------|-----------------------|---------------------|
| `legal.request` | ✓ | ✓ | ✓ | ✓ |
| `legal.handle` (créer, traiter ses dossiers) | — | ✓ | ✓ | — |
| `legal.view` (lire les dossiers non confidentiels) | — | ✓ | ✓ | ✓ |
| `legal.manage` (affecter, traiter tous les dossiers non confidentiels, réouvrir, référentiels) | — | — | ✓ | — |
| `legal.report` | — | — | ✓ | ✓ |
| `legal.admin` (dossiers confidentiels compris) | — | — | ✓ | — |
