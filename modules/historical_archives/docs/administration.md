# Archives historiques — Guide d'administration

## Mise en route

1. Activez le module (`historical_archives` dans `OMNI_ENABLED_MODULES`) puis lancez les migrations. À la création de chaque entité, les listes de départ sont installées : niveaux, 36 types de supports, délais, contenants, formats, catégories de lecteurs, traitements, reproductions, thésaurus. Relancer l'installation ne crée aucun doublon et n'écrase rien de ce que vous avez modifié.
2. Ouvrez **État de configuration** : C01 à C03 sont satisfaits d'office ; C04 (magasins) et C05 (salle de lecture) vous indiquent quoi compléter.
3. **Délais de communicabilité** : les valeurs livrées sont génériques. Remplacez-les par celles de votre loi sur les archives (ou du pack pays) et réglez P08, le délai appliqué aux unités sans règle.
4. **Magasins** : créez bâtiments, salles (avec la température et l'humidité cibles), rayonnages (avec leur longueur en mètres linéaires). La capacité est contrôlée (P11).
5. **Types de supports** : décochez « matériel de lecture disponible » pour les supports que vous ne pouvez plus lire (disquettes 5,25", U-matic…). Ces supports apparaîtront à risque tant qu'ils ne sont pas extraits.
6. **Salle de lecture** : ajustez les catégories (limite quotidienne, droit de reproduction), la durée des cartes (P22), la durée d'une communication (P23) et la protection des originaux fragiles (P24).
7. **Tâche quotidienne** : planifiez `python manage.py historical_archives_daily` (02 h 00). Elle contrôle l'intégrité des fichiers (P20), signale les retours en retard et les dépôts qui arrivent à échéance (P21).

## Versements depuis l'Archivage (14)

Activez l'add-on `historical_archives_transfer`. Il ne fonctionne que si 14 est configuré (plan de classement, règles de conservation, stockage). Les documents de 14 au sort final « conserver » deviennent candidats. Avec P30, chaque document conservé rejoint automatiquement le bordereau du jour. Les fichiers sont **copiés** : 14 garde sa version.

## Paramètres

Voir [03-configuration.md](03-configuration.md) pour la liste complète P01–P32.

## Droits

Postes par défaut : directeur, archiviste, magasinier, restaurateur, archiviste numérique, agent de salle, administrateur du module. Matrice : [02-fonctionnalites.md §2.7](02-fonctionnalites.md). Points sensibles :
- `derogate_readingrequest` : accorder une dérogation et télécharger un fichier non communicable ;
- `accept_transferslip` : accepter, intégrer ou refuser un versement ;
- `approve_weeding` : viser une élimination ;
- `publish_descriptionunit` : publier ou retirer.

## Configurations types

| Taille | Conseils |
|--------|----------|
| Petit service (une salle) | Un bâtiment, une salle « magasin » qui sert aussi de salle de lecture ; P11 non ; P13 oui |
| Archives départementales ou nationales | Plusieurs bâtiments, salles par type (magasins, atelier, quarantaine, salle serveur) ; relevés climatiques quotidiens ; P20 = 180 jours ; add-on de versement avec P30 |
| Archives audiovisuelles | Salles à 8–12 °C pour les bandes ; P25 = 5 ans ; P24 oui ; prévoir les migrations (FFV1/MKV, WAV/BWF) |

## Interopérabilité

- `GET /api/v1/historical_archives/ead/{unité}` : EAD 2002 de l'unité et de sa descendance.
- `POST /api/v1/historical_archives/ead/{unité}` (`xml` ou fichier) : import sous l'unité, tout ou rien.
- `GET /api/v1/historical_archives/eac/{producteur}` : EAC-CPF.
- `GET /api/v1/historical_archives/dublin-core/{entité}` : OAI-DC des unités publiées.
