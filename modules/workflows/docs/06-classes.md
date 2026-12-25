# Dictionnaire de données — Workflows

Généré depuis `models.py`.


## WorkflowCategory — circuit category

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

Contrainte `uniq_wf_category_code`.

## WorkCalendar — working calendar

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| name | CharField | non | Calendrier principal |  | nom  |
| weekend_days | CharField | non | 5,6 |  | weekend days — Days off of the week, 0 = Monday … 6 = Sunday, comma separated |
| is_default | BooleanField | non | True |  | default calendar  |

## Holiday — holiday

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| calendar | ForeignKey | oui |  | omni_workflows.WorkCalendar | calendar  |
| date | DateField | oui |  |  | date  |
| label | CharField | oui |  |  | libellé  |

Contrainte `wf_holiday_unique`.

## WorkflowDefinition — circuit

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
| description | TextField | non |  |  | description  |
| category | ForeignKey | non |  | omni_workflows.WorkflowCategory | catégorie  |
| version | PositiveIntegerField | non | 1 |  | version  |
| previous | ForeignKey | non |  | omni_workflows.WorkflowDefinition | previous version  |
| form_schema | JSONField | non |  |  | form — Fields asked to the requester: [{name, label, type, required, options, sensitive}] |
| bpmn_xml | TextField | non |  |  | BPMN diagram — BPMN 2.0 export of the visual editor |
| visibility | CharField | non | all |  | visibility  |
| sla_days | PositiveIntegerField | non |  |  | target duration (working days)  |
| status | CharField | non | draft |  | statut  |
| status_reason | CharField | non |  |  | reason  |
| published_at | DateTimeField | non |  |  | published at  |
| retired_at | DateTimeField | non |  |  | retired at  |

Contrainte `wf_definition_version`.

## WorkflowStep — step

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| definition | ForeignKey | oui |  | omni_workflows.WorkflowDefinition | circuit  |
| key | SlugField | oui |  |  | key  |
| name | CharField | oui |  |  | nom  |
| order | PositiveIntegerField | non | 1 |  | order  |
| kind | CharField | non | approval |  | type  |
| assignment | CharField | non | user |  | assigned to  |
| assignee_user | ForeignKey | non |  | auth.User | person  |
| assignee_unit | ForeignKey | non |  | omni_core.Unit | unité  |
| assignee_position | ForeignKey | non |  | omni_core.Position | position  |
| external_email | CharField | non |  |  | external e-mail  |
| due_days | PositiveIntegerField | non |  |  | time allowed (working days)  |
| instructions | TextField | non |  |  | instructions  |
| checklist | JSONField | non |  |  | checklist — [{label, required}] items to tick before deciding |
| allow_delegation | BooleanField | non | True |  | delegation allowed  |

Contrainte `wf_step_key`.

## WorkflowTransition — transition

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| definition | ForeignKey | oui |  | omni_workflows.WorkflowDefinition | circuit  |
| source | ForeignKey | oui |  | omni_workflows.WorkflowStep | from  |
| target | ForeignKey | non |  | omni_workflows.WorkflowStep | to (empty = end of the circuit)  |
| outcome | CharField | non | approved |  | outcome  |
| name | CharField | non |  |  | nom  |
| condition | JSONField | non |  |  | condition — [{field, op, value}] all true; ops: eq ne gt gte lt lte in contains |
| is_default | BooleanField | non | False |  | default exit  |
| order | PositiveIntegerField | non | 1 |  | order  |

## WorkflowInstance — request

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| number | CharField | non |  |  | reference  |
| definition | ForeignKey | oui |  | omni_workflows.WorkflowDefinition | circuit  |
| subject | CharField | oui |  |  | objet  |
| data | JSONField | non |  |  | form values  |
| priority | CharField | non | normal |  | priorité  |
| requester | ForeignKey | non |  | auth.User | requester  |
| requester_unit | ForeignKey | non |  | omni_core.Unit | requester's unit  |
| source_type | CharField | non |  |  | about (type)  |
| source_id | CharField | non |  |  | about (id)  |
| source_label | CharField | non |  |  | about  |
| current_step | ForeignKey | non |  | omni_workflows.StepTask | current step  |
| due_on | DateField | non |  |  | target date  |
| status | CharField | non | draft |  | statut  |
| status_reason | CharField | non |  |  | reason  |
| submitted_at | DateTimeField | non |  |  | submitted at  |
| decided_at | DateTimeField | non |  |  | decided at  |

## StepTask — step task

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| instance | ForeignKey | oui |  | omni_workflows.WorkflowInstance | request  |
| step | ForeignKey | oui |  | omni_workflows.WorkflowStep | step  |
| order | PositiveIntegerField | non | 1 |  | rank  |
| assignee_user | ForeignKey | non |  | auth.User | assigned to  |
| assignee_unit | ForeignKey | non |  | omni_core.Unit | assigned unit  |
| acting_for | ForeignKey | non |  | auth.User | on behalf of (delegation)  |
| external_email | CharField | non |  |  | external e-mail  |
| due_on | DateField | non |  |  | échéance  |
| status | CharField | non | pending |  | statut  |
| decided_by | ForeignKey | non |  | auth.User | decided by  |
| decided_at | DateTimeField | non |  |  | decided at  |
| comment | TextField | non |  |  | comment  |
| reminders_sent | PositiveIntegerField | non | 0 |  | reminders sent  |
| escalated_at | DateTimeField | non |  |  | escalated at  |
| reminder_task_id | CharField | non |  |  | reminder task  |

