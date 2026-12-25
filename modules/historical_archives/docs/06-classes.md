# Dictionnaire de données — Historical archives

Généré depuis `models.py`.


## DescriptionLevel — description level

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
| rank | PositiveSmallIntegerField | non | 1 |  | rank — 1 = fonds; a child has a higher rank |

Contrainte `ha_level_code`.

## MediumType — medium type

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
| family | CharField | non | paper |  | family  |
| holds_data | BooleanField | non | False |  | holds data to extract — CD, tape, floppy…: the content must be copied to digital storage |
| lifespan_years | PositiveSmallIntegerField | non |  |  | estimated lifespan (years)  |
| temperature_min | DecimalField | non |  |  | min temperature (°C)  |
| temperature_max | DecimalField | non |  |  | max temperature (°C)  |
| humidity_min | PositiveSmallIntegerField | non |  |  | min relative humidity (%)  |
| humidity_max | PositiveSmallIntegerField | non |  |  | max relative humidity (%)  |
| reader_required | CharField | non |  |  | playback equipment  |
| reader_available | BooleanField | non | True |  | playback equipment available  |
| obsolescence_risk | CharField | non | low |  | obsolescence risk  |
| migration_target | CharField | non |  |  | migration target — Format or carrier the content is migrated to |

Contrainte `ha_medium_code`.

## AccessRule — access rule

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
| delay_years | PositiveSmallIntegerField | non | 0 |  | delay (years)  |
| basis | CharField | non | end |  | counted from  |
| legal_reference | CharField | non |  |  | legal reference  |

Contrainte `ha_access_code`.

## IndexTerm — index term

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
| kind | CharField | non | subject |  | type  |
| broader | ForeignKey | non |  | omni_historical_archives.IndexTerm | broader term  |
| alt_labels | CharField | non |  |  | alternative labels — Separated by ; |
| scope_note | TextField | non |  |  | scope note  |
| uri | CharField | non |  |  | URI  |

Contrainte `ha_term_code`.

## ContainerType — container type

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
| width_cm | DecimalField | non |  |  | width (cm)  |
| depth_cm | DecimalField | non |  |  | depth (cm)  |
| height_cm | DecimalField | non |  |  | height (cm)  |
| linear_m | DecimalField | non | 0.1 |  | shelf length taken (m)  |

Contrainte `ha_ctype_code`.

## FileFormat — file format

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
| puid | CharField | non |  |  | PRONOM identifier  |
| mime_type | CharField | non |  |  | MIME type  |
| extensions | CharField | non |  |  | extensions — Separated by , |
| preservation_risk | CharField | non | low |  | preservation risk  |
| is_preferred | BooleanField | non | False |  | preferred for preservation  |
| migrate_to | ForeignKey | non |  | omni_historical_archives.FileFormat | migrate to  |

Contrainte `ha_format_code`.

## ReaderCategory — reader category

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
| daily_limit | PositiveSmallIntegerField | non | 10 |  | requests per day  |
| may_reproduce | BooleanField | non | True |  | may order reproductions  |

Contrainte `ha_readercat_code`.

## TreatmentType — treatment type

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

Contrainte `ha_treatment_code`.

## ReproductionType — reproduction type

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
| unit_price | DecimalField | non | 0 |  | unit price  |

Contrainte `ha_repro_code`.

## Creator — creator

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| identifier | CharField | oui |  |  | identifier  |
| kind | CharField | non | corporate |  | type of entity  |
| name | CharField | oui |  |  | authorized form of name  |
| other_names | CharField | non |  |  | other forms of name  |
| dates_of_existence | CharField | non |  |  | dates of existence  |
| history | TextField | non |  |  | history  |
| places | CharField | non |  |  | places  |
| legal_status | CharField | non |  |  | legal status  |
| functions | TextField | non |  |  | functions, occupations and activities  |
| mandates | TextField | non |  |  | mandates / sources of authority  |
| internal_structure | TextField | non |  |  | internal structures / genealogy  |
| contact | ForeignKey | non |  | omni_contacts.Contact | contact  |
| sources | TextField | non |  |  | sources  |

Contrainte `ha_creator_ident`.

## CreatorRelation — creator relation

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| creator | ForeignKey | oui |  | omni_historical_archives.Creator | creator  |
| related | ForeignKey | oui |  | omni_historical_archives.Creator | related creator  |
| kind | CharField | oui |  |  | category of relationship  |
| description | CharField | non |  |  | description  |
| dates | CharField | non |  |  | dates of the relationship  |

