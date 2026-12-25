# 37 Tableaux de bord — Référentiel métier

## Normes et références
| Référence | Élément | Couverture | Champ / fonction |
|-----------|---------|------------|------------------|
| ISO 22400-2 (KPI de production) | Définition d'un indicateur : nom, formule, unité, période, sens de l'amélioration | Oui | `Indicator.code/label/unit/direction`, `Widget.period` |
| ISO 9001 §9.1 | Surveillance, mesure, analyse, évaluation | Oui | objectifs (`target`), seuils, historique (`Snapshot`) |
| Balanced Scorecard (Kaplan & Norton) | Axes (finances, clients, processus, apprentissage) | Oui | `Indicator.domain` regroupe le catalogue |
| SMART | Indicateur mesurable, daté, avec cible | Oui | cible + période obligatoires pour les seuils |
| WCAG 2.1 AA | Graphiques accessibles | Oui | chaque graphique a sa table équivalente et un texte |

## Logiciels de référence
| Fonction |   Spreadsheet Dashboard | Metabase | Décision |
|----------|---------------------------|----------|----------|
| Tableaux par rôle | Oui | Oui (collections) | Retenue : partage entité / unité, tableau par défaut |
| Requête libre SQL | Non | Oui | Écartée : contournerait les droits Omni |
| Alertes de seuil | Non | Oui | Retenue (A07) |
| Tendance vs période précédente | Oui | Oui | Retenue (instantanés quotidiens) |
| Filtres globaux | Oui | Oui | Retenue : période et unité au niveau du tableau |

## Glossaire
| Terme | Définition | Nom technique |
|-------|------------|---------------|
| Indicateur | Mesure publiée par un module, calculée pour un utilisateur, une entité et une période | `Indicator` (registre, non stocké) |
| Tableau de bord | Page composée de widgets | `Dashboard` |
| Widget | Affichage d'un indicateur avec une forme, une période, une cible | `Widget` |
| Instantané | Valeur d'un indicateur à une date, pour la tendance | `Snapshot` |
| Alerte | Condition sur un indicateur qui notifie quand elle devient vraie | `IndicatorAlert` |
| Partage | Droit de lecture d'un tableau donné à l'entité ou à une unité | `Dashboard.visibility`, `Dashboard.unit` |

## Liste de profondeur
| Dim. | Couverture |
|------|-----------|
| D01 Référentiels | Catalogue d'indicateurs (registre), domaines, périodes |
| D02 Types | Forme du widget (kpi, trend, bar, line, table) |
| D03 Métadonnées | Exclu : les paramètres d'indicateur sont déclarés par le module qui le publie |
| D04 Entrée | Création d'un tableau, copie d'un tableau partagé, tableaux par défaut |
| D05 Vie | Modification, ordre et taille des widgets, renommage |
| D06 Physique / D07 Numérique | Exclus : aucun objet physique ni fichier |
| D08 Mouvements | Exclu |
| D09 Masse | Exclu (petits volumes) |
| D10 Sortie | Archivage du tableau, suppression du personnel |
| D11 Conformité | Calcul sous les droits du lecteur, pas de donnée personnelle stockée hors valeurs agrégées |
| D12 Organisation | Partage entité / unité, cloisonnement par entité |
| D13 Collaboration | Partage, copie |
| D14 Interopérabilité | API JSON ; export CSV d'un widget |
| D15 Publication | Exclu (pas de portail public) |
| D16 Recherche / IA | Exclu au MVP |
| D17 Pilotage | C'est l'objet du module |
| D18 Exploitation | Tâche quotidienne d'instantanés et d'alertes, valeurs par défaut idempotentes |

## Sous-domaines
| SD | Sous-domaine | Objets | Fonctions |
|----|--------------|--------|-----------|
| SD01 | Catalogue | Indicator (registre) | Lister les indicateurs que l'utilisateur peut voir, calculer une valeur |
| SD02 | Tableaux | Dashboard, Widget | Créer, partager, copier, archiver, tableau par défaut |
| SD03 | Historique | Snapshot | Instantané quotidien, tendance vs période précédente, série pour les courbes |
| SD04 | Alertes | IndicatorAlert | Seuil, notification au franchissement, sans répétition tant que la condition reste vraie |

## Test de profondeur
Domaine volontairement petit (4 classes stockées + registre) : le module **affiche** les données des autres et n'en possède pas. Toutes les dimensions sont couvertes ou exclues ci-dessus.
