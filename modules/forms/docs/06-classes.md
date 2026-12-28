# Dictionnaire de données — Formulaires

Généré depuis `models.py`.


## FormCategory — form category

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

Contrainte `uniq_forms_category_code`.

## Form — form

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
| category | ForeignKey | non |  | omni_forms.FormCategory | catégorie  |
| description | TextField | non |  |  | introduction  |
| slug | SlugField | non |  |  | public address — Public address: /f/<address> |
| submit_label | CharField | non | Envoyer |  | submit button  |
| success_message | CharField | non | Merci, votre réponse a bien été enregistrée. |  | thank-you message  |
| redirect_url | CharField | non |  |  | redirect after sending  |
| notify_emails | CharField | non |  |  | notify (emails, comma separated)  |
| max_submissions | PositiveIntegerField | non | 0 |  | maximum answers (0 = no limit)  |
| close_at | DateTimeField | non |  |  | closes at  |
| one_per_email | BooleanField | non | False |  | one answer per email  |
| ask_consent | BooleanField | non | True |  | ask personal-data consent  |
| consent_text | CharField | non | J'accepte que mes données soient utilisées pour traiter ma demande. |  | consent text  |
| retention_days | PositiveIntegerField | non | 0 |  | keep answers (days, 0 = module default)  |
| allowed_origins | JSONField | non |  |  | allowed websites — Empty = any website |
| target | CharField | non |  |  | send answers to — Filled by the add-ons: crm, contacts, workflows… |
| target_ref | CharField | non |  |  | target reference — e.g. the code of the workflow or of the CRM source |
| submissions_count | PositiveIntegerField | non | 0 |  | answers  |
| status | CharField | non | draft |  | statut  |
| status_reason | CharField | non |  |  | motif  |
| published_at | DateTimeField | non |  |  | published at  |

Contrainte `uniq_forms_form_code`.

## FormField — form field

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| form | ForeignKey | oui |  | omni_forms.Form | form  |
| order | PositiveIntegerField | non | 0 |  | order  |
| key | SlugField | oui |  |  | technical name  |
| label | CharField | oui |  |  | libellé  |
| kind | CharField | non | text |  | type  |
| required | BooleanField | non | False |  | required  |
| placeholder | CharField | non |  |  | placeholder  |
| help_text | CharField | non |  |  | help  |
| options | JSONField | non |  |  | choices — ["Oui", "Non"] |
| default | CharField | non |  |  | default value  |
| min_value | DecimalField | non |  |  | minimum  |
| max_value | DecimalField | non |  |  | maximum  |
| max_length | PositiveIntegerField | non | 0 |  | maximum length  |
| pattern | CharField | non |  |  | pattern (regular expression)  |
| page | PositiveSmallIntegerField | non | 1 |  | page  |
| width | CharField | non | full |  | width  |
| visible_if | JSONField | non |  |  | shown only if — {"field": "sujet", "equals": "Devis"} ou {"field": "x", "in": ["a", "b"]} |
| maps_to | CharField | non |  |  | maps to — Contact or lead field filled by this answer: name, email, phone, company… |

Contrainte `forms_field_key`.

## Submission — submission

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
| form | ForeignKey | oui |  | omni_forms.Form | form  |
| data | JSONField | non |  |  | answers  |
| email | CharField | non |  |  | courriel  |
| source | CharField | non | web |  | source  |
| page_url | CharField | non |  |  | page  |
| origin | CharField | non |  |  | website  |
| ip_hash | CharField | non |  |  | ip hash  |
| consent | BooleanField | non | False |  | consent given  |
| contact | ForeignKey | non |  | omni_contacts.Contact | contact  |
| assigned_to | ForeignKey | non |  | auth.User | handled by  |
| linked_ref | CharField | non |  |  | created record — Set by the add-ons, e.g. crm/leads/12 |
| anonymized_at | DateTimeField | non |  |  | anonymized at  |
| status | CharField | non | received |  | statut  |
| status_reason | CharField | non |  |  | motif  |