## Building — building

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
| address | CharField | non |  |  | adresse  |

Contrainte `ha_building_code`.

## Room — room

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
| building | ForeignKey | oui |  | omni_historical_archives.Building | building  |
| floor | CharField | non |  |  | floor  |
| kind | CharField | non | store |  | type  |
| temperature_target | DecimalField | non |  |  | target temperature (°C)  |
| humidity_target | PositiveSmallIntegerField | non |  |  | target relative humidity (%)  |

Contrainte `ha_room_code`.

## Shelf — shelf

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
| room | ForeignKey | oui |  | omni_historical_archives.Room | room  |
| bays | PositiveSmallIntegerField | non | 1 |  | bays  |
| shelves_per_bay | PositiveSmallIntegerField | non | 5 |  | shelves per bay  |
| length_m | DecimalField | non | 0 |  | length (linear m)  |

Contrainte `ha_shelf_code`.

## Container — container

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
| barcode | CharField | non |  |  | code-barres  |
| container_type | ForeignKey | oui |  | omni_historical_archives.ContainerType | container type  |
| shelf | ForeignKey | non |  | omni_historical_archives.Shelf | shelf  |
| bay | PositiveSmallIntegerField | non |  |  | bay  |
| level | PositiveSmallIntegerField | non |  |  | shelf level  |
| position | PositiveSmallIntegerField | non |  |  | position  |
| accession | ForeignKey | non |  | omni_historical_archives.Accession | accession  |
| status | CharField | non | in_place |  | statut  |

Contrainte `ha_container_code`.

## EnvironmentReading — environment reading

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| room | ForeignKey | oui |  | omni_historical_archives.Room | room  |
| measured_at | DateTimeField | oui |  |  | measured at  |
| temperature | DecimalField | oui |  |  | temperature (°C)  |
| humidity | PositiveSmallIntegerField | oui |  |  | relative humidity (%)  |
| out_of_range | BooleanField | non | False |  | out of range  |

## Accession — accession

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| number | CharField | non |  |  | number  |
| method | CharField | non | transfer |  | method of acquisition  |
| date | DateField | oui |  |  | date of entry  |
| source | ForeignKey | non |  | omni_contacts.Contact | source (donor, depositor, service)  |
| creator | ForeignKey | non |  | omni_historical_archives.Creator | creator  |
| title | CharField | oui |  |  | titre  |
| description | TextField | non |  |  | summary of contents  |
| date_range | CharField | non |  |  | dates  |
| extent_linear_m | DecimalField | non | 0 |  | extent (linear m)  |
| extent_items | PositiveIntegerField | non | 0 |  | extent (items)  |
| extent_mb | DecimalField | non | 0 |  | digital extent (MB)  |
| agreement_signed | BooleanField | non | False |  | agreement / deed signed  |
| conditions | TextField | non |  |  | conditions set by the source  |
| deposit_until | DateField | non |  |  | deposit until  |
| price | DecimalField | non | 0 |  | price  |
| status | CharField | non | draft |  | statut  |
| status_reason | TextField | non |  |  | status reason  |
| received_at | DateTimeField | non |  |  | received at  |
| processed_at | DateTimeField | non |  |  | processed at  |

## TransferSlip — transfer slip

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| number | CharField | non |  |  | number  |
| source | CharField | non | manual |  | origin  |
| service | CharField | oui |  |  | transferring service  |
| creator | ForeignKey | non |  | omni_historical_archives.Creator | creator  |
| accession | ForeignKey | non |  | omni_historical_archives.Accession | accession  |
| parent_unit | ForeignKey | non |  | omni_historical_archives.DescriptionUnit | integrate under  |
| proposed_on | DateField | oui |  |  | proposed on  |
| notes | TextField | non |  |  | notes  |
| status | CharField | non | proposed |  | statut  |
| status_reason | TextField | non |  |  | status reason  |
| received_at | DateTimeField | non |  |  | received at  |
| received_by | ForeignKey | non |  | auth.User | received by  |
| checked_at | DateTimeField | non |  |  | checked at  |
| checked_by | ForeignKey | non |  | auth.User | checked by  |
| accepted_at | DateTimeField | non |  |  | accepted at  |
| accepted_by | ForeignKey | non |  | auth.User | accepted by  |
| integrated_at | DateTimeField | non |  |  | integrated at  |
| integrated_by | ForeignKey | non |  | auth.User | integrated by  |

