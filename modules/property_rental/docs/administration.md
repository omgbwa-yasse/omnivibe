# 48 Gestion locative — Guide d'administration

Ordre recommandé :

1. **Paramètres** (`/apps/property_rental`, Configuration) : vérifiez le plafond du dépôt (P04), le délai de restitution (P11) et le plafond de révision (P09) selon la loi de votre pays ; ces valeurs ne sont pas légales par défaut.
2. **Numérotation** : baux (P01), mandats (P14), encaissements (P15), quittances (P02), relevés (P16). Les trois derniers sont sans trou.
3. **Référentiels** : types de biens, types de charges (cochez « récupérable » pour celles que paient les locataires), niveaux de relance (délais, frais, message), indices et leurs valeurs.
4. **Patrimoine** : immeubles puis lots (surface renseignée si P13 = surface), équipements avec garantie.
5. **Mandats** des propriétaires, puis rattachement des biens.
6. **Tâche quotidienne** : `python manage.py property_rental_daily` à 6 h (appels le 1er, relances, alertes).

Configurations types : petit bailleur en compte propre (sans mandat, P03 non) ; agence de gestion (mandats, P08 oui, relevés mensuels) ; foncière commerciale (baux commerciaux, indice, P09 à 0).
