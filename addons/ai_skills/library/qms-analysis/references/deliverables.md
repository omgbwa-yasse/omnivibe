# Livrables : structures et modèles

À lire avant de produire une matrice d'écarts, un rapport d'audit, une fiche de non-conformité ou un dossier de revue de direction.

**Sommaire :** [Matrice d'écarts](#matrice-danalyse-décarts) · [Échelle de notation](#échelle-de-notation) · [Rapport d'audit](#rapport-daudit-interne) · [Fiche de non-conformité](#fiche-de-non-conformité-et-daction-corrective) · [Revue de direction](#dossier-de-revue-de-direction) · [Fiche de processus](#fiche-de-processus)

---

## Matrice d'analyse d'écarts

Une ligne par exigence, pas par article — un article contient plusieurs exigences distinctes, et les fondre en une ligne masque les écarts.

| Colonne | Contenu |
|---|---|
| Article | Numéro précis, jusqu'à l'alinéa quand c'est pertinent (7.2 d, 9.3.2 e) |
| Exigence | Reformulation courte de ce qui est exigé |
| Applicable | Oui / Non + justification si non |
| Situation actuelle | Ce qui existe réellement — factuel |
| Preuve examinée | Document, entretien, observation. Vide = non évalué, pas conforme |
| Niveau | Voir l'échelle ci-dessous |
| Écart | Ce qui manque précisément |
| Action | Ce qu'il faut faire |
| Responsable | Rôle nommé |
| Échéance | |
| Priorité | 1 à 3 |
| Statut | À faire / En cours / Fait / Vérifié |

**En `.xlsx`** — lire d'abord le skill `xlsx`. Onglet 1 : périmètre, contexte et méthode de l'analyse. Onglet 2 : la matrice, en-tête figé, filtres actifs, validation de données sur les colonnes Niveau, Priorité et Statut. Onglet 3 : plan d'action trié par responsable et échéance. Onglet 4 : synthèse par article avec taux de conformité.

---

## Échelle de notation

Quatre niveaux, stables d'un travail à l'autre :

| Niveau | Signification |
|---|---|
| **Conforme** | L'exigence est satisfaite et la preuve existe |
| **Partiellement conforme** | Le dispositif existe mais est incomplet, non déployé partout, ou la preuve est lacunaire |
| **Non conforme** | L'exigence n'est pas satisfaite |
| **Non évalué** | Aucune preuve n'a été examinée |

« Non évalué » est un niveau à part entière, pas un aveu de faiblesse. Le fondre dans « conforme » par optimisme ou dans « non conforme » par prudence fausse également l'analyse.

Éviter les notations chiffrées (0 à 5, pourcentages de maturité) sauf demande explicite : elles donnent une apparence de mesure à un jugement qualitatif, et un taux global de conformité masque qu'une seule non-conformité majeure bloque une certification quel que soit le score d'ensemble.

---

## Rapport d'audit interne

```
1. Identification
   — périmètre, critères d'audit (articles + documents internes), dates,
     auditeurs, audités, référence du plan d'audit
2. Méthode et échantillonnage
   — sources consultées, volume et mode de sélection de l'échantillon,
     limites de l'audit
3. Synthèse
   — appréciation générale, nombre de constats par catégorie,
     points forts, points de vigilance
4. Constats
   — un par bloc : catégorie, article, exigence, preuve, écart
5. Points forts
   — dispositifs efficaces méritant d'être maintenus ou diffusés ailleurs
6. Conclusion
   — le SMQ est-il conforme, mis en œuvre efficacement et tenu à jour
     sur le périmètre audité (formulation de 9.2.1)
7. Suites attendues
   — délais de réponse, modalités de suivi
```

Les points forts ne sont pas de la politesse : ils identifient des pratiques transposables à d'autres processus, ce qui relève de 10.1.

---

## Fiche de non-conformité et d'action corrective

Structure alignée sur 10.2.1, chaque section correspondant à un alinéa.

```
RÉFÉRENCE / DATE / ÉMETTEUR
Origine : audit interne · audit externe · réclamation client ·
          contrôle · incident · autre

1. DESCRIPTION DE LA NON-CONFORMITÉ            [10.2.2 a]
   Exigence concernée (article ou exigence interne)
   Preuve / constat factuel
   Écart

2. CORRECTION IMMÉDIATE                        [10.2.1 a]
   Action de maîtrise et de correction de l'occurrence
   Prise en charge des conséquences (client informé ? produit isolé ?)
   Responsable / date

3. ANALYSE DE CAUSE                            [10.2.1 b.1, b.2]
   Méthode utilisée (5 pourquoi, Ishikawa, arbre des causes)
   Cause(s) racine(s) retenue(s)

4. EXTENSION                                   [10.2.1 b.3]
   Des non-conformités similaires existent-elles ailleurs ?
   Pourraient-elles survenir ailleurs ?
   Constat de la recherche — y compris si le résultat est négatif

5. ACTION CORRECTIVE                           [10.2.1 c]
   Action éliminant la cause
   Responsable / échéance / ressources

6. MISE À JOUR DES RISQUES ET DU SMQ           [10.2.1 e, f]
   Risques et opportunités à mettre à jour ?
   Modification du SMQ nécessaire ?

7. VÉRIFICATION D'EFFICACITÉ                   [10.2.1 d]
   Critère d'efficacité défini à l'avance
   Date de vérification (postérieure à la mise en œuvre)
   Résultat constaté
   Clôture : date / responsable
```

Les sections 4, 6 et 7 sont celles qui manquent presque toujours dans les fiches réellement utilisées en entreprise — et ce sont elles qui distinguent une action corrective d'une simple correction. Ne jamais clore une fiche sans la section 7 renseignée avec un résultat observé.

---

## Dossier de revue de direction

Ordre du jour calqué sur 9.3.2, dans l'ordre de la norme, pour que l'exhaustivité soit vérifiable :

```
ENTRÉES                                                    [9.3.2]
a) État d'avancement des actions des revues précédentes
b) Modifications des enjeux externes et internes pertinents
c) Performance et efficacité du SMQ — en TENDANCES :
   1) satisfaction client et retours des parties intéressées
   2) degré de réalisation des objectifs qualité
   3) performance des processus et conformité des produits et services
   4) non-conformités et actions correctives
   5) résultats de surveillance et de mesure
   6) résultats d'audit
   7) performances des prestataires externes
d) Adéquation des ressources
e) Efficacité des actions face aux risques et opportunités
f) Opportunités d'amélioration

SORTIES — décisions et actions relatives à :               [9.3.3]
a) opportunités d'amélioration
b) besoins de changement du SMQ
c) besoins en ressources
```

Deux points de vigilance. Le c) exige des **tendances**, pas des valeurs ponctuelles : présenter l'évolution sur plusieurs périodes. Le compte rendu doit contenir des **décisions**, pas un constat — une revue de direction sans décision tracée ne satisfait pas 9.3.3, quelle que soit la qualité des données présentées.

---

## Fiche de processus

Une fiche complète répond aux huit questions de 4.4.1 :

```
Nom du processus / Pilote
Finalité — à quoi il sert, pour qui

Éléments d'entrée          → activités →          Éléments de sortie
Fournisseurs (amont)                              Clients (aval)

Interactions — processus amont et aval, nature des échanges

Ressources : humaines, matérielles, informationnelles
Compétences requises
Responsabilités et autorités

Critères et méthodes de maîtrise
Indicateurs de performance — définition, cible, fréquence, responsable

Risques et opportunités du processus, et actions associées

Informations documentées : à tenir à jour / à conserver

Modalités d'évaluation et d'amélioration du processus
```

Adapter le niveau de détail à la criticité du processus. Une fiche de trois pages pour un processus support à faible enjeu est un coût de maintenance sans contrepartie — et devient une source de non-conformités internes dès lors qu'elle n'est plus à jour.
