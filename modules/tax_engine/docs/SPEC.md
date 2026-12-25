# Module 26 — Moteur fiscal (`tax_engine`)

Version 1.0.0 · module transversal · cadrage : [docs/groupe-finance.md](../../../docs/groupe-finance.md).

## Rôle

Calculer les taxes d'un document (vente, achat, paie…) pour n'importe quel pays : TVA et taxes équivalentes, taxes en cascade, centimes additionnels, taxes fixes par unité, retenues à la source, régimes particuliers des tiers (exonéré, export, intracommunautaire…). Les taux sont **datés** pour suivre les lois de finances. Les taxes, groupes, régimes et substitutions par défaut viennent du **pack pays** ; l'entité peut tout créer ou modifier.

Le moteur ne stocke rien lors d'un calcul : il renvoie bases, montants et comptes. Les modules métier conservent le résultat sur leurs documents.

**Dépendances** : noyau uniquement.

## Fonctionnalités

| Code | Fonctionnalité | Service |
|------|----------------|---------|
| F01.1 | Créer une taxe et son premier taux | `create_tax` |
| F01.2 | Modifier une taxe (nom, comptes, case de déclaration) | `update_tax` |
| F01.3 | Ajouter un taux à partir d'une date | `add_rate` |
| F01.4 | Archiver ou réactiver une taxe | `archive_tax`, `restore_tax` |
| F02.1 | Créer ou redéfinir un groupe de taxes ordonné | `save_group` |
| F02.2 | Substituer ou supprimer une taxe pour un régime | `set_mapping` |
| F03 | Installer les taxes du pack (idempotent) | `install_defaults` |
| F04 | Calculer les taxes d'un document (interface publique) | `compute`, `rate_at`, `taxes_in_force` |

## Règles de gestion

| Code | Règle |
|------|-------|
| RG01 | Le taux appliqué est celui en vigueur à la date du document. |
| RG02 | Les taux d'une taxe ne se chevauchent pas : un nouveau taux clôt le précédent la veille. |
| RG03 | Une taxe « en cascade » entre dans la base des taxes suivantes ; un « pourcentage de taxe » s'applique à la taxe précédente (ex. centimes additionnels). |
| RG04 | Arrondi par ligne ou sur le total du document (P01), à l'unité mineure de la devise (ISO 4217). |
| RG05 | Prix TTC : la base est recalculée pour que base + taxes = montant saisi. |
| RG06 | Le régime du tiers substitue ou supprime des taxes. |
| RG07 | Une taxe utilisée est archivée, jamais supprimée ; une taxe archivée est refusée dans les nouveaux calculs. |
| RG08 | Une retenue à la source est déduite du total. |

## Paramètres et contrôles

| Code | Clé | Défaut |
|------|-----|--------|
| P01 | `rounding.method` | line (par ligne) |
| P02 | `prices_include_tax` | non |

C01 au moins une taxe en vigueur ; C02 (non bloquant) comptes renseignés sur les taxes à taux non nul.

## Droits, événements, API

Droits : `tax_engine.view_tax`, `tax_engine.manage_tax`. Événements : `tax.created`, `tax.updated`, `tax.rate_added`, `tax.archived`, `tax.defaults_installed`.

API (`/api/v1/tax/…`) : `taxes`, `taxes/{id}`, `taxes/{id}/rates`, `taxes/{id}/archive|restore`, `groups`, `groups/{id}`, `regimes`, `install`, `compute`.

## Interface web

`/taxes` : simulateur de calcul, liste des taxes avec historique des taux, ajout d'un taux, archivage, création.

## Tests

`tests/test_tax_engine.py` : chaque règle RG01–RG08, packs Cameroun et France, droits, API. Couverture de `services.py` : 92 %.

## Point ouvert

Les taux livrés dans les packs (Cameroun : TVA 17,5 % + CAC 10 % = 19,25 % ; France : 20 / 10 / 5,5 / 2,1 %) doivent être **vérifiés par un fiscaliste** avant la mise en production, ainsi qu'à chaque loi de finances.
