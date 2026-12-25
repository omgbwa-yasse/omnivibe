# 139 — Paramètres

| Code | Clé | Défaut | Rôle |
|---|---|---|---|
| P01 | `output_chars` | 4000 | Taille maximale d'une réponse |
| P02 | `default_rows` | 20 | Lignes par défaut de `ls` |
| P03 | `pending_minutes` | 10 | Durée de validité d'un aperçu |
| P04 | `daily_quota` | 2000 | Commandes par personne et par jour (minimum 10) |
| P05 | `default_access` | read | Politique des modules sans règle explicite |
| P06 | `compact_assistant` | oui | Le module 8 ne reçoit que les 2 outils de la console |
| P07 | `log_days` | 365 | Conservation du journal |
| P08 | `max_rows` | 100 | Plafond de `-n` |
| P09 | `token_days` | 90 | Durée de vie d'un jeton MCP |
| P10 | `hidden_fields` | `*password*,*secret*,*token*,*hash*,iban,pin,*_pin,pin_*,raw` | Champs masqués |

Politiques installées par défaut : **lecture seule** pour hr, payroll, privacy, accounting, treasury, payments, microfinance, hospital, dental, laboratory, pharmacy, money_transfer, tontines, webmail ; **interdit** pour ai_assistant.

Tâche quotidienne : `python manage.py ai_shell_daily` (expire les aperçus, purge le journal).
