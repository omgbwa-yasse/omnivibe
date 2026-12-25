# 93 Coursier — Guide d'administration

1. **Livreurs** (C01) : nom, téléphone, compte de l'application, véhicule, zone, statut (salarié ou indépendant), commission, plafond d'espèces ; **documents** avec dates d'expiration.
2. **Niveaux de service** livrés (standard, express, rendez-vous) : coefficient et délai promis (C02).
3. **Zones** (centre et rayon) puis **tarifs de zone à zone** (C03) ; sans tarif, le prix suit la distance.
4. **Marchands** : mode de facturation (prélevé sur les espèces, mensuel, prépayé), frais d'encaissement, numéro de reversement.
5. **Paramètres** : prix (P02–P04, P09, P11, P12), affectation (P05, P06), remise (P07), échec (P08), espèces (P10, P13, P14), rémunération (P15), marchands (P16), données personnelles (P17), permis (P19).
6. **Tâche planifiée** : `python manage.py courier_daily` chaque matin.
