# Dictionnaire de données — CRM

Généré depuis `models.py`.


## Territory — territory

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| code | SlugField | oui |  |  | code  |
| name | CharField | oui |  |  | nom  |
| order | PositiveIntegerField | non | 0 |  | order  |
| is_active | BooleanField | non | True |  | actif  |
| is_system | BooleanField | non | False |  | system  |
| countries | JSONField | non |  |  | countries — ISO 3166-1 codes, e.g. CM |
| cities | JSONField | non |  |  | cities  |

Contrainte `crm_territory_code`.

## SalesTeam — sales team

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| code | SlugField | oui |  |  | code  |
| name | CharField | oui |  |  | nom  |
| order | PositiveIntegerField | non | 0 |  | order  |
| is_active | BooleanField | non | True |  | actif  |
| is_system | BooleanField | non | False |  | system  |
| leader | ForeignKey | non |  | auth.User | team leader  |
| territory | ForeignKey | non |  | omni_crm.Territory | territory  |
| assignment | CharField | non | round_robin |  | assignment  |
| last_assigned | ForeignKey | non |  | auth.User | last assigned  |

Contrainte `crm_team_code`.

## TeamMember — team member

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| team | ForeignKey | oui |  | omni_crm.SalesTeam | team  |
| user | ForeignKey | oui |  | auth.User | salesperson  |
| weight | PositiveSmallIntegerField | non | 1 |  | weight — Share of leads (weighted) |
| max_open_leads | PositiveIntegerField | non | 0 |  | max open leads — 0 = no limit |
| is_active | BooleanField | non | True |  | actif  |

Contrainte `crm_team_member`.

## LeadSource — lead source

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| code | SlugField | oui |  |  | code  |
| name | CharField | oui |  |  | nom  |
| order | PositiveIntegerField | non | 0 |  | order  |
| is_active | BooleanField | non | True |  | actif  |
| is_system | BooleanField | non | False |  | system  |

Contrainte `crm_source_code`.

## LostReason — lost reason

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| code | SlugField | oui |  |  | code  |
| name | CharField | oui |  |  | nom  |
| order | PositiveIntegerField | non | 0 |  | order  |
| is_active | BooleanField | non | True |  | actif  |
| is_system | BooleanField | non | False |  | system  |

Contrainte `crm_lost_code`.

## ActivityType — activity type

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| code | SlugField | oui |  |  | code  |
| name | CharField | oui |  |  | nom  |
| order | PositiveIntegerField | non | 0 |  | order  |
| is_active | BooleanField | non | True |  | actif  |
| is_system | BooleanField | non | False |  | system  |
| default_days | PositiveSmallIntegerField | non | 2 |  | default delay (days)  |
| icon | CharField | non |  |  | icon  |

Contrainte `crm_activity_type_code`.

## ScoringRule — scoring rule

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| code | SlugField | oui |  |  | code  |
| name | CharField | oui |  |  | nom  |
| order | PositiveIntegerField | non | 0 |  | order  |
| is_active | BooleanField | non | True |  | actif  |
| is_system | BooleanField | non | False |  | system  |
| field | CharField | oui |  |  | lead field  |
| operator | CharField | non | filled |  | operator  |
| value | CharField | non |  |  | value  |
| points | SmallIntegerField | non | 10 |  | points  |

Contrainte `crm_scoring_code`.

## Pipeline — pipeline

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| code | SlugField | oui |  |  | code  |
| name | CharField | oui |  |  | nom  |
| order | PositiveIntegerField | non | 0 |  | order  |
| is_active | BooleanField | non | True |  | actif  |
| is_system | BooleanField | non | False |  | system  |
| is_default | BooleanField | non | False |  | default pipeline  |
| team | ForeignKey | non |  | omni_crm.SalesTeam | team  |
| rotting_days | PositiveSmallIntegerField | non | 0 |  | stalled after (days) — 0 = module setting P07 |

Contrainte `crm_pipeline_code`.

## Stage — stage

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| code | SlugField | oui |  |  | code  |
| name | CharField | oui |  |  | nom  |
| order | PositiveIntegerField | non | 0 |  | order  |
| is_active | BooleanField | non | True |  | actif  |
| is_system | BooleanField | non | False |  | system  |
| pipeline | ForeignKey | oui |  | omni_crm.Pipeline | pipeline  |
| kind | CharField | non | open |  | type  |
| probability | DecimalField | non | 10 |  | probability (%)  |
| rotting_days | PositiveSmallIntegerField | non | 0 |  | stalled after (days) — 0 = pipeline value |
| checklist | JSONField | non |  |  | exit checklist — Fields required to leave the stage, e.g. ["amount", "contact"] |

Contrainte `crm_stage_code`.

