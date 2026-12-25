# 135 Accueil des visiteurs — Étape 2 : diagrammes d'activités

Statut : **validé** (29/11/2026). Référence : `docs/01-cadrage.md`.

Légende : `⚡` = événement publié sur le bus après commit ; les appels à 9 Contacts passent par ses services publics (`create_contact`, recherche de doublons).

## 1. Accueillir un visiteur (A01–A08)

```mermaid
flowchart TD
  subgraph ACC["Accueil"]
    A01["A01 Identifier le visiteur"] --> D1{"Contact existant ?"}
    D1 -- Oui --> A01b["Sélectionner le contact"]
    D1 -- Non --> A01c["Saisir nom, société, téléphone"] --> A02["A02 Rechercher un doublon"]
    A02 --> D2{"Doublon ?"}
    D2 -- Oui --> A01b
    D2 -- Non --> A03["A03 Créer le contact via 9"]
    A01b --> A04["A04 Choisir le site et l'hôte"]
    A03 --> A04
    A04 --> A05["A05 Saisir la visite"]
    A05 --> A06["A06 Vérifier la visite ouverte"]
  end
  subgraph SYS["Système"]
    A06 --> D3{"Visite déjà sur site ?"}
    D3 -- Oui --> A06b["Refuser : visite en cours"]
    D3 -- Non --> A07["A07 Enregistrer l'arrivée"]
    A07 --> E1((⚡ visitor.arrived))
    A07 --> A08["A08 Prévenir l'hôte"]
  end
```

Règles : le visiteur est un Contact personne ; une société est un Contact organisation. Un contact inconnu est créé via le service public de 9, avec dédoublonnage (nom, téléphone, email) et tag `visitor`. Un visiteur ne peut avoir qu'une seule visite `on_site` à la fois. Le site et l'hôte doivent être actifs dans l'entité. Le numéro de badge est unique parmi les visites sur site du même site.

## 2. Enregistrer le départ, refuser ou annuler (A09–A12)

```mermaid
flowchart TD
  subgraph ACC["Accueil / sécurité"]
    A09["A09 Enregistrer le départ"] --> A09b["Ouvrir la visite"]
    A09b --> D1{"Statut sur site ?"}
    D1 -- Non --> A09c["Refuser"]
    D1 -- Oui --> A09d["Confirmer le départ"]
    A11["A11 Refuser l'accès"] --> A11b["Saisir le motif"]
    A12["A12 Annuler une saisie"] --> A12b["Saisir le motif"]
  end
  subgraph SYS["Système"]
    A09d --> E1((⚡ visitor.checked_out))
    A09d --> A10["A10 Libérer le badge"]
    A11b --> E2((⚡ visitor.denied))
    A12b --> E3((⚡ visitor.visit_cancelled))
  end
```

Règles : le départ n'est possible que depuis `on_site` ; l'heure de départ est postérieure à l'arrivée. Le refus et l'annulation exigent un motif. Une visite annulée ne peut plus être reprise ; il faut en créer une nouvelle.

## 3. Consulter le registre et préparer l'évacuation (A13–A15)

```mermaid
flowchart TD
  subgraph ACC["Accueil / sécurité"]
    A13["A13 Consulter les visiteurs sur site"] --> A13b["Filtrer par site"]
    A14["A14 Imprimer la liste d'évacuation"] --> A14b["Mettre en page"]
  end
  subgraph DPO["DPO / responsable de site"]
    A15["A15 Exporter le registre"] --> A15b["Choisir les filtres"]
  end
  subgraph SYS["Système"]
    A13b --> A13c["Journaliser la consultation"]
    A15b --> A15c["Générer le CSV"]
    A15c --> A15d["Journaliser l'export"]
  end
```

Règles : l'accueil et la sécurité voient les visiteurs du site ; un hôte voit ses propres visiteurs. La liste d'évacuation contient les visiteurs `on_site` et leur hôte, avec une mise en page imprimable (navigateur). L'export CSV exige `export_visit` et est journalisé.

## 4. Anonymiser les visites expirées (A16–A17)

```mermaid
flowchart TD
  subgraph DPO["DPO / administrateur"]
    A16["A16 Lancer l'anonymisation"] --> A16b["Vérifier la durée de conservation"]
  end
  subgraph SYS["Système"]
    A16b --> A17["A17 Identifier les visites expirées"]
    A17 --> D1{"Visites expirées ?"}
    D1 -- Non --> A17b["Fin"]
    D1 -- Oui --> A18["A18 Anonymiser les champs personnels"]
    A18 --> E1((⚡ visitor.anonymized))
    A18 --> A19["A19 Journaliser"]
  end
```

