# Changelog — hr

## 0.1.1 — 2026-12-22

- `interface.hire_candidate` (décision D1 du module 34) : salarié et contrat créés en brouillon depuis une proposition acceptée.
- `on_recruitment_hired` ignore un événement dont le salarié a déjà été créé par l'interface (pas de doublon).

## 0.1.0 — 2026-12-21

- Première version : référentiels, employés, contrats, avenants, suspensions, essai, mouvements, intérims, sorties, documents, check-lists, registre, rapports, import, export, anonymisation.
- Pack pays Cameroun (`country_packs/cm/hr.py`), valeurs à faire valider.
- Non livré : quota d'employés du forfait (RG30).
