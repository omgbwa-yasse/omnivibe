# 142 CRM — Référentiel métier, normes et sous-domaines

## 1b.1 Normes et référentiels

| Norme / format | Élément | Couverture | Champ, fonction ou exclusion |
|----------------|---------|------------|------------------------------|
| ISO 3166-1 alpha-2 | Code pays | Oui | `Lead.country`, `Territory.countries` |
| ISO 4217 | Devise | Oui | `Lead.currency`, `Opportunity.currency` |
| RGPD art. 6 et 7, loi camerounaise n° 2024/017 sur les données personnelles | Consentement à la prospection | Oui | `Lead.consent`, case du formulaire de capture (`CaptureForm.ask_consent`) |
| RGPD art. 17 | Effacement | Délégué | Les personnes converties sont des contacts du module 9, qui porte l'anonymisation et la fusion |
| UTM (convention Google Analytics) | `utm_campaign` | Oui | Repris dans `campaign_ref` par le formulaire de capture |
| vCard (RFC 6350) | Import et export de contacts | Délégué | Module 9 |

Le CRM n'a pas de norme de description propre. Le reste du vocabulaire suit l'usage du marché : piste, opportunité, pipeline, étape, probabilité, montant pondéré.

## 1b.2 Logiciels de référence

| Fonctionnalité | monday CRM |   CRM | HubSpot | Décision Omni |
|----------------|-----------|----------|---------|---------------|
| Pipelines multiples et étapes paramétrables | Oui | Oui | Oui | Retenue |
| Kanban glisser-déposer | Oui | Oui | Oui | Retenue (`/crm/pipeline`) |
| Probabilité par étape, montant pondéré | Oui | Oui | Oui | Retenue (RG09, RG11) |
| Champs obligatoires pour quitter une étape | Non | Non | Oui | Retenue, améliorée : liste par étape (RG12) |
| Attribution tour à tour, pondérée, par territoire | Oui | Oui (équipes) | Oui | Retenue (RG04), avec un plafond de pistes ouvertes par commercial |
| Doublons et fusion | Oui | Oui | Oui | Retenue (RG05, RG06) |
| Compte par domaine email | Oui | Non | Oui | Retenue (RG08), domaines publics exclus (P12) |
| Notation des pistes | IA | Prédictive | Oui | Règles explicites, que l'IA (140) peut compléter |
| Séquences de relance | Oui | Non (Marketing) | Oui | Retenue (activités planifiées) |
| Formulaires web | Oui | Oui | Oui | Retenue avec protections (RG19) |
| Affaires bloquées | IA | Non | Oui | Retenue (RG20, tâche quotidienne) |
| Objectifs commerciaux | Oui | Non | Oui | Retenue (R05) |
| Devis à partir de l'affaire | Oui | Oui | Oui | Retenue, devis du module 17 (RG14) |
| Appels et enregistrements | Oui | Add-on | Oui | Écartée en v0.1 |

## 1b.3 Glossaire

| Terme | Définition | Nom technique |
|-------|-----------|---------------|
| Piste | Demande ou contact pas encore qualifié | `Lead` |
| Qualifier | Confirmer un besoin, un budget et un interlocuteur | transition `qualify` |
| Convertir | Transformer la piste en compte, contact et opportunité | transition `convert` |
| Compte | Organisation cliente ou prospect (contact de type organisation) | `omni_contacts.Contact` (kind = company) |
| Opportunité (affaire) | Vente en cours avec un montant et une étape | `Opportunity` |
| Pipeline | Suite ordonnée d'étapes | `Pipeline` |
| Étape | Position dans le pipeline, avec une probabilité | `Stage` |
| Montant pondéré | Montant × probabilité | `weighted_amount` |
| Affaire bloquée | Affaire restée trop longtemps dans la même étape | `is_stalled` |
| Séquence | Cadence de relances | `Sequence`, `SequenceStep`, `Enrollment` |
| Territoire | Zone géographique servie par une équipe | `Territory` |
| Formulaire de capture | Formulaire web qui crée une piste | `CaptureForm` |

## 1b.4 Liste de profondeur

| # | Dimension | Couverture |
|---|-----------|------------|
| D01 | Référentiels | SD02 : origines, motifs de perte, types d'activité, règles de notation, pipelines et étapes |
| D02 | Types configurables | `ActivityType` (délai par défaut), `Stage` (probabilité, délai de blocage, champs requis) |
| D03 | Métadonnées | Exclu : les champs personnalisés passent par Omni Studio (81) |
| D04 | Entrée | Saisie, API, formulaire public, interface `create_lead` (24, 73), import générique (module 13) |
| D05 | Vie | Notation, attribution, qualification, étapes, activités |
| D06 | Physique | Sans objet |
| D07 | Numérique | Pièces jointes et notes via le fil de discussion générique (historique) |
| D08 | Mouvements | Historique des étapes (`StageChange`), réattribution |
| D09 | Opérations de masse | Actions groupées des écrans génériques |
| D10 | Sortie | Conversion, disqualification, gagné ou perdu, réouverture, archivage |
| D11 | Conformité | Consentement, protections du formulaire public, minimisation des données reçues (500 caractères par champ) |
| D12 | Organisation | Cloisonnement par entité, équipes, territoires |
| D13 | Collaboration | Activités assignées, fil de discussion de chaque fiche |
| D14 | Interopérabilité | API REST, endpoint de capture JSON ou formulaire, extrait HTML à intégrer |
| D15 | Publication | Formulaire public |
| D16 | Recherche et IA | Recherche `?q=` ; 140 Passerelle IA lit et agit sur toutes les ressources |
| D17 | Pilotage | Tableau de bord, entonnoir, prévisions, objectifs, taux de transformation |
| D18 | Exploitation | `defaults.py` idempotent, tâche `crm_daily` |

## 1b.5 Sous-domaines

| SD | Sous-domaine | Objets | Fonctions |
|----|--------------|--------|-----------|
| SD01 | Organisation commerciale | Territory, SalesTeam, TeamMember, SalesTarget | Équipes, territoires, poids, plafonds, objectifs |
| SD02 | Référentiels | LeadSource, LostReason, ActivityType, ScoringRule | Listes livrées par défaut |
| SD03 | Pipelines | Pipeline, Stage | Étapes ordonnées, probabilité, blocage, champs requis |
| SD04 | Pistes | Lead, DuplicateCandidate, AccountDomain | Notation, attribution, doublons, fusion, conversion |
| SD05 | Opportunités | Opportunity, OpportunityLine, StageChange | Kanban, pondération, gagné ou perdu, devis |
| SD06 | Activités | Activity | Appels, rendez-vous, relances, retards |
| SD07 | Séquences | Sequence, SequenceStep, Enrollment | Cadences de relance |
| SD08 | Capture | CaptureForm, FormSubmission | Formulaire public, protections |

## 1b.6 Test de profondeur

- [x] Chaque dimension D01–D18 est couverte ou exclue avec sa raison.
- [x] Chaque sous-domaine a un référentiel ou un paramètre, un cycle de vie complet, un rapport et une API.
- [x] Le module compte 22 classes : dans la fourchette attendue pour un module transversal.