## Lead — lead

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| number | CharField | non |  |  | numéro  |
| title | CharField | oui |  |  | objet  |
| contact_name | CharField | non |  |  | contact name  |
| job_title | CharField | non |  |  | fonction  |
| company_name | CharField | non |  |  | company  |
| email | CharField | non |  |  | courriel  |
| phone | CharField | non |  |  | téléphone  |
| website | CharField | non |  |  | website  |
| city | CharField | non |  |  | ville  |
| country | CharField | non |  |  | pays  |
| source | ForeignKey | non |  | omni_crm.LeadSource | source  |
| campaign_ref | CharField | non |  |  | campaign — Marketing campaign code or UTM campaign |
| expected_revenue | DecimalField | non | 0 |  | expected revenue  |
| currency | CharField | non | XAF |  | devise  |
| description | TextField | non |  |  | description  |
| team | ForeignKey | non |  | omni_crm.SalesTeam | team  |
| owner | ForeignKey | non |  | auth.User | salesperson  |
| score | SmallIntegerField | non | 0 |  | score  |
| rating | CharField | non | cold |  | rating  |
| duplicate_of | ForeignKey | non |  | omni_crm.Lead | possible duplicate of  |
| contact | ForeignKey | non |  | omni_contacts.Contact | contact  |
| account | ForeignKey | non |  | omni_contacts.Contact | compte  |
| opportunity | ForeignKey | non |  | omni_crm.Opportunity | opportunity  |
| consent | BooleanField | non | False |  | marketing consent  |
| last_activity_at | DateTimeField | non |  |  | last activity  |
| status | CharField | non | new |  | statut  |
| status_reason | CharField | non |  |  | motif  |
| qualified_at | DateTimeField | non |  |  | qualified at  |
| converted_at | DateTimeField | non |  |  | converted at  |

## DuplicateCandidate — duplicate candidate

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| lead | ForeignKey | oui |  | omni_crm.Lead | lead  |
| other | ForeignKey | oui |  | omni_crm.Lead | similar lead  |
| reason | CharField | oui |  |  | match  |
| status | CharField | non | open |  | statut  |

Contrainte `crm_duplicate_pair`.

## AccountDomain — account domain

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| account | ForeignKey | oui |  | omni_contacts.Contact | compte  |
| domain | CharField | oui |  |  | domain  |

Contrainte `crm_account_domain`.

## Opportunity — opportunity

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| number | CharField | non |  |  | numéro  |
| name | CharField | oui |  |  | nom  |
| account | ForeignKey | non |  | omni_contacts.Contact | compte  |
| contact | ForeignKey | non |  | omni_contacts.Contact | contact  |
| pipeline | ForeignKey | oui |  | omni_crm.Pipeline | pipeline  |
| stage | ForeignKey | oui |  | omni_crm.Stage | stage  |
| amount | DecimalField | non | 0 |  | montant  |
| currency | CharField | non | XAF |  | devise  |
| probability | DecimalField | non | 10 |  | probability (%)  |
| weighted_amount | DecimalField | non | 0 |  | weighted amount  |
| expected_close | DateField | non |  |  | expected closing  |
| team | ForeignKey | non |  | omni_crm.SalesTeam | team  |
| owner | ForeignKey | non |  | auth.User | salesperson  |
| lead | ForeignKey | non |  | omni_crm.Lead | lead  |
| source | ForeignKey | non |  | omni_crm.LeadSource | source  |
| campaign_ref | CharField | non |  |  | campaign  |
| priority | PositiveSmallIntegerField | non | 1 |  | priorité  |
| description | TextField | non |  |  | description  |
| stage_changed_at | DateTimeField | non |  |  | in stage since  |
| next_activity_on | DateField | non |  |  | next activity  |
| is_stalled | BooleanField | non | False |  | stalled  |
| lost_reason | ForeignKey | non |  | omni_crm.LostReason | lost reason  |
| competitor | CharField | non |  |  | competitor  |
| quote | ForeignKey | non |  | omni_sales.SalesDocument | quote  |
| status | CharField | non | open |  | statut  |
| status_reason | CharField | non |  |  | motif  |
| closed_on | DateField | non |  |  | closed on  |

## OpportunityLine — opportunity line

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| opportunity | ForeignKey | oui |  | omni_crm.Opportunity | opportunity  |
| product | ForeignKey | non |  | omni_products.Product | product  |
| label | CharField | non |  |  | libellé  |
| quantity | DecimalField | non | 1 |  | quantité  |
| unit_price | DecimalField | non | 0 |  | unit price  |
| discount_percent | DecimalField | non | 0 |  | discount (%)  |
| tax_rate | DecimalField | non | 0 |  | tax rate (%)  |
| subtotal | DecimalField | non | 0 |  | subtotal  |

