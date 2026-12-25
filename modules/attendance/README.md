# 33 Présences et congés (`attendance`)

Pointages, calcul des journées, anomalies, absences et congés avec soldes et approbation à deux niveaux, heures supplémentaires et banque d'heures, feuilles de temps et clôture mensuelle transmise à la paie.

- **Dépend de** : 31 Dossiers RH (`modules.hr.interface` uniquement). Aucun montant n'est calculé ici : la valorisation appartient à 32 Paie.
- **Pack pays** : `country_packs/cm/attendance.py` (fériés, types, règles ; valeurs légales à vérifier).
- **Installation** : ajouter `attendance` à `OMNI_ENABLED_MODULES`, `python manage.py migrate`, puis `python manage.py attendance_defaults` (ou le bouton de l'écran Configuration).
- **Configuration requise** : contrôles C01 (horaire par défaut) et C02 (types d'absence) bloquants.
- **Tâches** : `attendance_daily` (01:30), `attendance_monthly` (le 1er à 02:00).
- **Interface** : `/attendance` (Mon temps, À traiter, Équipe, Périodes, Rapports, Configuration).

## Évènements

Émis : `attendance.punched`, `leave_requested`, `leave_approved`, `leave_rejected`, `leave_cancelled`, `balance_changed`, `holiday_changed`, `period_closed`, `period_reopened`, `final_balance`, `alert`.
Consommés : `hr.contract_suspended`, `hr.contract_resumed`, `hr.exit_confirmed`.

## Documentation

`docs/01-cadrage.md` → `docs/07-tracabilite.md`, `docs/administration.md`, `docs/utilisateur.md`.

## Tests

```
python -m pytest modules/attendance
```
