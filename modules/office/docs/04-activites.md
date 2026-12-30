# 147 Bureau — Activités

## Écrire à plusieurs
```mermaid
flowchart TD
  A01[Ouvrir le document] --> D1{Droit sur le document ?}
  D1 -- Non --> X1[Accès refusé]
  D1 -- Consulter ou commenter --> A02[Lire, commenter, suggérer]
  D1 -- Modifier --> A03[Écrire]
  A03 --> A04[Envoyer et recevoir les modifications, fusion]
  A04 --> A05[Enregistrement automatique]
  A05 --> D2{Contenu changé et délai P04 passé ?}
  D2 -- Oui --> A06[Version automatique]
  D2 -- Non --> A03
  A06 --> A03
```

## Partager
```mermaid
flowchart TD
  B01[Propriétaire : Partager] --> D1{Avec qui ?}
  D1 -- Personne, unité, entité --> B02[Choisir le droit et la date de fin] --> E1((office.document.shared))
  D1 -- Lien --> D2{P06 ?}
  D2 -- Non --> X1[Refus RG11]
  D2 -- Oui --> B03[Choisir la durée, au plus P07] --> B04[Copier le lien, montré une fois]
```

## Recevoir un fichier
```mermaid
flowchart TD
  C01[Déposer le fichier] --> D1{Taille et place ?}
  D1 -- Non --> X1[Refus RG04]
  D1 -- Oui --> C02[Garder l'original]
  C02 --> D2{Un éditeur lit ce format ?}
  D2 -- Non --> C03[Fichier à télécharger]
  D2 -- Oui --> D3{Lecture réussie ?}
  D3 -- Non --> C03
  D3 -- Oui --> C04[Document modifiable, version « Import »]
```
