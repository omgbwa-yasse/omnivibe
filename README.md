# Omni

ERP modulaire open source (LGPL-3.0), suite d'ERP-Ultima. Catalogue complet : [omni-modules.md](omni-modules.md).
Choix d'architecture repris d'  et écarts assumés : [docs/ANALYSE- .md](docs/ANALYSE- .md).

## Arborescence

```
omni/              noyau Django : réglages, registre, bus d'événements, structure organisationnelle
  registry/        manifestes, graphe de dépendances, plans d'installation
  core/            Organisation, Entité, Unité, Poste, Affectation, EntityScopedModel
modules/<nom>/     un dossier par module, avec son omni_manifest.yaml
addons/<nom>/      add-ons (parent, statut, édition)
country_packs/<iso>/ packs pays
tests/
frontend/          interface web Next.js + Tailwind + Lucide + outlet-orm + i18next (voir frontend/README.md)
tools/             compilemessages.py
```

## Démarrer

Cette installation sert **13 modules** : 4 Localisation, 5 Notifications, 8 Assistant IA, 81 Omni Studio, 120 Produits et services, 121 Moteur de documents, 122 Recherche globale, 123 Import, 9 Contacts, 10 Agenda, 116 Correspondances, 12 Tâches, 14 Archivage, avec les add-ons
« Tâches de traitement », « Documents numériques », le stockage externe (S3, OneDrive/SharePoint, Google Drive, Box,
Dropbox, WebDAV) et l'antivirus ClamAV (fichier `.env`, variable `OMNI_ENABLED_MODULES`, voir `.env.example`).
Les connecteurs de stockage sont optionnels : sans configuration, les fichiers restent sur le disque du serveur.
Tâches à planifier : `notifications_purge`, `calendar_anonymise` et `audit_purge` (chaque nuit), `webhooks_retry` (toutes les 5 minutes). Courriel des notifications : `EMAIL_HOST` (voir `.env.example`).

```bash
python -m venv .venv && .venv/Scripts/activate      # Windows ; source .venv/bin/activate ailleurs
pip install -e ".[dev]"
cp .env.example .env                                # modules servis (13 par défaut ; ajouter cloud_billing pour l'édition Cloud)
python manage.py migrate
python tools/compilemessages.py                     # traductions (sans GNU gettext)
python manage.py seed_correspondence_demo           # mairie, postes, contacts, courrier — mot de passe : omni-demo
python manage.py seed_tasks_demo                    # droits et tâches
python manage.py seed_archives_demo                 # plan de classement, documents, courrier numérisé
python manage.py seed_calendar_demo                 # agendas, événements, invitations
python manage.py seed_products_demo                 # catalogue (actes, prestations, fournitures)
python manage.py seed_business_demo                 # RH, paie, recrutement, helpdesk, maintenance, terrain, juridique, qualité, flotte, audit, données perso
python manage.py runserver                          # API : http://127.0.0.1:8000/api/v1/docs
cd frontend && npm install && npm run dev           # interface : http://localhost:3000
```

Comptes de démonstration : `sg` (secrétaire général, tous les droits), `agent`, `technique`, `etatcivil`, `maire`, `admin`.
Pour tester les associations et leurs add-ons sans lancer les autres démos : `python manage.py seed_lot_demo --entity 1 --associations-only` (active aussi les 17 add-ons associatifs pour cette entité).
Le portail adhérent est accessible avec `nadia.demo` / `omni-demo` après ce seed.

Contrôles : `omni check-deps`, `pytest`, `ruff check .`, `mypy modules/correspondence omni/core`,
et côté front `npm run lint`, `npx tsc --noEmit`, `npm run format:check`.

Ou `docker compose up` : PostgreSQL, Redis, serveur web, worker Celery et planificateur (beat).

### Production

| Besoin | Mise en place |
|--------|---------------|
| Tâches planifiées | Déclarées par les modules (`scheduled_tasks:` des manifestes). Avec `REDIS_URL` : `celery -A omni worker` et `celery -A omni beat`. Sans Celery : `python manage.py omni_schedule` affiche les lignes cron à installer |
| Cache partagé | `REDIS_URL` : cache Redis commun à tous les processus (blocage de la double authentification, activation des modules, paramètres) |
| Webhooks | Avec `REDIS_URL`, livrés par le worker Celery (file durable) ; sinon en arrière-plan dans le serveur web |
| Cloisonnement en base | PostgreSQL : `python manage.py omni_rls enable`, puis `OMNI_RLS=1`. Une politique Row-Level Security par table portant une entité ; chaque requête transmet à PostgreSQL les entités de l'utilisateur. `omni_rls status` pour vérifier, `omni_rls sql` pour relire le SQL |
| Dépendances | `pip install -e ".[prod]"` (Celery, client Redis) |

### Sécurité et exploitation (noyau)

