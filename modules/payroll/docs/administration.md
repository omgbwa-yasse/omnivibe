# Paie — guide d'administration

## Ordre de configuration recommandé

1. Activer `payroll` **et** le pack du pays (`payroll_cm` pour le Cameroun) dans `OMNI_ENABLED_MODULES` ; la Paie requiert Dossiers RH (31) et Présences et congés (33).
2. **Configuration → Installer le pack paie** : rubriques, assiettes, constantes, barèmes, profils, organismes et déclaration DIPE (relançable, sans doublon, sans écraser vos rubriques).
3. **Immatriculation de l'employeur** : n° CNPS, NIU, régime des prestations familiales, classe de risque accidents du travail (contrôle bloquant C04).
4. **Valeurs à vérifier** : chaque taux, plafond et barème du pack porte sa source et la mention « à vérifier ». Faites-les confirmer par un juriste ou un expert-comptable, corrigez au besoin par une **nouvelle valeur datée** (jamais en modifiant une valeur utilisée), puis cliquez « Confirmer ». Avec P13 = oui, une valeur non confirmée bloque la validation.
5. Rubriques propres à l'entreprise (primes conventionnelles…), dossiers de paie (profil, éléments fixes), paramètres P01–P15 (`03-configuration.md`).
6. Postes : gestionnaire paie, responsable paie (valide et clôture), DAF (lecture), administrateur paie (configuration, ne voit aucun montant).

## Écrire une formule

Langage fermé, sans code : `arrondi(salaire_base * prorata, 0)`, `base("COTIS_CNPS")`, `const("PVID_S")`, `bareme("IRPP", x)`, `si(regime_pf == "agricole", 5.65, 7)`, `rub("IRPP")` (rubrique calculée **avant**), `cumul("CODE")` (cumul de l'année). Le serveur refuse une formule inconnue, une référence vers un code inexistant ou une rubrique calculée plus tard (RG03).

## Mois de paie type

Clôturer les présences (33) → ouvrir le mois → saisir ou importer les variables → calculer → traiter les anomalies → un **autre** responsable valide → clôturer → diffuser → déposer la DIPE (CSV) avant le 15 et la marquer déposée.

## Corriger un mois clos

Jamais de réouverture : **Rappels** → salarié, mois à corriger, rubrique, montant ou quantité corrigés, motif. La différence apparaît sur le mois ouvert, où cotisations et impôts sont recalculés.

## Exploitation

- `python manage.py payroll_defaults` : pack pour toutes les entités.
- `python manage.py payroll_daily` (7 h) : rappel des déclarations à échéance (P09).
- Événement `payroll.closed` : totaux et nets par salarié, pour la comptabilité et les virements (add-ons).
