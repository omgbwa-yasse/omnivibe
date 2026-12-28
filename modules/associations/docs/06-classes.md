# Dictionnaire de données — Associations

Généré depuis `models.py`.


## AssociationType — association type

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
| needs_profession | BooleanField | non | False |  | profession and order number required  |
| needs_area | BooleanField | non | False |  | neighbourhood, block and street required  |
| needs_origin | BooleanField | non | False |  | village of origin required  |
| needs_country | BooleanField | non | False |  | country of residence required  |
| companies_allowed | BooleanField | non | False |  | companies can be members  |
| is_party | BooleanField | non | False |  | political party (investitures, elected officials)  |

Contrainte `uniq_assoc_type_code`.

## MemberCategory — member category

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
| votes | BooleanField | non | True |  | voting right  |
| pays_dues | BooleanField | non | True |  | pays dues  |
| eligible | BooleanField | non | True |  | can be elected  |

Contrainte `uniq_assoc_member_category_code`.

## Office — office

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
| unique_holder | BooleanField | non | True |  | one holder at a time  |
| term_months | PositiveIntegerField | non | 24 |  | term (months)  |

Contrainte `uniq_assoc_office_code`.

## AidKind — aid kind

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
| amount | DecimalField | non | 0 |  | standard amount  |
| max_per_year | PositiveIntegerField | non | 1 |  | times per member and year  |

Contrainte `uniq_assoc_aid_kind_code`.

## Association — association

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| code | CharField | oui |  |  | code  |
| name | CharField | oui |  |  | nom  |
| acronym | CharField | non |  |  | acronym  |
| type | ForeignKey | oui |  | omni_associations.AssociationType | type  |
| legal_form | CharField | non | declared |  | legal form  |
| purpose | TextField | non |  |  | purpose  |
| founded_on | DateField | non |  |  | founded on  |
| declared_on | DateField | non |  |  | declared on  |
| receipt_number | CharField | non |  |  | declaration receipt number  |
| authority | CharField | non |  |  | authority (prefecture, ministry)  |
| headquarters | CharField | non |  |  | head office  |
| contact | ForeignKey | non |  | omni_contacts.Contact | association as a contact  |
| currency | CharField | non | XAF |  | devise  |
| status | CharField | non | draft |  | statut  |
| status_reason | TextField | non |  |  | motif  |

Contrainte `uniq_assoc_association_code`.

## Statute — statute

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| association | ForeignKey | oui |  | omni_associations.Association | association  |
| kind | CharField | non | statutes |  | type  |
| version | CharField | oui |  |  | version  |
| adopted_on | DateField | non |  |  | adopted on  |
| meeting | ForeignKey | non |  | omni_associations.Meeting | adopted by  |
| text | TextField | non |  |  | text  |
| status | CharField | non | draft |  | statut  |

## Section — section

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| association | ForeignKey | oui |  | omni_associations.Association | association  |
| parent | ForeignKey | non |  | omni_associations.Section | parent  |
| code | CharField | oui |  |  | code  |
| name | CharField | oui |  |  | nom  |
| level | CharField | non | local |  | level  |
| country | CharField | non |  |  | pays  |
| city | CharField | non |  |  | ville  |
| currency | CharField | non | XAF |  | devise  |
| remittance_rate | DecimalField | non | 0 |  | share of dues remitted to the parent (%)  |
| is_active | BooleanField | non | True |  | actif  |

Contrainte `assoc_section_code`.

## Organ — organ

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| association | ForeignKey | oui |  | omni_associations.Association | association  |
| section | ForeignKey | non |  | omni_associations.Section | section  |
| kind | CharField | oui |  |  | type  |
| name | CharField | oui |  |  | nom  |
| quorum_percent | DecimalField | non |  |  | quorum (%) — empty = module setting  |

## Member — member

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| number | CharField | non |  |  | member number  |
| association | ForeignKey | oui |  | omni_associations.Association | association  |
| section | ForeignKey | non |  | omni_associations.Section | section  |
| contact | ForeignKey | oui |  | omni_contacts.Contact | person or company  |
| category | ForeignKey | oui |  | omni_associations.MemberCategory | category  |
| sponsor | ForeignKey | non |  | omni_associations.Member | sponsor  |
| applied_on | DateField | oui |  |  | applied on  |
| admitted_on | DateField | non |  |  | admitted on  |
| card_valid_until | DateField | non |  |  | card valid until  |
| profession | CharField | non |  |  | profession  |
| order_number | CharField | non |  |  | order / licence number  |
| specialty | CharField | non |  |  | specialty  |
| employer | CharField | non |  |  | employer / firm  |
| area | CharField | non |  |  | neighbourhood  |
| block | CharField | non |  |  | block  |
| street | CharField | non |  |  | street / landmark  |
| origin_village | CharField | non |  |  | village of origin  |
| origin_division | CharField | non |  |  | division of origin  |
| country | CharField | non |  |  | country of residence  |
| status | CharField | non | applicant |  | statut  |
| status_reason | TextField | non |  |  | motif  |

Contrainte `assoc_member_number`.

Contrainte `assoc_member_once`.

