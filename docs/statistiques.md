# Application « Statistiques »

Elle regroupe les statistiques de toutes les applications métier :
- le kit vertical `omni/vertical.py` ;
- les modules sectoriels `omni/sector.py` ;
- les **modules de base** qui ont leurs propres écrans : Courrier, Tâches, RH, Présences, Paie, Maintenance, Qualité, Juridique, Comptabilité, Budgets, Recouvrement…

Les pages d'accueil des modules (`/apps/<module>`) gardent seulement la ligne d'indicateurs et un lien « Voir les statistiques → ». Le bloc « Fiches par état » a été retiré de ces pages.

## Écran `/statistics`

1. Choisir une **application**, puis un **type de fiche**. L'écran s'applique dès qu'une liste change.
2. Choisir les **filtres** proposés pour ce type de fiche :
   - recherche texte ;
   - listes de choix (état, origine…) ;
   - oui / non ;
   - périodes de dates ;
   - plages de montants.
3. Choisir le **regroupement** :
   - par état, liste de choix ou fiche liée ;
   - par mois pour une date.
4. Choisir la **mesure** : nombre de fiches, ou somme ou moyenne d'un champ numérique.
5. Lire le résultat :
   - le total des fiches retenues ;
   - le tableau groupé, avec une barre de proportion par ligne ;
   - la **liste déroulante** « Liste des fiches », qui affiche les 200 premières.
6. Exporter :
   - **Excel** ou **CSV** du résultat groupé ;
   - **Détail Excel** ou **Détail CSV** de toutes les fiches filtrées, jusqu'à 5 000.

Le CSV utilise le séparateur `;` et un BOM UTF-8, pour qu'Excel l'ouvre avec les accents.

## API

`GET /api/v1/statistics/<module>/<type de fiche>?entity=<id>`

| Paramètre | Effet |
|---|---|
| `<champ>=<valeur>` | filtre exact (choix, id de fiche liée, booléen `1`/`0`) |
| `<champ>__gte`, `<champ>__lte` | bornes d'une date ou d'un nombre |
| `q` | recherche dans les champs texte |
| `group=<champ>` | regroupement (une date est regroupée par mois) |
| `measure=count` \| `sum:<champ>` \| `avg:<champ>` | mesure ; une mesure invalide revient à `count` |
| `rows=1&limit=<n>` | les fiches au lieu des groupes |
| `format=json` \| `csv` \| `xlsx` | réponse ou fichier joint |

`GET /api/v1/statistics/<module>/_schema` décrit les types de fiche que l'utilisateur peut lire, avec leurs champs. Le format est celui des écrans `/apps`.

Droits :
- la lecture du type de fiche est nécessaire, pour l'entité demandée ;
- kit vertical : `<module>.view_<modèle>` ;
- modules sectoriels : `<module>.view` ou `<module>.manage` ;
- modules de base :
  - `<module>.view_<modèle>` quand le manifeste le déclare ;
  - sinon le droit de lecture global du module (`maintenance.view`, `accounting.view_accounting`…).
- Le périmètre du droit (entité ou unité) est appliqué, comme pour les listes.

Champs jamais exposés (ni filtre, ni regroupement, ni export) :
- les `sensitive_fields` du manifeste (identité, CNPS, banque… pour la RH) ;
- les fichiers, les données JSON ;
- les champs `*password`, `*secret` et `*token`.

Les fiches archivées sont exclues. Les filtres sur des champs inconnus sont ignorés.

Le navigateur télécharge les exports par le relais `frontend/src/app/statistics/export/route.ts`. Le jeton d'API reste sur le serveur.

## Limites

- Les indicateurs (KPI) déclarés par les modules ne sont pas recalculés avec les filtres. Ils restent sur la page d'accueil du module.
- Les champs liés servent au regroupement, pas encore au filtrage par liste.
- Pour les modules de base, les pages d'accueil gardent leurs propres tableaux de bord. Leur menu reçoit une entrée « Statistiques », qui ouvre l'app réglée sur le module.
- Non couverts : la messagerie interne, l'IA, le studio, les tableaux de bord et le moteur fiscal.
