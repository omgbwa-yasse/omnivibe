# 24 Marketing — Configuration

## Paramètres

| Code | Clé | Défaut | Effet |
|------|-----|--------|-------|
| P01 | `approval.required` | oui | Validation avant envoi |
| P02 | `approval.four_eyes` | oui | Valideur ≠ auteur (campagnes et contenus) |
| P03 | `audience.require_consent` | oui | Seulement les abonnés et les pistes consentantes |
| P04 | `audience.max_per_week` | 3 | Limite de fréquence par personne |
| P05 | `audience.max_recipients` | 0 | Quota par campagne (forfait) |
| P06 | `ab.metric` | opens | Critère du gagnant A/B |
| P07 | `leads.on_click` | oui | Piste CRM au premier clic |
| P08 | `sms.max_length` | 320 | Longueur SMS et WhatsApp |
| P09 | `tracking.opens` | oui | Pixel d'ouverture |
| P10 | `tracking.links` | oui | Liens suivis |
| P11 | `approval.content_required` | non | Validation avant publication du calendrier |
| P12 | `numbering.campaign_pattern` | `CA-{YYYY}-{SEQ:4}` | Numéro des campagnes |

## Listes livrées (idempotentes)

- **Listes** : Lettre d'information, Offres et promotions, Invitations aux événements.
- **Segments** : Entreprises, Pistes chaudes du CRM, Contacts de Douala.
- **Modèles** :
  - Lettre d'information (email) ;
  - Invitation (email) ;
  - Offre par SMS ;
  - Relance WhatsApp.

## Contrôles

| Code | Contrôle | Bloquant |
|------|----------|----------|
| C01 | Au moins une liste de diffusion | Oui |
| C02 | Adresse d'envoi réelle (`DEFAULT_FROM_EMAIL`) | Non |
| C03 | Un modèle d'email | Non |

## Exploitation

- `python manage.py marketing_send` toutes les 5 minutes : envoie les campagnes programmées arrivées à échéance, au nom du valideur.
- Les liens publics (`marketing/t/…`, `marketing/u/…`) doivent être joignables depuis Internet : renseignez `OMNI_PUBLIC_API_URL`.
- SMS et WhatsApp : installez et configurez l'add-on `notifications_sms_whatsapp` (fournisseur et expéditeur).

## Interface

`services.subscribe(list_code=, entity_id=, email=, phone=, name=, source=)` sert aux formulaires et au module 73.
