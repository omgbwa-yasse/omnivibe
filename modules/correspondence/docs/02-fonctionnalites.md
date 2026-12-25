# 116 Correspondances — Étape 2 : spécification fonctionnelle détaillée

Statut : **rédigé a posteriori** (29/11/2026), à partir du code livré, de `03-configuration.md` et de `07-tracabilite.md`.

## 2.1 Arbre des fonctionnalités

```
Correspondances
├── F01 Enregistrer un courrier entrant             A01
├── F02 Enregistrer un courrier sortant             A02
├── F03 Imputer, réimputer                          A03, A04
├── F04 Fixer l'échéance                            A05
├── F05 Traiter : prendre en charge, répondre       A06, A07
├── F06 Clôturer, classer sans suite                A08, A09
├── F07 Corriger un courrier                        A10
├── F08 Registre et suivi des retards               A11
├── F09 Fiche et historique                         A12
└── F10 Confidentialité                             A11, A12
```

## 2.2 Grille des fonctionnalités standard

| Fonction standard | Retenue | Remarque |
|-------------------|---------|----------|
| Créer, modifier, consulter | Oui | F01, F02, F07, F09 |
| Supprimer | Non | Un numéro d'ordre attribué ne disparaît jamais ; classer sans suite |
| Numérotation | Oui | P01, P02, séquences sans trou par entité et par an |
| Échéances | Oui | P03, F04 |
| Pièces jointes | Add-on | « Documents numériques » (requiert 14 Archivage configuré) |
| Tâches de traitement | Add-on | « Tâches de traitement » (module 12) |
| Parapheur, circuit de validation | Non (MVP) | Module 16 Workflows |
| Accusé de réception, relances | Non (MVP) | Add-ons, attendent 121 et 5 |

## 2.3 Fiches détaillées

### F01 — Enregistrer un courrier entrant
- **Acteur** : `correspondence.add_mail`.
- **Saisie** : expéditeur (contact actif), objet, date du courrier, date de réception, canal (poste, courriel, main propre, coursier), priorité (normale, urgente), référence de l'expéditeur, résumé, confidentiel.
- **Résultat** : numéro selon P01 (`IN-{YYYY}-{SEQ:5}`), état « enregistré », échéance = réception + P03 jours si non saisie. Événement `mail.registered`.

### F02 — Enregistrer un courrier sortant
- Même saisie, destinataire au lieu d'expéditeur ; numéro selon P02. Un sortant n'est pas imputé et n'a pas de cycle de traitement.

### F03 — Imputer, réimputer
- **Acteur** : `correspondence.assign_mail`.
- Imputation à une unité destinataire, avec instruction ; état « imputé ». Réimputation possible tant que le courrier n'est pas répondu, clôturé ou classé. Événement `mail.assigned`.

### F04 — Fixer l'échéance
- **Acteur** : `assign_mail`. Date postérieure ou égale à la réception.

### F05 — Traiter
- **Acteur** : `correspondence.process_mail`, dans le périmètre de son unité.
- Prendre en charge → « en cours » (`mail.started`). Répondre → crée le courrier sortant lié, rattaché à l'unité qui l'a rédigé ; l'entrant passe à « répondu » (`mail.registered` puis `mail.answered`).

### F06 — Clôturer, classer sans suite
- Clôturer (`close_mail`) : « clôturé », `mail.closed`.
- Classer sans suite (`dismiss_mail`) : motif obligatoire, `mail.dismissed`.

### F07 — Corriger
- **Acteur** : `change_mail`. L'état ne se modifie jamais par correction ; un contact archivé est refusé. `mail.updated`.

### F08 — Registre et suivi
- Vues « en cours » et « en retard » (échéance dépassée), filtres sens, état, unité, période, recherche ; pagination.
- Un poste limité à son unité ne voit que les courriers imputés à son unité ou rédigés par elle.

### F09 — Fiche et historique
- Actions proposées selon `allowed_actions` ; historique complet de chaque action.

### F10 — Confidentialité
- Objet et résumé d'un courrier confidentiel masqués sans `view_confidential_mail`.

## 2.4 Règles de gestion

| Code | Règle |
|------|-------|
| RG01 | Numéro attribué à l'enregistrement, sans trou, remis à zéro chaque année, par entité et par sens. |
| RG02 | Le format de numérotation est verrouillé dès le premier courrier de l'année. |
| RG03 | Échéance automatique = réception + P03 jours (0 = aucune). |
| RG04 | Seul un entrant s'impute ; une imputation vise une unité de l'entité. |
| RG05 | Le classement sans suite exige un motif. |
| RG06 | L'état ne change que par les actions du cycle (jamais par `PATCH`). |
| RG07 | Expéditeur ou destinataire : un contact actif. |
| RG08 | Objet et résumé confidentiels masqués sans droit. |

## 2.5 Notifications

Aucune au MVP. Les événements du bus (`mail.assigned`, `mail.answered`…) seront consommés par le module 5.

## 2.6 Rapports et indicateurs

Compteurs de l'accueil : courriers en cours, en retard. Pas d'autre rapport au MVP.

## 2.7 Droits par défaut

| Poste (démonstration) | Droits |
|-----------------------|--------|
| Secrétaire général | Tous sauf `process_mail`, dont `admin` et `view_confidential_mail` |
| Agent du courrier | `view_mail`, `add_mail`, `change_mail` |
| Chefs de service (technique, état civil) | `view_mail`, `process_mail`, `close_mail` — périmètre unité ; `add_mail` sur l'entité (pour enregistrer leurs réponses) |
| Maire | `view_mail`, `view_confidential_mail` |
