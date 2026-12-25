# 34 Recrutement — Étape 3 : spécification de la configuration

Statut : **validé** (22/12/2026, « finalise tout »). Suit `02-fonctionnalites.md`.

## 3.1 Paramètres du module

Portée : entité (cascade du noyau : entité → organisation → défaut). Modifiable par `recruitment.admin`.

| Code | Clé | Libellé | Type | Défaut | Validation | Effet | Verrouillé | Section |
|------|-----|---------|------|--------|------------|-------|------------|---------|
| P01a | `numbering.requisition_pattern` | Format du n° de demande | Gabarit | `DR-{YYYY}-{SEQ:4}` | Contient `{SEQ}` | F01 | Non | Numérotation |
| P01b | `numbering.opening_pattern` | Format du n° d'offre | Gabarit | `OF-{YYYY}-{SEQ:4}` | Contient `{SEQ}` | F02 | Non | Numérotation |
| P02 | `requisition.direction_threshold` | Salaire indicatif au-delà duquel la direction approuve (0 = toujours) | Décimal | 0 | ≥ 0 | RG01 | Non | Demandes |
| P03 | `opening.without_requisition` | Offre sans demande autorisée | Booléen | Non | — | F02 | Non | Offres |
| P04 | `retention.months` | Conservation des candidats inactifs (mois) | Entier | 24 | 6–120 | RG05, D4 | Non | Données personnelles |
| P05 | `evaluation.blind` | Avis du jury masqués avant sa propre évaluation | Booléen | Oui | — | RG09, D2 | Non | Évaluations |
| P06a | `documents.extensions` | Extensions autorisées | Texte | `pdf,doc,docx,jpg,png` | Liste séparée par des virgules | RG13 | Non | Pièces |
| P06b | `documents.max_mb` | Taille max d'une pièce (Mo) | Entier | 5 | 1–50 | RG13 | Non | Pièces |
| P07 | `internal.inform_manager` | Informer le manager d'un candidat interne à l'étape entretien | Booléen | Oui | — | D5, N03 | Non | Candidatures internes |
| P08 | `applications.after_deadline` | Le chargé peut saisir une candidature après la date limite | Booléen | Oui | — | RG14 | Non | Candidatures |
| P09 | `applications.stale_days` | Alerte candidature sans mouvement (jours, 0 = aucune) | Entier | 10 | 0–90 | S16 | Non | Candidatures |
| P10 | `closing.message_required` | Message obligatoire à la clôture | Booléen | Oui | — | RG08 | Non | Messages |
| P11 | `export.include_evaluations` | Inclure les évaluations dans l'export candidat | Booléen | Non | — | F21 | Non | Données personnelles |
| P12 | `internal.notify_employees` | Notifier les salariés des offres internes | Booléen | Non | — | N02 | Non | Candidatures internes |
| P13 | `offer.response_days` | Délai de réponse par défaut d'une proposition (jours) | Entier | 7 | 1–60 | F14 | Non | Propositions |
| P14 | `templates.reviewed` | Modèles de messages et lettre d'offre relus | Booléen | Non | — | C05 | Non | Messages |

## 3.2 Données de référence

| Liste | Valeurs livrées | Champs | Règles |
|-------|-----------------|--------|--------|
| Motifs de demande | Création de poste, Remplacement, Renfort, Saisonnier | Code, nom, remplacement (oui/non), ordre, actif | Archivable si utilisée |
| Sources | Site carrière, Cooptation, Candidature spontanée, FNE, Réseau social, Cabinet, École, Interne, Transfert | Code, nom, coût unitaire indicatif, actif | idem |
| Motifs de refus | Profil non adapté, Expérience insuffisante, Prétentions salariales, Poste pourvu, Désistement du candidat, Injoignable | Code, nom, côté (entreprise / candidat) | idem |
| Modèles de pipeline | Standard (6 étapes) | Code, nom ; étapes : nom, rôle, ordre | Un rôle `offer` et un `hired` exactement |
| Grilles d'évaluation | Standard (5 critères : compétences techniques, expérience, communication, motivation, adéquation au poste) | Code, nom ; critères : libellé, description, poids 1–5 | Grille utilisée : critères figés |
| Modèles de messages | ACK, REJECT_SCREEN, REJECT_INTERVIEW, INVITE, OFFER | Code, nom, objet, corps, variables | Système non supprimable |
| Viviers | Vivier général | Code, nom, description | — |