## InstanceItem — piece

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| instance | ForeignKey | oui |  | omni_workflows.WorkflowInstance | request  |
| kind | CharField | non | file |  | type  |
| name | CharField | oui |  |  | nom  |
| file | FileField | non |  |  | fichier  |
| url | CharField | non |  |  | lien  |
| note | TextField | non |  |  | note  |
| mime_type | CharField | non |  |  | type  |
| size | PositiveBigIntegerField | non | 0 |  | size (bytes)  |
| sha256 | CharField | non |  |  | SHA-256  |
| version | PositiveIntegerField | non | 1 |  | version  |
| previous | ForeignKey | non |  | omni_workflows.InstanceItem | replaces  |
| is_current | BooleanField | non | True |  | current version  |
| step_key | CharField | non |  |  | added at step  |

## ChecklistItem — checklist item

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| task | ForeignKey | oui |  | omni_workflows.StepTask | step task  |
| label | CharField | oui |  |  | libellé  |
| is_required | BooleanField | non | True |  | required  |
| is_done | BooleanField | non | False |  | done  |
| done_by | ForeignKey | non |  | auth.User | done by  |
| done_at | DateTimeField | non |  |  | done at  |

## Signature — signature

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| task | ForeignKey | oui |  | omni_workflows.StepTask | step task  |
| signer | ForeignKey | oui |  | auth.User | signer  |
| status | CharField | non | pending |  | statut  |
| digest | CharField | non |  |  | digest of the pieces  |
| comment | CharField | non |  |  | comment  |
| decided_at | DateTimeField | non |  |  | decided at  |

## Watcher — watcher

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| instance | ForeignKey | oui |  | omni_workflows.WorkflowInstance | request  |
| user | ForeignKey | oui |  | auth.User | person  |

Contrainte `wf_watcher_unique`.

## InstanceEvent — journal entry

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| instance | ForeignKey | oui |  | omni_workflows.WorkflowInstance | request  |
| task | ForeignKey | non |  | omni_workflows.StepTask | step task  |
| user | ForeignKey | non |  | auth.User | by  |
| action | CharField | oui |  |  | action  |
| message | TextField | non |  |  | message  |
| at | DateTimeField | non |  |  | at  |

## Delegation — delegation

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| delegator | ForeignKey | oui |  | auth.User | absent person  |
| delegate | ForeignKey | oui |  | auth.User | replaced by  |
| starts_on | DateField | oui |  |  | from  |
| ends_on | DateField | oui |  |  | to  |
| definition | ForeignKey | non |  | omni_workflows.WorkflowDefinition | only for the circuit  |
| reason | CharField | non |  |  | reason  |
| is_active | BooleanField | non | True |  | actif  |

## ExternalToken — external link

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| task | ForeignKey | oui |  | omni_workflows.StepTask | step task  |
| email | CharField | oui |  |  | e-mail  |
| token_hash | CharField | oui |  |  | token hash  |
| expires_at | DateTimeField | oui |  |  | expires at  |
| used_at | DateTimeField | non |  |  | used at  |
| decision | CharField | non |  |  | decision  |

## Trigger — trigger

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| name | CharField | oui |  |  | nom  |
| description | TextField | non |  |  | description  |
| event | CharField | oui |  |  | événement — e.g. purchases.order.confirmed |
| mode | CharField | non | all |  | conditions  |
| conditions | JSONField | non |  |  | conditions — [{field, op, value}] on the event payload |
| unless | JSONField | non |  |  | unless — Conditions that cancel the run |
| action | CharField | non | start_workflow |  | action  |
| definition | ForeignKey | non |  | omni_workflows.WorkflowDefinition | circuit to start  |
| config | JSONField | non |  |  | action settings — subject, title, assignee_id, due_days… ({field} placeholders allowed) |
| is_enabled | BooleanField | non | True |  | enabled  |
| order | PositiveIntegerField | non | 1 |  | order  |
| version | PositiveIntegerField | non | 1 |  | version  |
| run_count | PositiveIntegerField | non | 0 |  | runs  |
| last_run_at | DateTimeField | non |  |  | last run  |

## TriggerVersion — trigger version

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| trigger | ForeignKey | oui |  | omni_workflows.Trigger | trigger  |
| version | PositiveIntegerField | oui |  |  | version  |
| snapshot | JSONField | non |  |  | snapshot  |

## TriggerRun — trigger run

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| trigger | ForeignKey | oui |  | omni_workflows.Trigger | trigger  |
| event | CharField | oui |  |  | événement  |
| object_id | CharField | non |  |  | object  |
| status | CharField | oui |  |  | result  |
| output | TextField | non |  |  | output  |
| at | DateTimeField | non |  |  | at  |
