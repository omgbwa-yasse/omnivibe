# Cahier de recette — Interventions (SD04)

Données de départ : valeurs par défaut installées, client « Pharmacie du Centre » dans Contacts, site « Officine » (Douala, GPS 4.05 / 9.70), techniciens Paul (agence Nord, froid) et Éric (agence Sud, froid + électricité), planificatrice Awa, commercial Marc.

| # | Scénario | Actions | Résultat attendu | OK/KO |
|---|----------|---------|------------------|-------|
| I01 | Demande | Marc demande un dépannage pour la Pharmacie du Centre, site Officine | Numéro `DEP-AAAA-00001`, état « Demandée », visible dans la file À planifier | |
| I02 | Nouveau site à la volée | Marc demande une installation en choisissant « Nouveau site » « Entrepôt », Yaoundé | Le site est créé pour ce client ; numéro `INS-…` | |
| I03 | Planification | Awa planifie I01 pour Paul demain 9 h | État « Planifiée », créneau 9 h–10 h, Paul notifié | |
| I04 | Double réservation | Awa planifie une autre demande pour Paul demain 9 h | Refus « déjà réservé » avec le numéro de l'intervention en conflit | |
| I05 | Compétence | Le type Dépannage exige « électricité » ; Awa planifie pour Paul | Refus ; accepté pour Éric | |
| I06 | Replanification | Awa replanifie I03 pour Éric à 15 h | Éric et Paul sont notifiés | |
| I07 | Journée mobile | Éric ouvre Ma journée sur son téléphone | Intervention listée avec adresse, Appeler, Itinéraire | |
| I08 | Arrivée hors site | Éric pointe à 5 km du site | État « Sur site », badge « Hors site » sur la fiche | |
| I09 | Liste de contrôle | Éric termine sans renseigner « Cause constatée » | Refus « Renseignez : Cause constatée » | |
| I10 | Signature | Éric termine avec rapport, pièce, signature au doigt de Mme Ngo | État « Terminée », signature et empreinte SHA-256 visibles ; Marc et Awa notifiés | |
| I11 | Client absent | Intervention dont le client est parti : cocher « Client absent », préciser | Terminée sans signature, motif affiché | |
| I12 | Visite manquée | Paul en route déclare « Client absent » | Retour en « Demandée », technicien retiré, 1 passage manqué, Awa notifiée | |
| I13 | Validation | Awa valide I10, facturable | État « Validée », temps figés, plus aucune action possible | |
| I14 | Annulation | Awa annule une demande sans motif, puis avec « Doublon » | Refus puis « Annulée » | |
| I15 | Données personnelles | Marc ouvre I10 | Ni adresse, ni téléphone, ni signature ; message « réservés aux intervenants » | |
| I16 | Cloisonnement par agence | Le chef d'agence Sud ouvre une intervention de Paul (Nord) | Introuvable | |
| I17 | Relance | Une intervention planifiée avant-hier, jamais commencée ; lancer `field_service_daily` | Awa reçoit une relance ; relancer le jour même n'en envoie pas d'autre | |
