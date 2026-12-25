# 08 — Mémoire et historique (v0.2)

## Principe
Chaque personne a sa propre mémoire. Elle est stockée en base, classée par catégorie et indexée par titre et par mots-clés. À chaque question, l'IA ne reçoit qu'une ligne d'index : les catégories et leur nombre (P12). Si elle a besoin d'un souvenir, elle le cherche avec l'outil `memory`, puis ne lit que les fiches utiles.

```
mem index                      catégories et nombre de fiches
mem ls <catégorie>             titres d'une catégorie
mem find <mots>                recherche classée
mem get <id>                   contenu d'une fiche
mem add category=… title=… text=…   (set / forget pour modifier, oublier)
```

## Règles de gestion
- **RG10** — Une mémoire n'est lisible que par son propriétaire. Les administrateurs ne la lisent pas non plus, ni par l'API ni par l'IA.
- **RG11** — Les secrets ne sont jamais mémorisés : mots de passe, jetons, IBAN, numéros de carte, codes PIN. Ils sont refusés.
- **RG12** — Quand une conversation est clôturée (bouton « Nouvelle conversation ») ou reste inactive P10 minutes, elle est résumée, classée et intitulée. Le résumé produit jusqu'à 5 fiches durables.
- **RG13** — Une fiche expire après P09 jours. Une personne a au plus P11 fiches ; au-delà, les moins utilisées sont purgées.
- **RG14** — Doublons : une fiche de même titre dans la même catégorie est mise à jour, pas recréée.

## Écrans
- Panneau IA, bouton « Historique » : liste, recherche, reprise et suppression des conversations.
- Intelligence artificielle → « Ma mémoire » : consultation par catégorie, recherche, ajout et oubli.