## MemberTransfer — member transfer

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| member | ForeignKey | oui |  | omni_associations.Member | member  |
| from_section | ForeignKey | non |  | omni_associations.Section | from section  |
| to_section | ForeignKey | oui |  | omni_associations.Section | to section  |
| date | DateField | oui |  |  | date  |
| reason | CharField | non |  |  | motif  |

## DuesScale — dues scale

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| association | ForeignKey | oui |  | omni_associations.Association | association  |
| category | ForeignKey | oui |  | omni_associations.MemberCategory | category  |
| section | ForeignKey | non |  | omni_associations.Section | section (empty = all)  |
| period | CharField | non | yearly |  | période  |
| amount | DecimalField | non | 0 |  | montant  |
| currency | CharField | non | XAF |  | devise  |
| valid_from | DateField | oui |  |  | valable du  |

Contrainte `assoc_scale_positive`.

## DuesCall — dues call

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| association | ForeignKey | oui |  | omni_associations.Association | association  |
| section | ForeignKey | non |  | omni_associations.Section | section  |
| period | CharField | oui |  |  | période  |
| label | CharField | oui |  |  | libellé  |
| period_start | DateField | oui |  |  | period start  |
| due_date | DateField | oui |  |  | échéance  |
| expected | DecimalField | non | 0 |  | expected  |
| collected | DecimalField | non | 0 |  | collected  |
| status | CharField | non | draft |  | statut  |

## DuesLine — dues line

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| call | ForeignKey | oui |  | omni_associations.DuesCall | call  |
| member | ForeignKey | oui |  | omni_associations.Member | member  |
| amount | DecimalField | non | 0 |  | montant  |
| paid | DecimalField | non | 0 |  | paid  |
| due_date | DateField | oui |  |  | échéance  |
| status | CharField | non | open |  | statut  |

Contrainte `assoc_dues_line_once`.

## Payment — payment

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| number | CharField | non |  |  | receipt number  |
| member | ForeignKey | non |  | omni_associations.Member | member  |
| payer | CharField | non |  |  | payer (non-member)  |
| line | ForeignKey | non |  | omni_associations.DuesLine | dues line paid  |
| association | ForeignKey | oui |  | omni_associations.Association | association  |
| section | ForeignKey | non |  | omni_associations.Section | section  |
| kind | CharField | non | dues |  | type  |
| date | DateField | oui |  |  | date  |
| amount | DecimalField | non | 0 |  | montant  |
| currency | CharField | non | XAF |  | devise  |
| method | CharField | non | cash |  | method  |
| reference | CharField | non |  |  | référence  |
| status | CharField | non | recorded |  | statut  |
| status_reason | TextField | non |  |  | motif  |

Contrainte `assoc_payment_positive`.

## Meeting — meeting

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| association | ForeignKey | oui |  | omni_associations.Association | association  |
| organ | ForeignKey | oui |  | omni_associations.Organ | organ  |
| kind | CharField | non | ordinary |  | type  |
| title | CharField | oui |  |  | titre  |
| starts_at | DateTimeField | oui |  |  | date and time  |
| place | CharField | non |  |  | place  |
| agenda | TextField | oui |  |  | agenda  |
| second_call | BooleanField | non | False |  | second call (no quorum)  |
| convened_on | DateField | non |  |  | convened on  |
| voters | PositiveIntegerField | non | 0 |  | members with voting right  |
| represented | PositiveIntegerField | non | 0 |  | present or represented  |
| quorum_met | BooleanField | non | False |  | quorum met  |
| minutes | TextField | non |  |  | minutes  |
| status | CharField | non | planned |  | statut  |
| status_reason | TextField | non |  |  | motif  |

## MeetingAttendance — meeting attendance

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| meeting | ForeignKey | oui |  | omni_associations.Meeting | meeting  |
| member | ForeignKey | oui |  | omni_associations.Member | member  |
| proxy | ForeignKey | non |  | omni_associations.Member | represented by (proxy)  |

Contrainte `assoc_attendance_once`.

## Resolution — resolution

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| meeting | ForeignKey | oui |  | omni_associations.Meeting | meeting  |
| order | PositiveIntegerField | non | 1 |  | numéro  |
| title | CharField | oui |  |  | titre  |
| text | TextField | non |  |  | text  |
| majority | CharField | non | simple |  | majority  |
| votes_for | PositiveIntegerField | non | 0 |  | for  |
| votes_against | PositiveIntegerField | non | 0 |  | against  |
| abstentions | PositiveIntegerField | non | 0 |  | abstentions  |
| adopted | BooleanField | non | False |  | adopted  |

## Election — election

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| association | ForeignKey | oui |  | omni_associations.Association | association  |
| organ | ForeignKey | oui |  | omni_associations.Organ | organ  |
| meeting | ForeignKey | non |  | omni_associations.Meeting | meeting  |
| title | CharField | oui |  |  | titre  |
| date | DateField | oui |  |  | date  |
| status | CharField | non | open |  | statut  |
| status_reason | TextField | non |  |  | motif  |

