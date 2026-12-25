# 142 CRM — Configuration

## 3.1 Paramètres

| Code | Clé | Défaut | Portée | Effet |
|------|-----|--------|--------|-------|
| P01 | `numbering.lead_pattern` | `PI-{YYYY}-{SEQ:5}` | Entité | Numéro des pistes (verrouillé après usage) |
| P02 | `numbering.opportunity_pattern` | `OP-{YYYY}-{SEQ:5}` | Entité | Numéro des opportunités |
| P03 | `assignment.auto` | oui | Organisation, entité | Attribution automatique (RG04) |
| P04 | `scoring.hot_threshold` | 60 | Organisation, entité | Seuil des pistes chaudes |
| P05 | `scoring.warm_threshold` | 30 | Organisation, entité | Seuil des pistes tièdes |
| P06 | `assignment.default_team` | vide | Entité | Équipe des pistes hors territoire |
| P07 | `opportunity.stalled_days` | 14 | Organisation, entité | Délai de blocage par défaut (0 = jamais) |
| P08 | `opportunity.lost_reason_required` | oui | Organisation, entité | Motif de perte obligatoire |
| P09 | `opportunity.quote_on_win` | non | Organisation, entité | Devis automatique au gain |
| P10 | `opportunity.default_close_days` | 30 | Organisation, entité | Date de clôture proposée |
| P11 | `accounts.link_by_domain` | oui | Organisation, entité | Rattachement par domaine |
| P12 | `accounts.public_domains` | gmail.com, yahoo.fr… | Organisation | Domaines jamais rattachés |
| P13 | `leads.convert_unqualified` | oui | Organisation, entité | Conversion sans qualification |
| P14 | `capture.max_per_ip_hour` | 20 | Organisation, entité | Limite d'envois de formulaire par IP et par heure |
| P15 | `quote.default_tax_rate` | 19,25 | Organisation, entité | Taux du devis sans lignes |

Les sections de l'écran de configuration sont : Numérotation, Attribution, Notation, Pipeline, Comptes, Pistes, Capture.

## 3.2 Listes de valeurs livrées (`defaults.py`, idempotent)

| Liste | Valeurs |
|-------|---------|
| Origines | Site web, recommandation, appel entrant, salon, campagne marketing, réseaux sociaux, partenaire, prospection |
| Motifs de perte | Prix, concurrent, pas de budget, projet reporté, plus de réponse, besoin non couvert |
| Types d'activité | Appel (1 j), rendez-vous (3 j), email (1 j), relance (3 j), démonstration (5 j), WhatsApp (1 j) |
| Règles de notation | Email +10, téléphone +10, entreprise +15, décideur +20, recommandation +20, budget ≥ 1 M +15, un échange +10 |
| Pipeline « Ventes » | Nouveau 10 %, Qualifié 25 %, Proposition 50 %, Négociation 75 %, Gagné, Perdu |
| Séquence « Relance en 3 temps » | Appel J+0, email J+2 (modèle), relance J+5 |

Les valeurs livrées sont marquées « système ». On peut les archiver, mais pas les supprimer une fois utilisées.

## 3.3 Séquences de numérotation

| Séquence | Gabarit | Remise à zéro | Sans trou |
|----------|---------|---------------|-----------|
| `crm.lead` | P01 | Annuelle | Oui |
| `crm.opportunity` | P02 | Annuelle | Oui |

## 3.4 Modèles

Chaque étape de séquence porte un modèle de message. Les variables disponibles sont `{{ name }}`, `{{ company }}` et `{{ owner }}`. Les messages des notifications sont les modèles du module 5.

## 3.5 Éléments livrés

- Postes types : commercial, responsable commercial, chargé marketing, administrateur.
- Le pipeline, la séquence et les listes du § 3.2.
- Démonstration : `python manage.py seed_commercial_demo`.

## 3.6 Contrôles « module configuré »

| Code | Contrôle | Bloquant |
|------|----------|----------|
| C01 | Un pipeline avec une étape ouverte, une gagnée et une perdue | Oui |
| C02 | Une équipe avec au moins un membre actif | Non |
| C03 | Des motifs de perte si P08 | Non |
| C04 | Des règles de notation | Non |

## 3.7 Ordre de configuration recommandé

1. Pipelines et étapes : adapter les probabilités et les délais de blocage.
2. Territoires, puis équipes et leurs membres : poids et plafonds.
3. Origines, motifs de perte, types d'activité.
4. Règles de notation, puis seuils P04 et P05.
5. Formulaires de capture : sites autorisés, puis coller l'extrait donné par `embed-code`.
6. Objectifs du mois.

## 3.8 Interfaces pour les autres modules

- `services.create_lead(entity_id=, title=, actor=, source_code=, **champs)` : utilisée par 24 Marketing (réponses aux campagnes) et 73 Communication (nouvelle conversation).
- `services.submit_form(token=, data=, origin=, ip=)` : utilisée par l'endpoint public.
- Événements émis : voir le manifeste (`events.emits`).
