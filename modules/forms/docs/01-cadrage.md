# Module 143 Formulaires — cadrage, fonctionnalités et configuration

Validé le 27/12/2026 avec le module 130 Site web et ses add-ons.

## Cadrage
- **Type** : module transversal, sans dépendance (noyau seul).
- **Problème** : collecter des demandes (contact, devis, candidature, inscription, enquête) sans perte ni spam, les
  traiter comme une file, et les envoyer vers le bon module (contacts, CRM, circuits).
- **Utilisateurs** : éditeur de formulaires, personne qui traite les réponses, administrateur ; public anonyme.
- **Add-ons** : `forms_contacts` (réponse → contact), `forms_workflows` (réponse → circuit) ; côté site :
  `website_forms` (bloc formulaire), `website_crm` (réponse → piste).
- **Hors périmètre v0.1** : téléversement de fichiers par le public, signature, paiement dans le formulaire.

## Fonctionnalités
| Code | Fonctionnalité | Règles |
|------|----------------|--------|
| F01 | Construire un formulaire : 20 types de champs, pages, largeur, conditions d'affichage (`visible_if`), correspondance vers un champ de contact ou de piste (`maps_to`) | RG01 |
| F02 | Publier, fermer, rouvrir ; dupliquer un formulaire et ses champs | RG01 |
| F03 | Page publique `/f/<adresse>` (HTML sans script) et API JSON `forms/public/<adresse>` | RG02–RG05 |
| F04 | Recevoir une réponse : contrôles par type, champs masqués ignorés, consentement, une réponse par email | RG02–RG06 |
| F05 | Traiter la file des réponses : en cours, traitée, rejetée (motif), indésirable, restaurée | — |
| F06 | Synthèse R02 : répartition des choix, moyenne des notes et échelles | — |
| F07 | Anonymiser les réponses arrivées au terme de leur conservation (tâche de nuit) | RG07 |

Règles : voir l'en-tête de [services.py](../services.py) (RG01 à RG08).

## Configuration
| Code | Paramètre | Défaut |
|------|-----------|--------|
| P01 | `numbering.pattern` — numéro des réponses | `REP-{YYYY}-{SEQ:5}` |
| P02 | `antispam.max_per_hour` — réponses par heure et par adresse | 10 |
| P03 | `retention.default_days` — conservation des réponses | 730 jours |

Contrôles : C01 au moins un formulaire publié (non bloquant), C02 durée de conservation renseignée.
Valeurs par défaut (`defaults.py`) : 8 catégories et 4 formulaires prêts en brouillon (contact, devis, enquête de
satisfaction, candidature spontanée).

## Événements
`forms.submission.received` (avec `target` et `target_ref` du formulaire : les add-ons s'y abonnent),
`forms.submission.done`, `forms.form.published`, `forms.form.closed`.
