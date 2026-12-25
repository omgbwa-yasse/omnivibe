# 142 CRM — Guide d'administration

## Avant d'ouvrir le CRM aux commerciaux

Suivez cet ordre. Chaque étape correspond à une liste de `/apps/crm`.

1. **Pipelines et Étapes** : le pipeline « Ventes » est livré. Renommez les étapes et ajustez leur probabilité et leur délai de blocage (« bloquée après »). Dans « champs requis pour sortir », listez les champs à remplir pour quitter l'étape, par exemple `["contact", "amount"]` pour l'étape Qualifié. Gardez au moins une étape de genre *Gagné* et une de genre *Perdu* (contrôle C01).
2. **Territoires** : déclarez les villes (« Douala », « Edéa ») ou les codes pays (« CM ») de chaque zone.
3. **Équipes commerciales** : rattachez un territoire et choisissez le mode d'attribution (chacun son tour, pondéré ou manuel). Ajoutez les membres avec un poids (mode pondéré) et éventuellement un plafond de pistes ouvertes.
4. **Origines, motifs de perte, types d'activité** : complétez les listes livrées. Archivez plutôt que de supprimer.
5. **Règles de notation** : chaque règle donne des points quand un champ de la piste correspond. Ajustez les seuils P04 (chaude) et P05 (tiède) dans la configuration du module.
6. **Formulaires de capture** : créez le formulaire et renseignez les sites autorisés (par ex. `www.monsite.cm`). Lancez l'action « Embed code » pour obtenir l'extrait HTML à coller sur le site.
7. **Objectifs commerciaux** : un objectif par commercial ou par équipe et par mois.

## Paramètres

Tous les paramètres sont décrits dans [03-configuration.md](03-configuration.md) (P01 à P15). Les plus utiles :
- **P03** : attribution automatique ;
- **P07** : délai de blocage par défaut ;
- **P08** : motif de perte obligatoire ;
- **P09** : devis automatique au gain ;
- **P12** : domaines de messagerie publics ;
- **P14** : protection du formulaire.

## Configurations types

| Taille | Conseil |
|--------|---------|
| 1 à 3 commerciaux | Une équipe sans territoire, mode chacun son tour, P07 = 21 jours |
| 4 à 20 commerciaux | Une équipe par territoire, P06 = équipe de repli, plafonds de pistes ouvertes |
| Grands comptes | Équipe séparée en mode manuel, pipeline dédié avec des étapes plus longues |

## Exploitation

- Programmez `python manage.py crm_daily` chaque jour à 6 h. La commande marque les affaires bloquées, signale les activités en retard et recalcule les objectifs.
- L'IA (module 140) voit les ressources du CRM avec les droits de l'utilisateur, sans réglage particulier.
