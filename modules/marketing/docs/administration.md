# 24 Marketing — Guide d'administration

1. **Adresse d'envoi** : renseignez `DEFAULT_FROM_EMAIL`, le serveur SMTP et `OMNI_PUBLIC_API_URL`, l'adresse publique de l'API. Sans cette adresse publique, les liens de suivi et de désinscription ne fonctionnent pas hors du réseau local.
2. **Listes de diffusion** : une liste par type de message. Importez les abonnés avec leur date de consentement, ou laissez les formulaires les inscrire.
3. **Segments** : écrivez les règles en JSON, par exemple `[{"field": "city", "op": "in", "value": ["Douala", "Kribi"]}]`. Vérifiez le résultat avec l'action « Count ».
4. **Modèles** : gardez `{{ unsubscribe_url }}` dans les emails. Le lien est ajouté automatiquement s'il manque, mais il est plus lisible placé dans le texte.
5. **Validation** : laissez P01 et P02 activés dès qu'il y a deux personnes au marketing.
6. **SMS / WhatsApp** : installez l'add-on « SMS et WhatsApp » et choisissez le fournisseur.
7. **Tâche** : `marketing_send` toutes les 5 minutes.

## Bonnes pratiques
- Limite de fréquence (P04) : 2 à 3 messages par semaine au plus.
- Le code de suivi relie la campagne aux pistes et aux affaires gagnées du CRM : utilisez-le aussi comme `utm_campaign` dans les liens de vos publications.
- Ne retirez jamais une adresse de la liste d'exclusion sans une nouvelle preuve de consentement.