Règles : la durée par défaut est de 12 mois, configurable par entité. L'anonymisation efface le nom instantané, la société instantanée, la pièce d'identité, la plaque et les notes ; elle ne modifie jamais le Contact. Les dates, le site, l'hôte et les statistiques sont conservés. La commande est idempotente et journalisée.

## 5. Tableau des activités

| Code | Activité | Acteur | Entrées | Sorties | Règles métier | Événement |
|------|----------|--------|---------|---------|---------------|-----------|
| A01 | Identifier le visiteur | Accueil | Nom, téléphone, société | Contact sélectionné ou à créer | Contact personne ; dédoublonnage 9 | — |
| A02 | Rechercher un doublon | Système | Nom, téléphone, email | Contacts proches | Service public 9 ; pas de doublon silencieux | — |
| A03 | Créer le contact visiteur | Accueil | Nom, société, téléphone | Contact avec tag `visitor` | `contacts.create_contact` ; accord si doublon ; 9 émet `contact.created` | — |
| A04 | Choisir le site et l'hôte | Accueil | Site actif, hôte | Visite en brouillon | Hôte actif de l'entité ; site actif | — |
| A05 | Saisir la visite | Accueil | Motif, pièce, plaque, accompagnants | Visite en brouillon | Pièce et plaque sensibles ; champs facultatifs | — |
| A06 | Vérifier la visite ouverte | Système | Visiteur | Autorisation ou refus | Une seule visite `on_site` par visiteur | — |
| A07 | Enregistrer l'arrivée | Accueil | Visite complète | Visite `on_site`, badge | Badge unique sur le site ; journal | `visitor.arrived` |
| A08 | Prévenir l'hôte | Système | Visite | Notification et liste | Événement ; pas d'email en MVP | — |
| A09 | Enregistrer le départ | Accueil | Visite `on_site` | Visite `checked_out` | Heure de départ ≥ arrivée ; journal | `visitor.checked_out` |
| A10 | Libérer le badge | Système | Visite clôturée | Badge disponible | Badge réutilisable après le départ | — |
| A11 | Refuser l'accès | Accueil / sécurité | Visite, motif | Visite `denied` | Motif obligatoire ; journal | `visitor.denied` |
| A12 | Annuler une saisie | Accueil | Visite, motif | Visite `cancelled` | Motif obligatoire ; uniquement avant le départ | `visitor.visit_cancelled` |
| A13 | Consulter les visiteurs sur site | Accueil / sécurité / hôte | Site, période | Liste | Hôte = ses visiteurs ; accueil = site | — |
| A14 | Imprimer la liste d'évacuation | Sécurité / responsable de site | Site | Liste imprimable | Visiteurs `on_site` + hôte ; mise en page navigateur | — |
| A15 | Exporter le registre | DPO / responsable de site | Filtres | CSV | `export_visit` ; journalisé | — |
| A16 | Lancer l'anonymisation | DPO / administrateur | Durée de conservation | Visites anonymisées | 12 mois par défaut ; contact inchangé ; journal | `visitor.anonymized` |
| A17 | Identifier les visites expirées | Système | Date de visite, paramètre | Visites à anonymiser | Commande de gestion ; idempotente | — |
| A18 | Anonymiser les champs personnels | Système | Visites expirées | Champs effacés | Nom, société, pièce, plaque, notes ; statistiques conservées | — |
| A19 | Journaliser | Système | Action, acteur | Ligne d'audit | Journal immuable | — |

## 6. Points de vigilance

- **A01/A03** : créer un Contact pour chaque visiteur peut polluer le CRM ; le tag `visitor` et une archive automatique sont à décider (point ouvert du cadrage).
- **A05** : la pièce d'identité et la plaque sont sensibles ; elles doivent être masquées dans l'API et jamais exportées sans `export_visit`.
- **A07/A08** : l'événement `visitor.arrived` ne doit pas contenir de données personnelles au-delà de l'identifiant de la visite et de l'hôte ; l'interface lit les détails avec les droits.
- **A14** : la liste d'évacuation doit rester accessible même si le réseau interne est lent ; prévoir un cache court côté navigateur, sans stockage durable.
- **A18** : l'anonymisation ne doit jamais toucher au Contact, qui peut être utilisé par d'autres modules.