## TransferLine — transfer line

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| slip | ForeignKey | oui |  | omni_historical_archives.TransferSlip | slip  |
| title | CharField | oui |  |  | titre  |
| date_range | CharField | non |  |  | dates  |
| date_end | DateField | non |  |  | end date  |
| medium_type | ForeignKey | non |  | omni_historical_archives.MediumType | carrier  |
| quantity | PositiveIntegerField | non | 1 |  | quantity  |
| box_ref | CharField | non |  |  | box reference  |
| source_document | CharField | non |  |  | record in module 14  |
| filename | CharField | non |  |  | file name  |
| mime_type | CharField | non |  |  | MIME type  |
| size | PositiveBigIntegerField | non |  |  | size (bytes)  |
| expected_sha256 | CharField | non |  |  | expected SHA-256  |
| received_sha256 | CharField | non |  |  | received SHA-256  |
| storage_ref | CharField | non |  |  | storage ref  |
| provider | CharField | non |  |  | provider  |
| fixity | CharField | non | pending |  | fixity check  |
| unit | ForeignKey | non |  | omni_historical_archives.DescriptionUnit | unit created  |

## DescriptionUnit — description unit

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| reference_code | CharField | oui |  |  | reference code  |
| title | CharField | oui |  |  | titre  |
| date_text | CharField | non |  |  | dates  |
| date_start | DateField | non |  |  | start date  |
| date_end | DateField | non |  |  | end date  |
| level | ForeignKey | oui |  | omni_historical_archives.DescriptionLevel | level of description  |
| parent | ForeignKey | non |  | omni_historical_archives.DescriptionUnit | parent unit  |
| extent | CharField | non |  |  | extent and medium  |
| extent_linear_m | DecimalField | non | 0 |  | extent (linear m)  |
| creator | ForeignKey | non |  | omni_historical_archives.Creator | name of creator  |
| admin_history | TextField | non |  |  | administrative / biographical history  |
| archival_history | TextField | non |  |  | archival history  |
| accession | ForeignKey | non |  | omni_historical_archives.Accession | immediate source of acquisition  |
| scope_content | TextField | non |  |  | scope and content  |
| appraisal | TextField | non |  |  | appraisal, destruction and scheduling  |
| accruals | TextField | non |  |  | accruals  |
| arrangement | TextField | non |  |  | system of arrangement  |
| access_rule | ForeignKey | non |  | omni_historical_archives.AccessRule | conditions governing access  |
| access_note | TextField | non |  |  | access note  |
| open_on | DateField | non |  |  | open to the public on  |
| reference_date | DateField | non |  |  | birth or death date for the access delay  |
| reproduction_conditions | TextField | non |  |  | conditions governing reproduction  |
| language | CharField | non |  |  | language / scripts  |
| physical_characteristics | TextField | non |  |  | physical characteristics and technical requirements  |
| finding_aids | TextField | non |  |  | finding aids  |
| originals_location | TextField | non |  |  | existence and location of originals  |
| copies_location | TextField | non |  |  | existence and location of copies  |
| related_units | TextField | non |  |  | related units of description  |
| publication_note | TextField | non |  |  | publication note  |
| note | TextField | non |  |  | note  |
| archivist_note | TextField | non |  |  | archivist's note  |
| rules | CharField | non | ISAD(G) 2e éd. |  | rules or conventions  |
| description_date | DateField | non |  |  | date of description  |
| personal_data | BooleanField | non | False |  | contains personal data  |
| container | ForeignKey | non |  | omni_historical_archives.Container | container  |
| order | PositiveIntegerField | non | 0 |  | order  |
| status | CharField | non | draft |  | statut  |
| status_reason | TextField | non |  |  | status reason  |

Contrainte `ha_unit_ref`.

## UnitIndex — unit index

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| unit | ForeignKey | oui |  | omni_historical_archives.DescriptionUnit | unit  |
| term | ForeignKey | oui |  | omni_historical_archives.IndexTerm | term  |

Contrainte `ha_unit_term`.

