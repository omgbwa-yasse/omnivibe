# Changelog — payroll

## 0.1.0 — 2026-12-21

- Première version : références datées (rubriques et versions, assiettes plafonnées, constantes, barèmes progressifs ou par tranche, profils, grilles), langage de formules sûr, calcul explicable avec prorata, reprise des présences (33) et du planning (78), simulation, contrôles A01–A08, validation SoD1, clôture avec numérotation sans trou et empreinte SHA-256, rappels, solde de tout compte, DIPE, rapports et exports CSV, bulletin PDF.
- Add-on `payroll_cm` 0.1.0 : pack Cameroun (CNPS, IRPP, CAC, CFC, FNE, RAV, TDL, SMIG), toutes les valeurs datées, sourcées et marquées VERIFY.
- Interfaces ajoutées : `attendance.interface.payroll_inputs`, `period_closed`, `leave_days_to_pay` ; `shifts.interface.payroll_inputs`.
- Migration `0001_initial`.
