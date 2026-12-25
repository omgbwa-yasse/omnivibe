# 39 Hôpital / clinique (`hospital`)
Patients, consultations (constantes, examen, diagnostic CIM-10, prescriptions avec contrôle des allergies), services et lits, hospitalisations, actes, facturation patient / assureur.
Installation : `hospital` (et `contacts`, `sales`) dans `OMNI_ENABLED_MODULES`, `migrate`. Les 6 services par défaut sont installés à l'activation (`defaults.install`).
Spécification : [docs/01-cadrage.md](docs/01-cadrage.md) ; états, classes et API générés : `python tools/sync_vertical.py hospital`.