## Carrier — carrier

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| unit | ForeignKey | oui |  | omni_historical_archives.DescriptionUnit | unit  |
| medium_type | ForeignKey | oui |  | omni_historical_archives.MediumType | carrier type  |
| label | CharField | non |  |  | libellé  |
| barcode | CharField | non |  |  | code-barres  |
| quantity | PositiveIntegerField | non | 1 |  | quantity  |
| container | ForeignKey | non |  | omni_historical_archives.Container | container  |
| is_original | BooleanField | non | True |  | original  |
| made_year | PositiveSmallIntegerField | non |  |  | year of manufacture or recording  |
| brand | CharField | non |  |  | brand / reference  |
| capacity | CharField | non |  |  | capacity / duration  |
| condition | CharField | non | good |  | condition  |
| extraction | CharField | non | na |  | extraction  |
| extracted_at | DateTimeField | non |  |  | extracted at  |
| location_status | CharField | non | in_place |  | whereabouts  |

## DigitalObject — digital object

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| unit | ForeignKey | oui |  | omni_historical_archives.DescriptionUnit | unit  |
| carrier | ForeignKey | non |  | omni_historical_archives.Carrier | extracted from  |
| derived_from | ForeignKey | non |  | omni_historical_archives.DigitalObject | derived from  |
| origin | CharField | non | born |  | origin  |
| role | CharField | non | master |  | role  |
| filename | CharField | oui |  |  | file name  |
| mime_type | CharField | non |  |  | MIME type  |
| file_format | ForeignKey | non |  | omni_historical_archives.FileFormat | format  |
| size | PositiveBigIntegerField | non | 0 |  | size (bytes)  |
| sha256 | CharField | oui |  |  | SHA-256  |
| provider | CharField | non | local |  | storage  |
| storage_ref | CharField | non |  |  | storage ref  |
| fixity_checked_at | DateTimeField | non |  |  | last fixity check  |
| fixity_ok | BooleanField | non |  |  | fixity verified  |
| views | PositiveIntegerField | non | 0 |  | consultations  |

## FixityCheck — fixity check

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| digital_object | ForeignKey | oui |  | omni_historical_archives.DigitalObject | digital object  |
| checked_at | DateTimeField | oui |  |  | checked at  |
| ok | BooleanField | oui |  |  | conform  |
| found_sha256 | CharField | non |  |  | SHA-256 found  |
| message | CharField | non |  |  | message  |

## PreservationAction — preservation action

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| source | ForeignKey | non |  | omni_historical_archives.DigitalObject | source file  |
| carrier | ForeignKey | non |  | omni_historical_archives.Carrier | source carrier  |
| target_format | ForeignKey | non |  | omni_historical_archives.FileFormat | target format  |
| planned_on | DateField | oui |  |  | planned on  |
| tool | CharField | non |  |  | tool / equipment  |
| result | ForeignKey | non |  | omni_historical_archives.DigitalObject | resulting file  |
| status | CharField | non | planned |  | statut  |
| status_reason | TextField | non |  |  | status reason  |
| done_at | DateTimeField | non |  |  | done at  |

## ConditionReport — condition report

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| carrier | ForeignKey | oui |  | omni_historical_archives.Carrier | carrier  |
| date | DateField | oui |  |  | date  |
| condition | CharField | oui |  |  | condition  |
| damage | CharField | non |  |  | damage observed — Mould, insects, tears, acidity, vinegar syndrome, delamination, binder hydrolysis (sticky shed), scratches, oxidation… |
| priority | CharField | non | low |  | priority  |
| recommendation | TextField | non |  |  | recommended treatment  |
| surveyor | CharField | non |  |  | surveyor  |

## Treatment — treatment

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| carrier | ForeignKey | oui |  | omni_historical_archives.Carrier | carrier  |
| treatment_type | ForeignKey | oui |  | omni_historical_archives.TreatmentType | treatment  |
| report | ForeignKey | non |  | omni_historical_archives.ConditionReport | condition report  |
| conservator | CharField | non |  |  | conservator  |
| start | DateField | non |  |  | start  |
| end | DateField | non |  |  | end  |
| description | TextField | non |  |  | description of the treatment  |
| cost | DecimalField | non | 0 |  | cost  |
| condition_after | CharField | non |  |  | condition after  |
| status | CharField | non | planned |  | statut  |
| status_reason | TextField | non |  |  | status reason  |

