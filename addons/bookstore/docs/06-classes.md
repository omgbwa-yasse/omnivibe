# Dictionnaire de données — Librairie-papeterie

Généré depuis `models.py`.


## Genre — genre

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

Contrainte `uniq_bookstore_genre_code`.

## SchoolLevel — school level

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

Contrainte `uniq_bookstore_level_code`.

## Publisher — publisher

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
| country | CharField | non |  |  | pays  |
| isbn_prefix | CharField | non |  |  | ISBN publisher prefix  |
| supplier | ForeignKey | non |  | omni_contacts.Contact | distributor / supplier  |

## Author — author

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
| country | CharField | non |  |  | pays  |
| notes | TextField | non |  |  | biography  |

## Book — book

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| product | OneToOneField | oui |  | omni_products.Product | product  |
| isbn | CharField | non |  |  | ISBN  |
| title | CharField | oui |  |  | titre  |
| subtitle | CharField | non |  |  | subtitle  |
| publisher | ForeignKey | non |  | omni_bookstore.Publisher | publisher  |
| collection | CharField | non |  |  | collection  |
| year | PositiveSmallIntegerField | non |  |  | publication year  |
| edition | CharField | non |  |  | edition  |
| language | CharField | non | fr |  | langue  |
| pages | PositiveIntegerField | non |  |  | pages  |
| genre | ForeignKey | non |  | omni_bookstore.Genre | genre  |
| level | ForeignKey | non |  | omni_bookstore.SchoolLevel | school level  |
| on_consignment | BooleanField | non | False |  | on sale or return (dépôt)  |

Contrainte `bookstore_isbn`.

## BookAuthor — book author

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| book | ForeignKey | oui |  | omni_bookstore.Book | book  |
| author | ForeignKey | oui |  | omni_bookstore.Author | author  |
| role | CharField | non | author |  | role  |

Contrainte `bookstore_book_author`.

## SchoolList — school list

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| school | ForeignKey | oui |  | omni_contacts.Contact | school  |
| level | ForeignKey | oui |  | omni_bookstore.SchoolLevel | level  |
| school_year | CharField | oui |  |  | school year — 2026-2027 |
| notes | TextField | non |  |  | notes  |
| status | CharField | non | draft |  | statut  |

Contrainte `bookstore_school_list`.

## SchoolListItem — school list item

| Champ | Type | Obligatoire | Défaut | Relation | Description |
|---|---|---|---|---|---|
| id | BigAutoField | non |  |  | ID  |
| entity | ForeignKey | oui |  | omni_core.Entity | entity  |
| created_at | DateTimeField | non |  |  | created at  |
| updated_at | DateTimeField | non |  |  | updated at  |
| created_by | ForeignKey | non |  | auth.User | created by  |
| updated_by | ForeignKey | non |  | auth.User | updated by  |
| archived_at | DateTimeField | non |  |  | archivé le  |
| list | ForeignKey | oui |  | omni_bookstore.SchoolList | list  |
| product | ForeignKey | oui |  | omni_products.Product | product  |
| packaging | ForeignKey | non |  | omni_sales_retail.Packaging | packaging  |
| quantity | DecimalField | non | 1 |  | quantité  |
| optional | BooleanField | non | False |  | optional  |
| note | CharField | non |  |  | note  |