- **Double authentification** (TOTP, compatible Google / Microsoft Authenticator, FreeOTP) : menu Compte → Sécurité du compte.
  - 10 codes de secours à usage unique ; un code ne sert jamais deux fois ; blocage de 5 minutes après 5 codes erronés.
  - **Règle par organisation** (même page, administrateur de l'installation) : facultative, obligatoire pour les administrateurs, ou obligatoire pour tous. Tant que la double authentification exigée n'est pas activée, l'API ne sert que les pages de connexion et de mise en place.
- **Modules par entité** : fiche d'une entité (administrateur de l'installation). Un module désactivé pour une entité y refuse toute action, appliquée par le moteur de droits ; ses dépendances sont ajoutées automatiquement ; le noyau reste toujours actif.
- **Webhooks** : Configuration → Webhooks, voir [modules/api/README.md](modules/api/README.md).
- **Assistant IA** (module 8) : tout fournisseur, local (Ollama, vLLM, LM Studio) ou propriétaire (Anthropic, OpenAI, Mistral, Gemini) ; fournisseurs externes interdits par défaut ; écritures soumises à confirmation. Voir [modules/ai_assistant/README.md](modules/ai_assistant/README.md).
- **Omni Studio** (module 81) : modules sans code, paquets signés et publication communautaire. Voir [modules/studio/README.md](modules/studio/README.md).
- **Facturation Omni Cloud** (module 124, édition Cloud) : Stripe, Flutterwave, CinetPay, PayPal, virement. Voir [modules/cloud_billing/README.md](modules/cloud_billing/README.md).
- **Traductions** : un même texte ne peut avoir qu'une traduction (Django fusionne les catalogues). `tests/test_translations.py` échoue si deux modules traduisent différemment le même texte : utiliser un texte distinct ou `pgettext`.

### Configuration des modules (noyau)

Chaque module déclare dans son manifeste ses **paramètres** (`settings:`), ses **séquences** et ses
**contrôles de configuration** ; le noyau les sert à tous :

- `omni.core.settings.get_setting(module, clé, entity=…)` : cascade utilisateur → unité → entité →
  organisation → défaut, valeur imposée, verrouillage après usage, journal (ancienne → nouvelle valeur) ;
- `omni.core.sequences.next_number(...)` : numéros par gabarit (`CE-{ENTITY}-{YYYY}-{SEQ:5}`), sans trou ;
- `@configuration_check` : contrôles « module configuré » (C01…) ;
- `OmniReferenceModel` : base des listes de valeurs ;
- API `/api/v1/config/<module>/settings|status|sequences`, export / import YAML avec simulation ;
- écran **Configuration** (`/settings`) dans l'interface.

Chaque module est une **app Django** (`apps.py`, `models.py`, `admin.py`, `migrations/`, `tests/`),
ajoutée à `INSTALLED_APPS` dans l'ordre du graphe de dépendances.
`OMNI_ENABLED_MODULES=sales,correspondence` ne charge que ces modules, leurs dépendances et le noyau.

### Modules fondamentaux du noyau (1, 2, 3, 6)

Les modèles restent dans `omni/core` ; les modules portent services, API, paramètres, contrôles et écrans.

| Module | Écran | API | Points clés |
|--------|-------|-----|-------------|
| 1 Organisations | `/organization` | `/api/v1/org/…` | Unités (arbre, déplacement sans cycle, archivage au lieu de suppression), postes, affectations datées, intérims bornés (P01) |
| 2 Utilisateurs | `/users`, `/users/rights` | `/api/v1/users`, `/grants`, `/permissions` | Comptes (désactivation = jetons révoqués), catalogue des permissions lu dans les manifestes, on ne donne que les droits qu'on détient, droits effectifs |
| 3 Registre | `/modules/<nom>` | `/api/v1/registry/modules/<nom>` | Fiche module ; un module reste actif tant qu'un module actif en dépend |
| 6 Audit | `/audit` | `/api/v1/audit/logs`, `logs.csv`, `logins` | Journal en ajout seul (refus de modification et de suppression), journal des connexions, purge selon P01/P02 |

Analyse et règles : [docs/NOYAU-ANALYSE.md](docs/NOYAU-ANALYSE.md).

## Ajouter un module

1. Créer `modules/<nom>/` comme une app Django dont l'`AppConfig` hérite de `omni.apps.OmniModuleConfig`, avec un `omni_manifest.yaml` (`name`, `number`, `kind: module`, `version`, `requires`, `events.emits`, `permissions`).
2. Ne dépendre que de ce sans quoi le module ne peut pas fonctionner ; le reste devient un add-on.
3. Les objets métier héritent de `omni.core.models.EntityScopedModel`.
4. Communiquer avec les autres modules par événements déclarés, jamais par import direct.

## Construire un module

Le skill **omni-module-builder** impose un pipeline en 9 étapes (cadrage, activités, états, classes,
manifeste, backend, interface, tests, qualité). Exemple complet : [modules/correspondence](modules/correspondence/README.md).
Le noyau fournit ce dont chaque module a besoin : `OmniModel` (UUID, auteurs, entité), moteur de droits
(`omni.core.permissions`), journal (`omni.core.audit`), erreurs métier (`omni.core.errors`), pagination DRF.
