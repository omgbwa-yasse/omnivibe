# Notifications — guide d'administration

Destinataire : l'administrateur de l'installation et du module (`notifications.admin`).

## Mise en service

1. `notifications` dans `OMNI_ENABLED_MODULES`, puis `migrate`.
2. **Courriel** (facultatif) : renseigner `EMAIL_HOST`, `EMAIL_PORT` (587), `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS` (1), `DEFAULT_FROM_EMAIL` et `OMNI_FRONTEND_URL` (adresse de l'interface, pour les liens). Puis activer P01 pour l'organisation ou l'entité. Le contrôle C01 signale un courriel activé sans serveur SMTP.
3. Planifier chaque nuit `python manage.py notifications_purge`.

## Paramètres

| Code | Réglage | Défaut | Quand le changer |
|------|---------|--------|------------------|
| P01 | Copie par courriel | non | Utilisateurs peu connectés à l'application |
| P02 | Notifications désactivées | aucune | Couper un type pour toute une entité ; chacun peut aussi le faire pour lui |
| P03 | Conservation des notifications lues | 90 jours | Politique de conservation |

## Exploitation

- Une erreur de notification ou de courriel est écrite dans le journal `omni.notifications` ; l'action métier n'est jamais annulée.
- Les adresses utilisées sont celles des comptes utilisateurs.
