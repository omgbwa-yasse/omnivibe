# Cahier de recette — Campagnes (24 Marketing)

Départ : `python manage.py seed_commercial_demo`.

| N° | Action | Résultat attendu | OK/KO |
|----|--------|------------------|-------|
| 1 | Créer une campagne email sans objet, puis « Submit » | Refus : objet obligatoire (RG06) | |
| 2 | « Approve » par l'auteur | Refus (RG09) ; par un autre responsable : validée | |
| 3 | « Send » sur un brouillon non validé | Refus (RG10) | |
| 4 | « Preview audience » d'une campagne au segment « Contacts de Douala » | Seuls les abonnés de Douala non exclus sont comptés (RG11) | |
| 5 | Envoyer la campagne validée | Chaque email contient le lien de désinscription et l'en-tête `List-Unsubscribe` (RG13) | |
| 6 | Ouvrir le lien suivi d'un destinataire | Redirection ; clic compté ; piste CRM créée avec le code de la campagne (RG14) | |
| 7 | Gagner l'affaire issue de cette piste dans le CRM, saisir un coût, puis « Stats » | Chiffre et ROI affichés (RG15) | |
| 8 | Ouvrir le lien de désinscription | Page « Vous êtes désinscrit(e) » ; l'abonné passe à Désinscrit (RG05) | |
| 9 | Programmer une campagne dans le passé | Refus ; dans une heure : envoi par `marketing_send` à l'heure dite | |
| 10 | Campagne SMS de 400 caractères | Refus de longueur (RG07) | |
