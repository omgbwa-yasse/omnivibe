# Cahier de recette — Audiences et délais (SD03)

| # | Scénario | Actions | Résultat attendu | OK/KO |
|---|----------|---------|------------------|-------|
| P01 | Audience | Ajouter une audience dans 10 jours sans juridiction | Juridiction du dossier reprise | |
| P02 | Renvoi antérieur | Renvoyer à une date plus proche | Refus | |
| P03 | Renvoi | Renvoyer à J+40, motif « demande adverse » | Ancienne « Renvoyée », nouvelle « Prévue », liées | |
| P04 | Audience future | Marquer « tenue » une audience dans 10 jours | Refus « pas encore eu lieu » | |
| P05 | Audience tenue | Audience d'hier : « tenue » avec compte rendu | État Tenue, compte rendu au journal | |
| P06 | Délai | Ajouter « Délai d'appel » à J+30 | Visible dans l'agenda 30 jours | |
| P07 | Rappels | Délai à J+7, délai dépassé, audience demain, revue échue ; lancer `legal_daily` deux fois | 1 rappel, 1 alerte, 1 rappel d'audience, 1 revue ; 0 la 2e fois | |
| P08 | Paramètre P04 | Activer « abandonner les délais ouverts », clôturer | Clôture acceptée, délais « abandonnés » | |
| P09 | Délai fait | Cliquer « Fait » | Statut « fait », journal | |
| P10 | Agenda d'un demandeur | Léa ouvre l'agenda | Aucun délai ni audience des dossiers qu'elle ne fait que demander | |
| P11 | Délai calculé | Délai « Appel (modèle : 1 mois) », point de départ 01/12/2026 | Échéance 01/01/2027, titre et nature repris du délai | |
| P12 | Report au jour ouvré | Délai de 5 jours partant du lundi 14/12/2026 | Échéance lundi 21/12/2026 (samedi reporté) | |
| P13 | Jours ouvrés et fériés | 25/12 déclaré férié (Présences) ; délai de 11 jours depuis le 14/12 | Échéance 28/12/2026 | |
| P14 | Référentiels | Un responsable ajoute un délai, archive une juridiction ; un juriste ouvre l'onglet | Enregistrés ; juridiction absente des listes ; le juriste voit « Réservé aux responsables » | |
| P15 | Messages en français | Ajouter une échéance sans date ni délai | « Indiquez la date d'échéance. » | |
