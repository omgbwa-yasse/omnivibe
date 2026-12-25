# Dictionnaire de données — Historical archives portal

Généré depuis `models.py`.


## PortalAccount — portal account

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| email | CharField | oui |  |  | courriel  |
| full_name | CharField | oui |  |  | full name  |
| phone | CharField | non |  |  | téléphone  |
| category | ForeignKey | oui |  | omni_historical_archives.ReaderCategory | catégorie  |
| research_topic | CharField | non |  |  | research topic  |
| rules_accepted | BooleanField | non | False |  | reading room rules accepted  |
| password_hash | CharField | oui |  |  | password hash  |
| reader | ForeignKey | non |  | omni_historical_archives.Reader | reader card  |
| id_document | CharField | non |  |  | identity document checked  |
| token | CharField | non |  |  | token  |
| token_expires | DateTimeField | non |  |  | token expires  |
| last_login | DateTimeField | non |  |  | dernière connexion  |
| status | CharField | non | pending |  | statut  |
| status_reason | TextField | non |  |  | status reason  |

Contrainte `hap_account_email`.

## PortalRequest — portal request

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| account | ForeignKey | oui |  | omni_historical_archives_portal.PortalAccount | compte  |
| kind | CharField | non | reading |  | type  |
| unit | ForeignKey | oui |  | omni_historical_archives.DescriptionUnit | unité  |
| wanted_on | DateField | non |  |  | visit date  |
| reason | TextField | non |  |  | reason given by the reader  |
| reproduction_type | ForeignKey | non |  | omni_historical_archives.ReproductionType | reproduction  |
| pages | PositiveIntegerField | non | 1 |  | pages / views  |
| reading_request | ForeignKey | non |  | omni_historical_archives.ReadingRequest | communication  |
| reproduction | ForeignKey | non |  | omni_historical_archives.ReproductionOrder | reproduction order  |
| status | CharField | non | submitted |  | statut  |
| status_reason | TextField | non |  |  | status reason  |

## PortalPage — portal page

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| slug | SlugField | oui |  |  | adresse  |
| title | CharField | oui |  |  | titre  |
| body | TextField | non |  |  | text  |
| order | PositiveIntegerField | non | 0 |  | order  |
| published | BooleanField | non | False |  | published  |

Contrainte `hap_page_slug`.

## NewsItem — news item

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| title | CharField | oui |  |  | titre  |
| body | TextField | non |  |  | text  |
| published_on | DateField | oui |  |  | published on  |
| published | BooleanField | non | True |  | published  |

## FeaturedUnit — featured unit

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| unit | ForeignKey | oui |  | omni_historical_archives.DescriptionUnit | unité  |
| caption | CharField | non |  |  | caption  |
| order | PositiveIntegerField | non | 0 |  | order  |

Contrainte `hap_featured_unit`.

## SearchLog — search log

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| query | CharField | oui |  |  | terms  |
| filters | JSONField | non |  |  | filters  |
| results | PositiveIntegerField | oui |  |  | results  |
| searched_at | DateTimeField | non |  |  | searched at  |
