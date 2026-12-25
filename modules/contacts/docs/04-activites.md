# 9 Contacts — Étape 4 : diagrammes d'activités

Statut : validé (« finalise », 29/11/2026), avec les recommandations du cadrage.

Acteurs : **Agent** (secrétariat, bureau du courrier), **Administrateur des données** (secrétaire général par défaut), **Lecteur** (chef de service, maire).

## P1 — Créer et tenir une fiche

```mermaid
flowchart TD
  subgraph AG[Agent]
    A01[A01 Saisir une fiche<br/>personne ou organisation] --> D1{Doublon possible ?<br/>nom normalisé, courriel, téléphone}
    D1 -- Non --> S1[Fiche créée] --> E1((⚡ contact.created))
    D1 -- Oui --> A02[A02 Examiner les fiches proches]
    A02 --> D2{Même tiers ?}
    D2 -- Oui --> U1[Utiliser la fiche existante]
    D2 -- Non --> C1[Confirmer : autre tiers] --> S1
    A03[A03 Modifier la fiche] --> E3((⚡ contact.updated))
  end
  subgraph LE[Tous les postes habilités]
    A07[A07 Rechercher, filtrer]
    A08[A08 Consulter la fiche :<br/>coordonnées, personnes, courriers, historique]
  end
```

## P2 — Qualité des données

```mermaid
flowchart TD
  subgraph AD[Administrateur des données]
    A06[A06 Fusionner deux fiches<br/>la fiche absorbée est archivée] --> R1[Références reportées :<br/>courriers, personnes rattachées] --> E6((⚡ contact.merged))
    A04[A04 Archiver une fiche inutilisée] --> E4((⚡ contact.archived))
    A05[A05 Réactiver une fiche archivée] --> E5((⚡ contact.restored))
  end
```

## Tableau des activités

| Code | Activité | Acteur | Entrées | Sorties | Règles métier | Événement |
|------|----------|--------|---------|---------|---------------|-----------|
| A01 | Créer une fiche | Agent | Type, nom, organisation (personne), fonction, courriel, téléphone, adresse, ville, pays, étiquettes, notes | Fiche active | Nom obligatoire ; organisation de rattachement = une organisation active de la même entité ; refusée si doublon possible non confirmé | `contact.created` |
| A02 | Vérifier les doublons | Agent | Nom, courriel, téléphone | Fiches proches (actives, même entité) | Nom normalisé identique, ou même courriel, ou mêmes chiffres de téléphone | — |
| A03 | Modifier une fiche | Agent | Champs | Fiche à jour | Interdit sur une fiche archivée ; le type ne change pas | `contact.updated` |
| A04 | Archiver | Administrateur des données | Fiche active | Fiche archivée (`archived_at`) | Une organisation qui a des personnes actives rattachées ne s'archive pas ; jamais de suppression | `contact.archived` |
| A05 | Réactiver | Administrateur des données | Fiche archivée non fusionnée | Fiche active | Une fiche absorbée par fusion ne se réactive pas | `contact.restored` |
| A06 | Fusionner | Administrateur des données | Fiche conservée, fiche absorbée | Références reportées ; absorbée archivée, `merged_into` = conservée | Même entité, même type, deux fiches actives et distinctes ; tous les modules sont mis à jour sans que Contacts connaisse leur code | `contact.merged` |
| A07 | Rechercher, filtrer | Tous | Texte, type, étiquette, actives ou archivées | Liste paginée | Périmètre de l'entité ; coordonnées personnelles masquées sans droit | — |
| A08 | Consulter la fiche | Tous | Fiche | Fiche, actions possibles, historique | Coordonnées personnelles (personne physique) masquées sans `view_personal_data` | — |