## Candidacy — candidacy

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| election | ForeignKey | oui |  | omni_associations.Election | election  |
| office | ForeignKey | oui |  | omni_associations.Office | office  |
| member | ForeignKey | oui |  | omni_associations.Member | member  |
| votes | PositiveIntegerField | non | 0 |  | votes  |
| elected | BooleanField | non | False |  | elected  |

Contrainte `assoc_candidacy_once`.

## Mandate — mandate

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| organ | ForeignKey | oui |  | omni_associations.Organ | organ  |
| office | ForeignKey | oui |  | omni_associations.Office | office  |
| member | ForeignKey | oui |  | omni_associations.Member | member  |
| start | DateField | oui |  |  | de  |
| end | DateField | non |  |  | until  |
| election | ForeignKey | non |  | omni_associations.Election | election  |
| ended_on | DateField | non |  |  | ended on  |

## SolidarityRequest — solidarity request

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
| member | ForeignKey | oui |  | omni_associations.Member | member  |
| kind | ForeignKey | oui |  | omni_associations.AidKind | kind  |
| event_date | DateField | oui |  |  | date of the event  |
| beneficiary | CharField | non |  |  | beneficiary / deceased  |
| description | TextField | non |  |  | description  |
| amount_granted | DecimalField | non | 0 |  | amount granted  |
| paid_on | DateField | non |  |  | paid on  |
| status | CharField | non | submitted |  | statut  |
| status_reason | TextField | non |  |  | motif  |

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
| association | ForeignKey | oui |  | omni_associations.Association | association  |
| section | ForeignKey | non |  | omni_associations.Section | section  |
| kind | CharField | non | activity |  | type  |
| title | CharField | oui |  |  | titre  |
| description | TextField | non |  |  | description  |
| place | CharField | non |  |  | place  |
| start | DateField | oui |  |  | début  |
| end | DateField | non |  |  | fin  |
| budget | DecimalField | non | 0 |  | budget  |
| spent | DecimalField | non | 0 |  | spent  |
| participants | PositiveIntegerField | non | 0 |  | participants  |
| status | CharField | non | planned |  | statut  |

## CashEntry — cash entry

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| association | ForeignKey | oui |  | omni_associations.Association | association  |
| section | ForeignKey | non |  | omni_associations.Section | section  |
| date | DateField | oui |  |  | date  |
| kind | CharField | oui |  |  | type  |
| category | CharField | oui |  |  | catégorie  |
| label | CharField | oui |  |  | libellé  |
| amount | DecimalField | non | 0 |  | montant  |
| currency | CharField | non | XAF |  | devise  |
| activity | ForeignKey | non |  | omni_associations.Activity | activity  |
| payment | OneToOneField | non |  | omni_associations.Payment | payment  |

Contrainte `assoc_cash_positive`.

## Remittance — remittance

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| section | ForeignKey | oui |  | omni_associations.Section | section  |
| parent | ForeignKey | oui |  | omni_associations.Section | parent  |
| period_start | DateField | oui |  |  | de  |
| period_end | DateField | oui |  |  | until  |
| base | DecimalField | non | 0 |  | dues collected  |
| rate | DecimalField | non | 0 |  | rate (%)  |
| amount | DecimalField | non | 0 |  | amount due  |
| paid_on | DateField | non |  |  | paid on  |
| status | CharField | non | due |  | statut  |

## LegalFiling — legal filing

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| association | ForeignKey | oui |  | omni_associations.Association | association  |
| kind | CharField | oui |  |  | type  |
| authority | CharField | oui |  |  | authority  |
| due_on | DateField | non |  |  | échéance  |
| filed_on | DateField | non |  |  | filed on  |
| reference | CharField | non |  |  | reference / receipt  |
| notes | TextField | non |  |  | notes  |
| status | CharField | non | todo |  | statut  |

## TontineLink — tontine link

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| association | ForeignKey | oui |  | omni_associations.Association | association  |
| section | ForeignKey | non |  | omni_associations.Section | section  |
| tontine_ref | CharField | oui |  |  | tontine (id in the tontines module)  |
| label | CharField | oui |  |  | libellé  |

Contrainte `assoc_tontine_once`.

## Investiture — investiture

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| association | ForeignKey | oui |  | omni_associations.Association | association  |
| member | ForeignKey | oui |  | omni_associations.Member | member  |
| ballot | CharField | oui |  |  | election  |
| year | PositiveIntegerField | oui |  |  | year  |
| constituency | CharField | oui |  |  | constituency / council  |
| list_position | PositiveIntegerField | non |  |  | position on the list  |
| running_mate | BooleanField | non | False |  | substitute  |
| primary_votes | PositiveIntegerField | non | 0 |  | votes at the primary  |
| status | CharField | non | proposed |  | statut  |
| status_reason | TextField | non |  |  | motif  |

## ElectedOfficial — elected official

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| member | ForeignKey | oui |  | omni_associations.Member | member  |
| investiture | ForeignKey | non |  | omni_associations.Investiture | investiture  |
| office | CharField | oui |  |  | office  |
| body | CharField | oui |  |  | council / assembly  |
| start | DateField | oui |  |  | de  |
| end | DateField | non |  |  | until  |
