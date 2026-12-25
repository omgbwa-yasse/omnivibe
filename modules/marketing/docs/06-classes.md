# Dictionnaire de données — Marketing

Généré depuis `models.py`.


## MailingList — mailing list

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
| description | TextField | non |  |  | description  |
| is_public | BooleanField | non | True |  | shown on the preference page  |

Contrainte `mkt_list_code`.

## Subscription — subscription

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| mailing_list | ForeignKey | oui |  | omni_marketing.MailingList | list  |
| contact | ForeignKey | non |  | omni_contacts.Contact | contact  |
| lead | ForeignKey | non |  | omni_crm.Lead | lead  |
| email | CharField | non |  |  | courriel  |
| phone | CharField | non |  |  | téléphone  |
| name | CharField | non |  |  | nom  |
| source | CharField | non |  |  | source — Form, import, event… |
| consent_at | DateTimeField | non |  |  | consent given at  |
| unsubscribed_at | DateTimeField | non |  |  | unsubscribed at  |
| token | CharField | non |  |  | token  |
| status | CharField | non | subscribed |  | statut  |

## Segment — segment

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
| base | CharField | non | contacts |  | people  |
| rules | JSONField | non |  |  | rules — All must match, e.g. [{"field": "city", "op": "equals", "value": "Douala"}] |
| last_count | PositiveIntegerField | non | 0 |  | last count  |

Contrainte `mkt_segment_code`.

## Suppression — suppression

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| email | CharField | non |  |  | courriel  |
| phone | CharField | non |  |  | téléphone  |
| reason | CharField | non | unsubscribe |  | motif  |
| note | CharField | non |  |  | note  |

## MessageTemplate — message template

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
| channel | CharField | non | email |  | canal  |
| subject | CharField | non |  |  | objet  |
| body | TextField | oui |  |  | message — Variables: {{ name }}, {{ first_name }}, {{ company }}, {{ unsubscribe_url }}, {{ entity }} |

Contrainte `mkt_template_code`.

## Campaign — campaign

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
| code | SlugField | non |  |  | tracking code — UTM campaign: links leads and won deals to the campaign |
| objective | CharField | non | leads |  | objective  |
| channel | CharField | non | email |  | canal  |
| segment | ForeignKey | non |  | omni_marketing.Segment | segment  |
| mailing_list | ForeignKey | non |  | omni_marketing.MailingList | list  |
| template | ForeignKey | non |  | omni_marketing.MessageTemplate | template  |
| subject | CharField | non |  |  | objet  |
| body | TextField | non |  |  | message  |
| sender_name | CharField | non |  |  | sender name  |
| reply_to | CharField | non |  |  | reply to  |
| ab_test | BooleanField | non | False |  | A/B test  |
| subject_b | CharField | non |  |  | subject B  |
| body_b | TextField | non |  |  | message B  |
| ab_split | PositiveSmallIntegerField | non | 50 |  | share sent version B (%)  |
| ab_winner | CharField | non |  |  | winning version  |
| scheduled_at | DateTimeField | non |  |  | send at  |
| budget | DecimalField | non | 0 |  | budget  |
| owner | ForeignKey | non |  | auth.User | owner  |
| approved_by | ForeignKey | non |  | auth.User | approved by  |
| approved_at | DateTimeField | non |  |  | approved at  |
| sent_at | DateTimeField | non |  |  | sent at  |
| recipients_count | PositiveIntegerField | non | 0 |  | recipients  |
| sent_count | PositiveIntegerField | non | 0 |  | sent  |
| failed_count | PositiveIntegerField | non | 0 |  | failed  |
| opened_count | PositiveIntegerField | non | 0 |  | opened  |
| clicked_count | PositiveIntegerField | non | 0 |  | clicked  |
| unsubscribed_count | PositiveIntegerField | non | 0 |  | unsubscribed  |
| leads_count | PositiveIntegerField | non | 0 |  | leads  |
| revenue | DecimalField | non | 0 |  | revenue won  |
| cost | DecimalField | non | 0 |  | cost  |
| status | CharField | non | draft |  | statut  |
| status_reason | CharField | non |  |  | motif  |

## CampaignRecipient — campaign recipient

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| campaign | ForeignKey | oui |  | omni_marketing.Campaign | campaign  |
| contact | ForeignKey | non |  | omni_contacts.Contact | contact  |
| lead | ForeignKey | non |  | omni_crm.Lead | lead  |
| subscription | ForeignKey | non |  | omni_marketing.Subscription | subscription  |
| name | CharField | non |  |  | nom  |
| address | CharField | oui |  |  | email or phone  |
| variant | CharField | non | A |  | version  |
| token | CharField | non |  |  | token  |
| state | CharField | non | queued |  | delivery  |
| error | CharField | non |  |  | error  |
| sent_at | DateTimeField | non |  |  | sent at  |
| opened_at | DateTimeField | non |  |  | first opened at  |
| open_count | PositiveIntegerField | non | 0 |  | opens  |
| clicked_at | DateTimeField | non |  |  | first click at  |
| click_count | PositiveIntegerField | non | 0 |  | clicks  |
| unsubscribed_at | DateTimeField | non |  |  | unsubscribed at  |
| created_lead | ForeignKey | non |  | omni_crm.Lead | lead created  |

Contrainte `mkt_recipient_once`.

## TrackedLink — tracked link

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| campaign | ForeignKey | oui |  | omni_marketing.Campaign | campaign  |
| url | CharField | oui |  |  | adresse  |
| clicks | PositiveIntegerField | non | 0 |  | clicks  |

Contrainte `mkt_link_once`.

## CampaignCost — campaign cost

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| campaign | ForeignKey | oui |  | omni_marketing.Campaign | campaign  |
| label | CharField | oui |  |  | libellé  |
| on | DateField | oui |  |  | date  |
| amount | DecimalField | non | 0 |  | montant  |
| supplier | ForeignKey | non |  | omni_contacts.Contact | supplier  |

## ContentItem — contenu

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
| channel | CharField | non | facebook |  | canal  |
| campaign | ForeignKey | non |  | omni_marketing.Campaign | campaign  |
| publish_on | DateField | oui |  |  | publication date  |
| publish_time | TimeField | non |  |  | time  |
| body | TextField | non |  |  | text  |
| asset_url | CharField | non |  |  | visual or file  |
| hashtags | CharField | non |  |  | hashtags  |
| author | ForeignKey | non |  | auth.User | author  |
| reviewer | ForeignKey | non |  | auth.User | approved by  |
| approved_at | DateTimeField | non |  |  | approved at  |
| published_url | CharField | non |  |  | published at (link)  |
| reach | PositiveIntegerField | non | 0 |  | reach  |
| engagements | PositiveIntegerField | non | 0 |  | engagements  |
| status | CharField | non | idea |  | statut  |
| status_reason | CharField | non |  |  | motif  |
