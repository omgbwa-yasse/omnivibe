# Microfinance — Guide d'administration

## Avant la mise en service

1. **Activer** `compliance_finance`, `compliance_aml` et `microfinance` (variable `OMNI_ENABLED_MODULES`), puis `migrate`. Les listes par défaut s'installent à la création de l'entité, ou avec `defaults.install(entity)`.
2. **Pack prudentiel** : vérifier le barème de classement (sain, surveillance, douteux 1–3, compromis) et le taux d'usure de votre zone.
3. **Pack LBC/FT** : charger les listes de sanctions, régler les seuils de vigilance renforcée et le score de correspondance.
4. **Agences et guichets** : une agence par point de service, un guichet par caisse, un guichet « coffre » par agence.
5. **Paramètres** (Configuration du module) : voir `03-configuration.md`. Les plus structurants :
   - P12, la valeur de la part sociale : elle est verrouillée après la première souscription ;
   - P19, le seuil de délégation au-delà duquel le comité décide ;
   - P14, la capacité de remboursement (en % du surplus) ;
   - P17, la tolérance d'écart de caisse.
6. **Produits** : taux, frais, assurance, bornes, différé, garanties et épargne obligatoires. Contrôlez le TEG d'un crédit court avec l'action « Échéancier » d'une demande : il ne doit pas dépasser le taux d'usure.
7. **Comptabilité** (si le module 25 est installé) : renseignez journal, compte au débit et compte au crédit de chaque schéma (plan RCSFD ou PCEMF). Une opération dont le schéma est incomplet n'est pas comptabilisée (contrôle C04).
8. **Postes et droits** : suivez la matrice de `02-fonctionnalites.md` §7. Gardez séparés le saisisseur et l'approbateur, ainsi que le caissier et le valideur de caisse.

## Configurations types

| Taille | Réglages conseillés |
|--------|---------------------|
| Mutuelle d'une agence, < 2 000 sociétaires | P19 = 300 000, comité mensuel, P16 = oui, un guichet + coffre |
| Réseau de 5 à 20 agences | Délégation par agence (P19 par entité), chef caissier par agence, arrêté des provisions centralisé |
| EMF de 2e catégorie (dépôts du public) | P15 plafonné selon la division des risques, P23 = standard ou renforcé, comptabilité obligatoire (C04 complet) |

## Exploitation

- **Tâches planifiées** :
  - `microfinance_daily` (01:30) : dormance, renouvellement des DAT, ordres permanents, promesses de paiement, alertes de retard ;
  - `microfinance_accrue` (le 1er du mois, 02:00) : intérêts et frais de l'épargne.

  Les deux commandes sont idempotentes.
- **Fin de mois** : valider toutes les journées de caisse, créer l'arrêté des provisions, le calculer, le contrôler, puis le valider (dotation ou reprise comptabilisée).
- **Rapports** : `GET /api/v1/microfinance/reports/r01…r10?entity=<id>` (droit `view_reports`). R04 et R06 acceptent `start_on` et `end_on`, R03 accepte `by=branch|officer|product`.
- **Corrections** : une erreur de saisie se corrige par une extourne le jour même (P24) ; sinon, passez par la comptabilité.
- **Restructuration** : elle est limitée à P21 par crédit. Les crédits restructurés apparaissent dans R01, R03 et l'arrêté des provisions.
