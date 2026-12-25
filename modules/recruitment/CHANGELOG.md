# Changelog — recruitment

## 0.1.0 — 2026-12-22

- Première version : demandes avec validation RH et approbation de direction (RG01, RG02), offres et pipelines copiés, publication interne, candidats avec dédoublonnage, pièces, consentements, candidatures (saisie, cooptation, interne, import CSV), Kanban et actions groupées, refus motivé avec message, transfert, entretiens avec jury et iCalendar, grilles pondérées et évaluations à l'aveugle (D2), propositions avec approbation au-delà du salaire indicatif (D3), embauche par `hr.interface.hire_candidate` (D1), viviers, modèles de messages, anonymisation à 24 mois (D4), information du manager à l'entretien (D5), rapports R01–R06, configuration C01–C06.
- Module 31 : ajout de `interface.hire_candidate` ; l'abonné `on_recruitment_hired` ignore un salarié déjà créé (hr 0.1.1).
- Non livré : envoi effectif des e-mails (messages « à envoyer » tant que le module 5 ne les distribue pas), changement de poste automatique d'un candidat interne (notification seulement), page carrière, extraction IA de CV, multidiffusion (add-ons).
