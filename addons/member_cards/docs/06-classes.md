# Dictionnaire de données — Cartes de membre

Généré depuis `models.py`.


## CardTemplate — card template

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
| source | CharField | oui |  |  | cards for  |
| layout | CharField | non | landscape |  | layout  |
| header | CharField | non |  |  | header text — Empty = name of the church, association or company. |
| footer | CharField | non |  |  | footer text  |
| back_text | TextField | non |  |  | text on the back  |
| primary_color | CharField | non | #1d4ed8 |  | main colour  |
| accent_color | CharField | non | #f59e0b |  | accent colour  |
| show_qr | BooleanField | non | True |  | QR code for checking  |
| validity_months | PositiveIntegerField | non | 12 |  | validity (months, 0 = none)  |

Contrainte `uniq_cards_template_code`.

## Card — card

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| number | CharField | non |  |  | card number  |
| template | ForeignKey | oui |  | omni_member_cards.CardTemplate | template  |
| source | CharField | oui |  |  | source  |
| record_ref | CharField | oui |  |  | record (id in the source module)  |
| holder | CharField | oui |  |  | holder  |
| title | CharField | non |  |  | title / category  |
| organisation | CharField | non |  |  | organisation  |
| member_number | CharField | non |  |  | member number  |
| details | JSONField | non |  |  | other lines  |
| issued_on | DateField | oui |  |  | issued on  |
| valid_until | DateField | non |  |  | valable jusqu'au  |
| token | CharField | non |  |  | token  |
| status | CharField | non | issued |  | statut  |
| status_reason | TextField | non |  |  | motif  |

Contrainte `cards_one_valid_card`.
