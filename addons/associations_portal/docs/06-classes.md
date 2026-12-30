# Dictionnaire de données — Association member portal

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
| member | ForeignKey | oui |  | omni_associations.Member | member  |
| user | ForeignKey | non |  | auth.User | user account  |
| email | CharField | oui |  |  | courriel  |
| status | CharField | non | invited |  | statut  |
| last_login | DateTimeField | non |  |  | dernière connexion  |

Contrainte `assoc_portal_member_once`.

## PortalProfile — portal profile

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
| members | BooleanField | non | False |  | manages the members  |
| finances | BooleanField | non | False |  | manages the finances  |
| governance | BooleanField | non | False |  | manages meetings and elections  |
| life | BooleanField | non | False |  | manages association life  |
| solidarity | BooleanField | non | False |  | manages solidarity  |
| documents | BooleanField | non | False |  | manages the documents  |
| can_delegate | BooleanField | non | False |  | can delegate these rights to other members  |

Contrainte `uniq_assoc_portal_profile_code`.

## MemberRight — member right

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| member | ForeignKey | oui |  | omni_associations.Member | adhérent  |
| profile | ForeignKey | oui |  | omni_associations_portal.PortalProfile | portal profile  |
| valid_until | DateField | non |  |  | valable jusqu'au  |

Contrainte `assoc_portal_right_once`.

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
| grantor | ForeignKey | oui |  | omni_associations.Member | grantor  |
| member | ForeignKey | oui |  | omni_associations.Member | member  |
| area | CharField | oui |  |  | area  |
| valid_until | DateField | non |  |  | valable jusqu'au  |

Contrainte `assoc_portal_delegation_once`.

## MeetingReply — meeting reply

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| meeting | ForeignKey | oui |  | omni_associations.Meeting | réunion  |
| member | ForeignKey | oui |  | omni_associations.Member | adhérent  |
| intention | CharField | oui |  |  | réponse  |

Contrainte `assoc_meeting_reply_once`.

## ActivityRegistration — activity registration

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| activity | ForeignKey | oui |  | omni_associations.Activity | activité  |
| member | ForeignKey | oui |  | omni_associations.Member | adhérent  |
| status | CharField | non | registered |  | statut  |

Contrainte `assoc_activity_registration_once`.

## DuesPledge — dues pledge

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| member | ForeignKey | oui |  | omni_associations.Member | adhérent  |
| label | CharField | oui |  |  | libellé  |
| period | CharField | non | monthly |  | période  |
| amount | DecimalField | non | 0 |  | montant  |
| due_date | DateField | oui |  |  | échéance  |
| status | CharField | non | pending |  | statut  |
| status_reason | TextField | non |  |  | motif  |
| line | OneToOneField | non |  | omni_associations.DuesLine | dues line  |

Contrainte `assoc_dues_pledge_positive`.
