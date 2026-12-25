# 117 Affaires juridiques — Cadrage

| # | Information | Décision |
|---|-------------|----------|
| 1 | Module | 117 Affaires juridiques, identifiant `legal` (catégorie Gouvernance) |
| 2 | Type | Module transversal |
| 3 | Problème | Litiges suivis dans des tableurs, délais d'appel manqués, audiences oubliées, frais d'avocats et provisions inconnus de la direction financière, demandes de conseil perdues dans les courriels. Objectifs : aucun délai de procédure dépassé, exposition et provisions connues à tout moment, chaque demande de conseil tracée jusqu'à sa réponse |
| 4 | Utilisateurs | Juriste (traite les dossiers), responsable juridique (affecte, voit tout, arbitre), demandeur interne (toute personne qui demande un avis), direction et finance (rapports d'exposition et de provisions), avocat externe (contact, sans compte) |
| 5 | Requis | 9 Contacts (parties adverses, avocats, huissiers, experts). Facultatif : 37 Tableaux de bord |
| 6 | Add-ons | Facultatifs : `legal_documents` (pièces via Archivage 14), `legal_contracts` (lien vers le 76 Contrats), `legal_accounting` (écriture de provision vers la comptabilité), `legal_corporate` (secrétariat juridique : assemblées, mandats sociaux, registres) |
| 7 | Contraintes | Secret professionnel et confidentialité (dossiers « restreints »), données personnelles des parties, normes de provisions (IAS 37 / SYSCOHADA art. 48 « provisions pour risques ») |
| 8 | MVP | Types de dossier, juridictions, dossiers (contentieux, précontentieux, conseil, réglementaire), parties, équipe, audiences et renvois, délais de procédure avec rappels, frais, évaluation du risque et provision, journal chronologique, demandes de conseil internes, clôture avec issue, agenda, rapports. **Hors périmètre** : facturation des avocats, gestion des pièces (add-on), secrétariat juridique (add-on) |
| 9 | Volumes | 10 à 2 000 dossiers ouverts par entité ; quelques dizaines d'audiences par mois |

Hypothèse : les délais de procédure sont calculés à partir de règles paramétrables (durée, unité, report) ; les valeurs livrées sont des modèles, un pack pays fournit les durées légales.
