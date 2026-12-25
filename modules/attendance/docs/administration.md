# Présences et congés — Guide d'administration

## Avant de commencer

Le module s'appuie sur **31 Dossiers RH** : un salarié ne pointe et ne pose d'absence que s'il a un contrat en vigueur. Activez `attendance` pour l'entité (Modules), puis vérifiez que le pack pays est choisi : il fournit les fériés, les types d'absence et les règles légales.

## Ordre de configuration recommandé

1. **Présences et congés → Configuration → Installer les valeurs par défaut.** Crée les types d'absence, les règles d'acquisition et d'heures supplémentaires, l'horaire `STD` (40 h) et les fériés de l'année. Le bouton peut être relancé sans risque : il ne fait que compléter.
2. **Horaires.** Vérifiez l'horaire par défaut (contrôle C01). Les salariés sans horaire affecté suivent celui-ci.
3. **Jours fériés.** Contrôlez les fêtes mobiles (Pâques, Ascension, fêtes musulmanes) : leurs dates dépendent de l'annonce officielle et doivent parfois être ajustées à la main.
4. **Types d'absence.** Archivez ceux que vous n'utilisez pas. Dès qu'un type a servi, son comportement (unité, décompte, rémunération) est figé : créez un nouveau type plutôt que de le modifier.
5. **Paramètres** (Paramètres → Présences et congés). Les plus importants :
   - P05 tolérance de retard, P09 seuil d'heures sup. ;
   - P12 premier mois de la période de référence, P14 et P15 report et expiration ;
   - P19 second niveau RH pour toutes les absences ;
   - P13 seuil au-delà duquel une correction de solde exige une seconde personne.
6. **Postes et droits** (Organisation). Donnez « Responsable hiérarchique » aux chefs d'unité, « Gestionnaire RH » au service RH.
7. **Soldes de départ.** Configuration → Importer un fichier CSV → « Soldes de départ » : une ligne `matricule;code du type;jours[;date]`. Simulez d'abord. Au-delà de P13 jours, une ligne attend la validation d'une seconde personne (onglet À traiter).

## Configurations types

| Organisation | Réglages conseillés |
|--------------|--------------------|
| Moins de 20 salariés | Un seul niveau d'approbation (P19 non), pas de pointage obligatoire pour les cadres (P07), clôture mensuelle par le dirigeant |
| 20 à 200 salariés | P19 oui pour les types sensibles (maladie, maternité), P13 = 5 jours, feuille validée par le salarié (P26) |
| Plus de 200 salariés | Horaires par unité, banque d'heures (P20) si accord d'entreprise, rappel de clôture (P28) |

## Tâches planifiées

| Commande | Quand | Rôle |
|----------|-------|------|
| `attendance_daily` | 01:30 | Calcule la veille, ouvre les anomalies, relance les approbateurs (P21) et la clôture (P28) |
| `attendance_monthly` | le 1er à 02:00 | Acquisition des congés du mois écoulé, report et expiration en fin de période |
| `attendance_defaults` | à la demande | Valeurs par défaut d'une entité |

## Clôture d'une période

La clôture est refusée tant qu'une anomalie est ouverte. Les feuilles non validées peuvent être forcées avec un motif. Une fois la période clôturée, l'évènement `attendance.period_closed` transmet les totaux par salarié à la paie (module 32) et plus aucune journée de la période ne peut être modifiée. Une erreur découverte ensuite se corrige par une **régularisation**, reportée sur la période ouverte suivante.

## Séparation des tâches

- Personne n'approuve sa propre demande ni ne corrige ses propres pointages.
- Une correction de solde au-delà de P13 jours doit être validée par une autre personne.
- Les motifs et justificatifs des types confidentiels (maladie…) ne sont lus que par le salarié et les détenteurs de `attendance.view_confidential` ; les autres voient « Absent ».

## Points à vérifier

Les valeurs légales du pack Cameroun marquées **VERIFY** dans `country_packs/cm/attendance.py` (durées de congés spéciaux, taux de majoration, durée légale) sont à faire confirmer par un juriste avant la mise en production.
