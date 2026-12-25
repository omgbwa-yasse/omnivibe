# 73 Communication — Configuration

## Paramètres

| Code | Clé | Défaut | Effet |
|------|-----|--------|-------|
| P01 | numbering.conversation_pattern | `CV-{YYYY}-{SEQ:6}` | Numéro des conversations (verrouillé après usage) |
| P02 | sla.first_response_minutes | 240 | Délai de première réponse si le canal n'en a pas |
| P03 | conversation.reopen_days | 7 | Fenêtre de réouverture d'une conversation résolue |
| P04 | conversation.close_after_days | 14 | Clôture automatique après résolution |
| P05 | press.four_eyes | Oui | Le valideur d'un communiqué n'est pas son auteur |
| P06 | press.approval_required | Oui | Validation avant diffusion |
| P07 | numbering.press_pattern | `CP-{YYYY}-{SEQ:3}` | Numéro des communiqués |

## Valeurs par défaut (`defaults.py`, idempotent)

- Canaux : Boîte de contact (courriel), WhatsApp Business, Page Facebook, Chat du site web.
- Réponses types : `/bonjour`, `/horaires`, `/rappel`, `/cloture`.

## Contrôles « module configuré »

| Code | Contrôle | Bloquant |
|------|----------|----------|
| C01 | Au moins un canal actif | Oui |
| C02 | Chaque canal a des agents ou un agent par défaut | Non |
| C03 | Au moins un contact presse | Non |

## Tâche planifiée

`python manage.py communication_sweep` (toutes les 15 minutes) : marque les conversations en retard (RG10) et clôt les conversations résolues depuis P04 jours (RG11).
