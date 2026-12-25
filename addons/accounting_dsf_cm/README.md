# Add-on — États financiers SYSCOHADA et DSF (`accounting_dsf_cm`)

Parent : **Comptabilité** (pack Cameroun). Statut : facultatif.

- **Ce qu'il fait** : pour un exercice : fiche d'identification (NIU, RCCM, activité, centre des impôts, régime), bilan et compte de résultat N et N-1 selon les mises en page du pack, contrôles de cohérence (balance équilibrée, actif = passif, résultat du bilan = résultat du compte de résultat). La liasse se fige (instantané non recalculé), puis se déclare déposée ; export CSV.
- **Réglages** : P01 `tolerance` (1), P02 `require_closed_year` (oui).
- **API** : `GET accounting_dsf_cm/years`, `GET years/<id>`, `POST years/<id>/identity|freeze|file`, `GET years/<id>/export`.
- **Écrans** : `/accounting/dsf`.
- **Tests** : `addons/accounting_dsf_cm/tests`.
