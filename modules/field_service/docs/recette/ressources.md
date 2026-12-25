# Cahier de recette — Référentiels, techniciens, sites (SD01–SD03)

| # | Scénario | Actions | Résultat attendu | OK/KO |
|---|----------|---------|------------------|-------|
| R01 | Valeurs par défaut | `field_service_defaults --entity <id>` deux fois | 5 types et 6 motifs la 1re fois, 0 la 2e | |
| R02 | Personnalisation conservée | Renommer « Dépannage » en « Dépannage express », relancer les défauts | Le libellé reste « Dépannage express » | |
| R03 | Déclarer un technicien | Onglet Techniciens : Paul, agence Nord, compétences « froid » | Paul apparaît au planning | |
| R04 | Technicien hors entité | Déclarer une personne d'une autre entité (API) | Refus « membre de l'entité » | |
| R05 | Désactiver | Décocher « Actif » pour Paul | Paul disparaît du planning et ne peut plus être planifié | |
| R06 | Type avec liste de contrôle | `POST /field/types` avec un point de nature `photo` | Refus (nature inconnue) | |
| R07 | Site | Créer un site avec latitude 120 | Refus « hors limites » | |
| R08 | Droits | Le commercial tente de créer un site depuis l'onglet Sites (API) | 403 | |
| R09 | Configuration | Entité sans technicien | Contrôle C03 en échec, bloquant | |
| R10 | Rapports | Planificateur : `GET /field/reports/service` ; technicien : même appel | 200 puis 403 | |
