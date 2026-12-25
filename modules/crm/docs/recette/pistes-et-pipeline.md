# Cahier de recette — Pistes et pipeline (142 CRM)

Données de départ : `python manage.py seed_commercial_demo`, puis connexion en administrateur sur l'entité 1.

| N° | Action | Résultat attendu | OK/KO |
|----|--------|------------------|-------|
| 1 | Créer une piste sans email ni téléphone | Refus : « Give an email or a phone number. » (RG02) | |
| 2 | Créer une piste avec email @brasseries-littoral.cm | Le compte « Brasseries du Littoral SA » est rattaché (RG08) | |
| 3 | Créer une piste avec email @gmail.com | Aucun compte rattaché | |
| 4 | Créer deux pistes de suite sans commercial | Les deux commerciaux de l'équipe Douala en reçoivent une chacun (RG04) | |
| 5 | Créer une piste avec l'email d'une piste existante | Elle apparaît dans « Doublons à vérifier » ; sa conversion est refusée (RG05) | |
| 6 | Sur la paire, « Merge pair » | Une seule piste reste ouverte ; l'autre est écartée et archivée (RG06) | |
| 7 | Qualifier puis convertir une piste avec entreprise | Compte, personne et opportunité créés ; l'opportunité est à « Nouveau » (RG07) | |
| 8 | Sur /crm/pipeline, glisser l'affaire vers « Proposition » | Probabilité 50 %, montant pondéré recalculé, historique des étapes complété | |
| 9 | Exiger le contact à l'étape Nouveau, puis faire avancer une affaire sans contact | Refus qui liste les champs manquants (RG12) | |
| 10 | Déposer une affaire sur « Perdu » sans motif | Refus (RG13) ; avec motif : affaire perdue, probabilité 0 | |
| 11 | P09 activé, gagner une affaire avec compte | Devis brouillon créé dans les Ventes (RG14) | |
| 12 | Rouvrir l'affaire gagnée | Retour à la dernière étape ouverte (RG15) | |
| 13 | Lancer `crm_daily` | L'affaire « Maintenance annuelle des serveurs » est marquée bloquée (RG20) | |
