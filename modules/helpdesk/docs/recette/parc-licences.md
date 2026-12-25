# Recette — Parc et licences

Données de départ : Gaël gestionnaire du parc et des licences (manage_assets, manage_licenses), Alice employée.

| # | Action | Résultat attendu | OK/KO |
|---|--------|------------------|-------|
| P01 | Gaël crée un PC portable | Étiquette PC-00001, état En stock | |
| P02 | Gaël remet P01 à Alice | État Attribué ; Alice le voit dans « Parc informatique » | |
| P03 | Gaël attribue une licence par poste à P01 puis tente de le réformer (API `retire`) | Refusé : libérer la licence d'abord (RG10) | |
| P04 | Gaël envoie en réparation, puis retour de réparation | En réparation, puis En stock | |
| P05 | Alice tente de créer un matériel | Refusé (403) | |
| L01 | Gaël crée une licence par utilisateur, 2 postes, avec clé | Liste : 0 / 2, clé visible | |
| L02 | Alice consulte les licences | Clé masquée | |
| L03 | Gaël attribue 2 postes puis un troisième | Le troisième est refusé | |
| L04 | Licence expirant dans 20 jours, `helpdesk_daily` | Alerte envoyée au gestionnaire | |
| L05 | Licence avec date dépassée | Badge « Expirée » | |
