# Module 119 — Comptabilité analytique (`analytic`)

Version 1.0.0 · module transversal · cadrage : [docs/groupe-gestion-financiere.md](../../../docs/groupe-gestion-financiere.md).

## Rôle

Répartir les charges et les produits de la comptabilité générale (module 25) entre des sections (centres de coût, projets, sites…) pour obtenir un résultat par section, sans resaisie.

**Dépendances** : 25 Comptabilité, configurée. Lecture seule des écritures validées (`interop.py`) ; aucune écriture n'est faite dans le module 25.

## Fonctionnalités

| Code | Fonctionnalité | Service | Écran |
|------|----------------|---------|-------|
| F01 | Axes analytiques (création, obligatoire ou non, archivage) | `save_axis`, `set_axis_active` | /analytic/settings |
| F02 | Sections hiérarchiques par axe, rattachables à une unité | `save_section`, `set_section_active` | /analytic/settings |
| F03 | Règles de ventilation : début de compte, journal facultatif, période, répartition en % | `save_rule`, `set_rule_active` | /analytic/settings |
| F04 | Ventilation automatique à la validation d'une écriture | `distribute_entry` (événement `journal_entry.posted`) | — |
| F04.2 | Miroir à l'extourne | `mirror_reversal` (événement `journal_entry.reversed`) | — |
| F05 | Ventilation ou reventilation manuelle d'une ligne | `reallocate` | /analytic/lines |
| F06 | Ventilation des écritures passées (module installé tard, règles ajoutées) | `rebuild` | /analytic |
| F07 | Résultat par section, cumulé sur les parents | `section_totals` | /analytic |
| F08 | Lignes restant à ventiler par axe | `unallocated` | /analytic/lines?view=todo |
| — | Proposition de ventilation (interface publique) | `distribute` | API `preview` |

## Règles de gestion

| Code | Règle |
|------|-------|
| RG01 | Une section appartient à un axe ; sa section parente est du même axe ; pas de cycle ; une section archivée ne reçoit plus de ligne ; on n'archive pas une section qui a des sous-sections actives. |
| RG02 | Les parts d'une règle ou d'une ventilation manuelle sont des sections actives de l'axe, chacune une fois, et totalisent exactement 100 %. |
| RG03 | Une ligne validée est ventilée une fois par axe : la règle active, en vigueur à la date, dont le début de compte est le plus long (puis la priorité la plus basse) s'applique. P01 limite aux comptes de charges et de produits. Sans règle, sur un axe obligatoire, la ligne va dans la section d'attente P02 ; sinon elle reste « à ventiler ». |
| RG04 | Une ligne analytique n'est jamais modifiée : une reventilation remplace toutes les lignes d'une ligne d'écriture sur un axe (journalisé : avant / après). |
| RG05 | L'extourne d'une écriture crée les lignes opposées, avec les mêmes sections ; l'écriture d'extourne n'est pas ventilée par les règles. |
| RG06 | Montant de chaque part arrondi au centime, l'écart d'arrondi sur la dernière part. |

## Paramètres et contrôles

| Code | Clé | Défaut | Effet |
|------|-----|--------|-------|
| P01 | `distribution.only_income_expense` | oui | Ne ventiler que les comptes de charges et de produits |
| P02 | `distribution.unmatched_section` | vide | Code de la section d'attente des axes obligatoires |
| C01 | — | bloquant | Au moins un axe actif avec une section |
| C02 | — | non bloquant | Au moins une règle active |

Valeurs livrées (`defaults.py`, idempotent) : axes « Centres de coût » (obligatoire), « Projets », « Sites ». Aucune section n'est inventée.

## Droits

`analytic.view_analytic` (consulter), `analytic.allocate` (ventiler), `analytic.admin` (axes, sections, règles, reprise).

## Événements

Émis : `analytic.entry_distributed`, `analytic.line_reallocated`. Consommés : `journal_entry.posted`, `journal_entry.reversed`.

## API (`/api/v1/analytic/`)

`axes`, `axes/<id>`, `sections`, `sections/<uuid>`, `rules`, `rules/<uuid>`, `lines`, `report`, `unallocated`, `journal-lines/<id>/allocate`, `rebuild`, `preview`.

## Tests

`modules/analytic/tests` (13 tests) : valeurs par défaut, RG01 à RG06, P02, extourne après reventilation, reprise idempotente, droits, cloisonnement, API.

## Hors périmètre

Clés de répartition calculées (add-on `analytic_allocation_keys`), coûts complets et standards.
