# Recette — Tickets

Données de départ : `helpdesk_defaults` lancé ; Alice (submit), Bruno technicien de l'équipe « Support »
(handle), Chloé responsable (assign, report) ; catégorie « Poste de travail » rattachée à « Support ».

| # | Action | Résultat attendu | OK/KO |
|---|--------|------------------|-------|
| T01 | Alice ouvre un incident, impact Élevé, urgence Élevée | Numéro HD-AAAA-00001, priorité Critique, échéance à +4 h | |
| T02 | Alice ouvre une demande impact Faible, urgence Faible | Priorité Basse, échéance à +72 h | |
| T03 | Chloé attribue T01 à Bruno | État Attribué ; Bruno notifié | |
| T04 | Bruno prend en charge puis met en attente « attente du PC de prêt » | État En attente ; l'échéance n'avance plus | |
| T05 | Bruno reprend, ajoute une note interne | Alice ne voit pas la note | |
| T06 | Bruno résout avec une solution | État Résolu ; Alice notifiée | |
| T07 | Alice rouvre avec un motif | État En cours, compteur de réouvertures à 1 | |
| T08 | Bruno résout, Alice clôt avec 4 étoiles | État Clos, satisfaction 4 | |
| T09 | Bruno tente de clore à la place d'Alice | Refusé | |
| T10 | Ticket résolu depuis 8 jours, `helpdesk_daily` | Clos automatiquement | |
| T11 | Un utilisateur d'une autre entité cherche T01 | Introuvable | |
