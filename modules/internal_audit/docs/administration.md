# 118 Audit interne — Guide d'administration

## Mise en service
1. Ajoutez `internal_audit` à `OMNI_ENABLED_MODULES`, puis appliquez les migrations : `python manage.py migrate`.
2. Installez les types d'audit livrés : `python manage.py internal_audit_defaults --entity <id>`. Sans `--entity`, toutes les entités sont traitées. La commande peut être relancée sans risque.
3. Planifiez la commande quotidienne `internal_audit_daily`, par exemple à 7 h.
4. Vérifiez les contrôles de configuration C01 à C04 dans **Paramètres → Audit interne**.

## Droits
| Droit | À donner à |
|-------|-----------|
| `internal_audit.manage` | Responsable de l'audit interne : plan, missions, équipes, émission et clôture des rapports, référentiels |
| `internal_audit.audit` | Auditeurs. Ils ne travaillent que sur les missions dont ils font partie de l'équipe |
| `internal_audit.view` | Direction, comité d'audit : lecture des rapports émis, pour l'entité ou pour une unité |
| `internal_audit.report` | Direction, comité d'audit : rapports R01–R04 et indicateurs |
| `internal_audit.admin` | Administrateur du module (paramètres) |

**Audités et porteurs d'actions** : ils n'ont besoin d'aucun droit. Ils voient la mission qui les concerne, et seulement après le rapport provisoire pour les constats.

**Documents de travail** : le programme de travail et ses notes ne sont visibles que de l'équipe, du responsable de l'audit et de l'administrateur.

## Paramètres
| Code | Réglage | Conseil |
|------|---------|---------|
| P01 | Format du numéro | `{TYPE}` reprend le préfixe du type, par exemple `OPS-2026-001`. Le format se verrouille après la première mission de l'année |
| P02 | Indépendance | Laisser activé. À désactiver seulement dans une petite structure où l'auditeur appartient forcément à l'unité auditée, et l'indiquer dans le rapport |
| P03 | Réponses obligatoires | Laisser activé : le rapport définitif ne part pas sans la position de la direction sur chaque constat majeur ou mineur |
| P04 | Rappels d'actions | `14,3` = deux rappels, 14 jours puis 3 jours avant l'échéance. Une action en retard est signalée chaque jour au porteur et au responsable de mission |
| P05 | Délai de réponse | Nombre de jours laissés à l'audité après le rapport provisoire |
| P06 | Vérification des actions | Activé : une action doit être vérifiée par l'auditeur avant la clôture. Désactivé : une action réalisée suffit |
| P07 | Cycle d'audit par défaut | Sert à calculer le prochain audit dû d'un domaine sans cycle propre |

## Référentiels
Ils se gèrent dans l'onglet **Référentiels**, réservé au responsable de l'audit.
- **Types d'audit** :
  - champs : préfixe, norme de référence, programme type (une question par ligne) ;
  - le programme type est copié au lancement d'une mission ; le modifier ne change pas les missions déjà lancées.
- **Univers d'audit** :
  - champs : domaines auditables, avec unité, propriétaire (audité par défaut), niveau de risque, cycle et date du dernier audit ;
  - la date du dernier audit est mise à jour à chaque rapport définitif ;
  - le rapport de couverture (onglet **Plan et univers**) classe les domaines à auditer : d'abord ceux en retard, puis par risque.

Décocher « Actif » archive un élément. Un élément déjà utilisé ne se supprime pas.

## Intégrations
- **Qualité (38)** :
  - Sur un constat majeur ou mineur, l'équipe ouvre une non-conformité à partir du rapport provisoire. L'appel passe par `create_nonconformity(source="audit", source_ref="internal_audit.finding:<id>")`.
  - L'auditeur doit avoir le droit `quality.declare`.
  - Le numéro de la non-conformité s'affiche sur le constat.
- **Notifications** : N01–N07 via la règle `internal_audit_alert`. Les titres ne contiennent jamais le texte d'un constat.
- **Tableaux de bord** : 6 indicateurs `internal_audit.*`.
- **Recherche globale** : numéro et titre des missions visibles.

## Langue
Les messages du serveur sont traduits en français (`locale/fr`). Après toute modification, lancez `python tools/compilemessages.py`.

## Configurations types
| Organisation | Réglages |
|--------------|----------|
| PME, un auditeur | P02 désactivé si besoin, P06 désactivé, cycle 36 mois |
| Groupe avec un service d'audit | Valeurs par défaut ; droits `view` par unité pour les directeurs de filiale |
| Entité certifiée ISO 9001 | Type « Qualité ISO 9001 » et non-conformités systématiques pour les constats majeurs |
