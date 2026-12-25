# Cahier de recette — Activités, séquences et formulaires (142 CRM)

| N° | Action | Résultat attendu | OK/KO |
|----|--------|------------------|-------|
| 1 | Créer une activité sans piste, affaire ni contact | Refus (RG17) | |
| 2 | Marquer « Done » un appel sur une piste nouvelle | La piste passe à « Contactée » ; la date de dernière activité est remplie | |
| 3 | Inscrire une piste à « Relance en 3 temps » | Activité « Premier appel » créée pour aujourd'hui | |
| 4 | Réinscrire la même piste | Refus : déjà dans une séquence active (RG18) | |
| 5 | Réaliser l'appel | L'email de suivi est planifié à J+2 avec le prénom du contact dans le texte | |
| 6 | Réaliser l'email avec « replied » | La séquence est terminée | |
| 7 | Sur un formulaire de capture, « Embed code » | Extrait HTML avec la clé publique et le champ piège | |
| 8 | Envoyer le formulaire depuis un site autorisé | 200 et message de remerciement ; piste créée avec origine, équipe et consentement | |
| 9 | Envoyer depuis un site non autorisé | 400 ; l'envoi est conservé avec le motif « origin » | |
| 10 | Remplir le champ caché `website_url` | 200, mais aucune piste créée (motif « honeypot ») | |
| 11 | Dépasser P14 envois dans l'heure depuis une même IP | 429 (motif « rate_limit ») | |
