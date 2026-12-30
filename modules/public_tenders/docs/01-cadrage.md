# Cadrage — module 148 Marchés publics

| Point | Décision |
|---|---|
| Objet | L'entreprise suit les avis d'appel d'offres, décide d'y répondre, prépare et dépose son offre, puis suit le marché obtenu |
| Côté | Le **soumissionnaire**. Un acheteur qui lance ses propres consultations utilise l'add-on `purchases_tender` |
| Objectifs | Aucune date limite manquée, aucune offre rejetée pour une pièce périmée ou absente, un taux de réussite connu |
| Utilisateurs | Rédaction des offres, responsable des offres, personne qui décide, suivi des marchés, administration du module |
| Requis | 9 Contacts |
| Add-ons facultatifs | `public_tenders_office`, `public_tenders_projects`, `public_tenders_sales`, `public_tenders_contracts` |
| Contraintes | Taux et délais propres à chaque pays ou bailleur : jeux de règles modifiables, livrés « à vérifier » |
| Hors périmètre | Dépôt automatique sur une plateforme officielle, collecte automatique des avis sur internet, côté administration |
| Volumes | Quelques centaines d'avis par mois, bordereaux de plusieurs milliers de lignes |

## Hypothèses
- Les dates et montants saisis viennent du dossier d'appel d'offres, qui prime toujours sur les valeurs livrées.
- Une réponse couvre un avis ; elle peut ne viser que certains lots.