## Reader — reader

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| card_number | CharField | non |  |  | card number  |
| contact | ForeignKey | oui |  | omni_contacts.Contact | person  |
| category | ForeignKey | oui |  | omni_historical_archives.ReaderCategory | catégorie  |
| id_document | CharField | non |  |  | identity document checked  |
| research_topic | CharField | non |  |  | research topic  |
| valid_until | DateField | oui |  |  | valid until  |
| rules_accepted | BooleanField | non | False |  | reading room rules accepted  |
| status | CharField | non | active |  | statut  |
| status_reason | TextField | non |  |  | status reason  |

## ReadingRequest — reading request

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| number | CharField | non |  |  | number  |
| reader | ForeignKey | oui |  | omni_historical_archives.Reader | reader  |
| unit | ForeignKey | oui |  | omni_historical_archives.DescriptionUnit | unit  |
| carrier | ForeignKey | non |  | omni_historical_archives.Carrier | carrier  |
| wanted_on | DateField | oui |  |  | wanted on  |
| surrogate_only | BooleanField | non | False |  | copy only (original too fragile)  |
| derogation | BooleanField | non | False |  | access by derogation  |
| derogation_ref | CharField | non |  |  | derogation reference  |
| status | CharField | non | requested |  | statut  |
| status_reason | TextField | non |  |  | status reason  |
| approved_by | ForeignKey | non |  | auth.User | approved by  |
| delivered_at | DateTimeField | non |  |  | delivered at  |
| due_back | DateTimeField | non |  |  | due back  |
| returned_at | DateTimeField | non |  |  | returned at  |

## ReproductionOrder — reproduction order

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| number | CharField | non |  |  | number  |
| reader | ForeignKey | oui |  | omni_historical_archives.Reader | reader  |
| unit | ForeignKey | oui |  | omni_historical_archives.DescriptionUnit | unit  |
| reproduction_type | ForeignKey | oui |  | omni_historical_archives.ReproductionType | type  |
| pages | PositiveIntegerField | non | 1 |  | pages / views  |
| purpose | CharField | non |  |  | purpose  |
| amount | DecimalField | non | 0 |  | amount  |
| status | CharField | non | requested |  | statut  |
| status_reason | TextField | non |  |  | status reason  |

## ExhibitionLoan — exhibition loan

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| number | CharField | non |  |  | number  |
| borrower | ForeignKey | oui |  | omni_contacts.Contact | borrower  |
| purpose | CharField | oui |  |  | exhibition / purpose  |
| start | DateField | oui |  |  | start  |
| end | DateField | oui |  |  | end  |
| insured_value | DecimalField | non | 0 |  | insured value (nail to nail)  |
| agreement_signed | BooleanField | non | False |  | loan agreement signed  |
| status | CharField | non | requested |  | statut  |
| status_reason | TextField | non |  |  | status reason  |

## LoanItem — loan item

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| loan | ForeignKey | oui |  | omni_historical_archives.ExhibitionLoan | loan  |
| carrier | ForeignKey | oui |  | omni_historical_archives.Carrier | carrier  |
| condition_out | CharField | non |  |  | condition when lent  |
| condition_back | CharField | non |  |  | condition on return  |

Contrainte `ha_loan_carrier`.

## Cart — cart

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
| owner | ForeignKey | non |  | auth.User | owner  |
| is_public | BooleanField | non | False |  | shared  |

## CartEntry — cart entry

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| cart | ForeignKey | oui |  | omni_historical_archives.Cart | cart  |
| unit | ForeignKey | non |  | omni_historical_archives.DescriptionUnit | unit  |
| carrier | ForeignKey | non |  | omni_historical_archives.Carrier | carrier  |
| container | ForeignKey | non |  | omni_historical_archives.Container | container  |

## Weeding — weeding

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| number | CharField | non |  |  | number  |
| accession | ForeignKey | oui |  | omni_historical_archives.Accession | accession  |
| description | TextField | oui |  |  | material to eliminate  |
| extent_linear_m | DecimalField | non | 0 |  | extent (linear m)  |
| justification | TextField | oui |  |  | justification  |
| visa_authority | CharField | non |  |  | visa authority  |
| visa_reference | CharField | non |  |  | visa reference  |
| status | CharField | non | proposed |  | statut  |
| status_reason | TextField | non |  |  | status reason  |
| done_at | DateTimeField | non |  |  | destroyed at  |