Livrées par `defaults.install(entity)` (idempotent, T11), appelé par l'écran de configuration et la commande `recruitment_defaults`.

## 3.3 Séquences

| Séquence | Gabarit | Remise à zéro | Portée | Sans trou |
|----------|---------|---------------|--------|-----------|
| `recruitment_requisition` | P01a | Annuelle | Entité | Non |
| `recruitment_opening` | P01b | Annuelle | Entité | Non |

Aperçu du prochain numéro dans l'écran de configuration.

## 3.4 Modèles de messages et documents

Variables : `{{candidate.first_name}}`, `{{candidate.last_name}}`, `{{opening.title}}`, `{{opening.number}}`, `{{entity.name}}`, `{{interview.date}}`, `{{interview.place}}`, `{{offer.salary}}`, `{{offer.start_on}}`, `{{offer.respond_by}}`. Lettre d'offre : PDF généré (`modules.documents.pdf`).

## 3.5 Postes par défaut

| Poste | Droits |
|-------|--------|
| Chargé de recrutement (`recruiter`) | view, request, manage, evaluate, hire, report, approve_requisition (validation RH) |
| Direction (`recruitment_director`) | view, approve_requisition, approve_offer, report |
| Administrateur recrutement (`recruitment_admin`) | view, manage_reference, admin |
| Manager (`line_manager`, portée unité) | request, evaluate |
| Salarié | aucun droit requis pour postuler en interne ou coopter |

Le jury n'a pas de droit propre : être désigné jury d'une offre ou d'un entretien suffit pour voir et évaluer ces candidatures.

## 3.6 Contrôles « module configuré »

| # | Contrôle | Bloquant | Message |
|---|----------|----------|---------|
| C01 | Un modèle de pipeline actif et valide | Oui | « Installez les valeurs par défaut ou créez un pipeline. » |
| C02 | Gabarits de numérotation valides | Oui | « Le format du numéro doit contenir {SEQ}. » |
| C03 | Une personne détient `recruitment.manage` | Oui | « Donnez le poste de chargé de recrutement à quelqu'un. » |
| C04 | Un approbateur des propositions (`approve_offer`) | Non | « Personne ne peut approuver une proposition au-delà du salaire indicatif. » |
| C05 | Modèles relus (P14) | Non | « Relisez les modèles de messages. » |
| C06 | Au moins une source active | Non | « Créez au moins une source. » |

## 3.7 Assistant

Écran Configuration : 1) contrôles, 2) bouton « Installer les valeurs par défaut », 3) paramètres par section, 4) listes, 5) modèles (relus → P14). Reprise sans perte.

## 3.8 Add-ons

`recruitment_careers` (page carrière publique, JSON schema.org), `recruitment_ai` (extraction de CV), `recruitment_boards` (multidiffusion, HR Open) : hors MVP, chacun ajoutera ses paramètres dans la section « Add-ons ».

## 3.9 Transport et traçabilité

Toute modification de paramètre passe par `set_setting` (audit). Export YAML de la configuration : noyau.

## 3.10 Écarts entre la spécification et la version 0.1.0

| Élément | Écart | Suite |
|---------|-------|-------|
| F17 Messages | Enregistrés « à envoyer » ; l'envoi effectif par e-mail dépend du module 5 | Brancher la distribution quand 5 exposera un envoi d'e-mail |
| F15 Candidat interne | Pas de mouvement de carrière créé automatiquement : la candidature passe « embauché » et le gestionnaire RH est notifié | Appeler une future `hr.interface.propose_movement` |
| F18 Mentions @ | Commentaires enregistrés, sans notification des mentions | Version suivante |
| S08 Vues enregistrées | Filtres par URL seulement | Noyau |
| S20 Champs personnalisés | Non branchés sur Omni Studio | Version suivante |
| F21 Export | JSON (pas de PDF lisible) | Version suivante |
| P06 Pièces | Contrôle d'extension et de taille ; pas d'antivirus | Add-on antivirus des archives |