## StageChange — stage change

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| opportunity | ForeignKey | oui |  | omni_crm.Opportunity | opportunity  |
| from_stage | ForeignKey | non |  | omni_crm.Stage | de  |
| to_stage | ForeignKey | oui |  | omni_crm.Stage | vers  |
| days_in_stage | PositiveIntegerField | non | 0 |  | days in previous stage  |
| amount | DecimalField | non | 0 |  | amount at the move  |

## SalesTarget — sales target

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| user | ForeignKey | non |  | auth.User | salesperson  |
| team | ForeignKey | non |  | omni_crm.SalesTeam | team  |
| year | PositiveSmallIntegerField | oui |  |  | year  |
| month | PositiveSmallIntegerField | oui |  |  | month  |
| amount | DecimalField | non | 0 |  | target amount  |
| achieved | DecimalField | non | 0 |  | achieved  |

Contrainte `crm_target_period`.

## Activity — activity

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| type | ForeignKey | oui |  | omni_crm.ActivityType | type  |
| subject | CharField | oui |  |  | objet  |
| due_on | DateField | oui |  |  | échéance  |
| due_time | TimeField | non |  |  | time  |
| duration_minutes | PositiveIntegerField | non | 0 |  | duration (min)  |
| owner | ForeignKey | non |  | auth.User | assigned to  |
| lead | ForeignKey | non |  | omni_crm.Lead | lead  |
| opportunity | ForeignKey | non |  | omni_crm.Opportunity | opportunity  |
| contact | ForeignKey | non |  | omni_contacts.Contact | contact  |
| note | TextField | non |  |  | notes  |
| outcome | CharField | non |  |  | outcome  |
| enrollment | ForeignKey | non |  | omni_crm.Enrollment | sequence  |
| done_at | DateTimeField | non |  |  | done at  |
| status | CharField | non | planned |  | statut  |
| status_reason | CharField | non |  |  | motif  |

## Sequence — sequence

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| code | SlugField | oui |  |  | code  |
| name | CharField | oui |  |  | nom  |
| order | PositiveIntegerField | non | 0 |  | order  |
| is_active | BooleanField | non | True |  | actif  |
| is_system | BooleanField | non | False |  | system  |
| stop_on_reply | BooleanField | non | True |  | stop when the prospect answers  |

Contrainte `crm_sequence_code`.

## SequenceStep — sequence step

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| sequence | ForeignKey | oui |  | omni_crm.Sequence | sequence  |
| position | PositiveSmallIntegerField | non | 1 |  | step  |
| delay_days | PositiveSmallIntegerField | non | 0 |  | days after previous step  |
| activity_type | ForeignKey | oui |  | omni_crm.ActivityType | activity type  |
| subject | CharField | oui |  |  | objet  |
| template | TextField | non |  |  | message template — Variables: {{ name }}, {{ company }}, {{ owner }} |

Contrainte `crm_sequence_step`.

## Enrollment — enrollment

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| sequence | ForeignKey | oui |  | omni_crm.Sequence | sequence  |
| lead | ForeignKey | non |  | omni_crm.Lead | lead  |
| opportunity | ForeignKey | non |  | omni_crm.Opportunity | opportunity  |
| current_step | PositiveSmallIntegerField | non | 0 |  | current step  |
| next_due_on | DateField | non |  |  | next step on  |
| status | CharField | non | active |  | statut  |
| status_reason | CharField | non |  |  | motif  |

## CaptureForm — capture form

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| code | SlugField | oui |  |  | code  |
| name | CharField | oui |  |  | nom  |
| order | PositiveIntegerField | non | 0 |  | order  |
| is_active | BooleanField | non | True |  | actif  |
| is_system | BooleanField | non | False |  | system  |
| token | CharField | non |  |  | public key  |
| fields_spec | JSONField | non |  |  | fields — e.g. ["contact_name", "email", "phone", "company_name"] |
| source | ForeignKey | non |  | omni_crm.LeadSource | source  |
| team | ForeignKey | non |  | omni_crm.SalesTeam | team  |
| campaign_ref | CharField | non |  |  | campaign  |
| thanks_message | CharField | non |  |  | thank-you message  |
| allowed_origins | JSONField | non |  |  | allowed websites — Empty = any website |
| ask_consent | BooleanField | non | True |  | ask marketing consent  |
| submissions | PositiveIntegerField | non | 0 |  | submissions  |

Contrainte `crm_form_code`.

## FormSubmission — form submission

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| form | ForeignKey | oui |  | omni_crm.CaptureForm | form  |
| data | JSONField | non |  |  | data  |
| origin | CharField | non |  |  | website  |
| ip_address | GenericIPAddressField | non |  |  | Adresse IP  |
| lead | ForeignKey | non |  | omni_crm.Lead | lead  |
| rejected | CharField | non |  |  | rejected because  |
