# Approche processus, PDCA et approche par les risques

Les trois concepts qui structurent l'ISO 9001:2015. Une analyse qui traite les articles comme une liste indépendante passe à côté du système.

---

## Les sept principes de management de la qualité

Issus de l'ISO 9000:2015, ils fondent la norme sans être eux-mêmes auditables :

orientation client · leadership · implication du personnel · approche processus · amélioration · prise de décision fondée sur des preuves · management des relations avec les parties intéressées.

Utiles pour expliquer *pourquoi* une exigence existe. Jamais utilisables comme base d'un constat.

---

## L'approche processus

Comprendre et piloter des processus en interaction comme un **système**. L'enjeu est la maîtrise des interactions et des interdépendances, pas la description isolée de chaque processus — c'est aux interfaces que se produisent la plupart des défaillances.

**Éléments d'un processus.** Éléments d'entrée → activités → éléments de sortie, avec des points de surveillance et de mesure nécessaires à la maîtrise. Ces points sont spécifiques à chaque processus et varient selon les risques associés (4.4.1 c et f) : c'est là que l'approche par les risques entre concrètement dans la conception du processus.

**Ce que 4.4.1 exige pour chaque processus** — la grille à appliquer à toute fiche de processus :

| Question | Article |
|---|---|
| Quels éléments d'entrée requis, quels éléments de sortie attendus ? | 4.4.1 a |
| Quelle place dans la séquence, quelles interactions avec les autres ? | 4.4.1 b |
| Quels critères, méthodes, surveillances, mesures et indicateurs de performance ? | 4.4.1 c |
| Quelles ressources, et sont-elles disponibles ? | 4.4.1 d |
| Qui est responsable, avec quelle autorité ? | 4.4.1 e |
| Quels risques et opportunités pris en compte ? | 4.4.1 f |
| Comment le processus est-il évalué et modifié si les résultats ne suivent pas ? | 4.4.1 g |
| Comment est-il amélioré ? | 4.4.1 h |

Une fiche de processus qui ne répond pas aux huit questions est incomplète au regard de 4.4.1.

### Outils de cartographie

**Diagramme tortue** — un processus au centre, entrées à gauche, sorties à droite, et quatre questions autour : avec quoi (matériels, équipements), avec qui (compétences), comment (méthodes, procédures), combien (indicateurs). Recouvre naturellement les exigences de 4.4.1 ; c'est l'outil le plus efficace pour un audit de processus.

**SIPOC** — Fournisseurs, Entrées, Processus, Sorties, Clients. Utile pour cadrer un processus au démarrage et repérer les interfaces amont-aval.

**Cartographie générale** — trois familles : processus de management (pilotage, revue de direction, amélioration), processus de réalisation (ceux qui produisent la valeur pour le client), processus support (RH, achats, informatique, infrastructure). Les flèches entre processus valent autant que les cases : elles matérialisent les interactions exigées par 4.4.1 b.

**Piège fréquent.** Cartographier l'organigramme au lieu des processus. Un processus traverse les services ; s'il s'arrête aux frontières d'un département, c'est une fonction, pas un processus.

---

## Le cycle PDCA

Applicable à chaque processus et au SMQ dans son ensemble.

- **Planifier** — établir les objectifs du système, ses processus et les ressources nécessaires pour fournir des résultats conformes aux exigences des clients et aux politiques de l'organisme.
- **Faire** — mettre en œuvre ce qui a été planifié.
- **Vérifier** — surveiller et, le cas échéant, mesurer les processus et les produits et services obtenus, par rapport aux politiques, objectifs et exigences, et rendre compte des résultats.
- **Agir** — entreprendre les actions d'amélioration des performances, en tant que de besoin.

**Correspondance avec les articles :**

| Phase | Articles |
|---|---|
| Cadre | 4 Contexte de l'organisme, 5 Leadership |
| Planifier | 6 Planification |
| Faire | 7 Support, 8 Réalisation |
| Vérifier | 9 Évaluation des performances |
| Agir | 10 Amélioration |

Diagnostic rapide de la maturité d'un SMQ : où le cycle se rompt-il ? Le plus souvent entre Vérifier et Agir — des données abondantes, aucune décision. Parfois entre Planifier et Faire — des objectifs affichés sans moyens.

---

## L'approche par les risques

Elle permet de déterminer les facteurs susceptibles de provoquer un écart des processus et du SMQ par rapport aux résultats attendus, de mettre en place une maîtrise préventive pour limiter les effets négatifs, et d'exploiter les opportunités.

Elle remplace l'action préventive des éditions antérieures, en l'intégrant à la planification plutôt qu'en la traitant comme une procédure séparée.

**Le risque est l'effet de l'incertitude, et cet effet peut être positif ou négatif.** Un écart positif peut offrir une opportunité — mais tous les effets positifs d'un risque ne constituent pas des opportunités. Les opportunités peuvent naître d'une situation favorable : attirer des clients, développer de nouveaux produits et services, réduire les rebuts, améliorer la productivité, ouvrir de nouveaux marchés, nouer des partenariats, adopter une technologie nouvelle.

**Ce que la norme n'impose pas :** ni méthode, ni cotation, ni registre, ni conformité à l'ISO 31000. Voir `clause-requirements.md`, article 6.1.

**Ce qu'elle impose :** que les risques et opportunités soient déterminés à partir du contexte (4.1) et des parties intéressées (4.2) ; que des actions soient planifiées ; qu'elles soient intégrées aux processus du SMQ ; que leur efficacité soit évaluée ; et qu'elles soient **proportionnées à l'impact potentiel sur la conformité des produits et services**.

---

## Le fil rouge

La chaîne logique qui traverse toute la norme, et le meilleur test de cohérence d'un SMQ :

```
4.1 enjeux + 4.2 parties intéressées
        ↓
4.3 domaine d'application
        ↓
4.4 processus, avec critères et indicateurs
        ↓
6.1 risques et opportunités → actions intégrées aux processus
        ↓
6.2 objectifs qualité mesurables, déclinés aux processus
        ↓
7 ressources, compétences, informations documentées
        ↓
8 réalisation sous conditions maîtrisées
        ↓
9.1 surveillance et mesure → 9.2 audit interne → 9.3 revue de direction
        ↓
10 non-conformités, actions correctives, amélioration continue
        ↓
        retour à 4.1 : les enjeux ont-ils changé ?
```

**Le test de cohérence.** Prendre un enjeu identifié en 4.1 et le suivre jusqu'au bout : a-t-il produit un risque ou une opportunité en 6.1 ? Une action ? Cette action est-elle intégrée à un processus ? Son efficacité est-elle évaluée en 9.1.3 e) et présentée en revue de direction (9.3.2 e) ?

Prendre ensuite une non-conformité en 10.2 et remonter : a-t-elle mis à jour les risques et opportunités (10.2.1 e) ? A-t-elle modifié le SMQ si nécessaire (10.2.1 f) ?

Quand la chaîne se rompt, l'endroit de la rupture indique où porte le vrai problème — et cette information vaut davantage qu'une liste de constats article par article.
