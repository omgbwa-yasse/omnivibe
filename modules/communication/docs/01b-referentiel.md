# 73 Communication — Référentiel métier

## Logiciels de référence

| Fonction | monday CRM (Emails & activities) | Front / Zendesk inbox | Retenu |
|----------|----------------------------------|-----------------------|--------|
| Boîte unifiée tous canaux | Courriel seulement | Oui | Oui, 6 types de canaux |
| Attribution automatique | Non | Tour de rôle, charge | Oui, agent le moins chargé (RG04) |
| Délai de réponse (SLA) | Non | Oui | Oui, par canal ou P02 (RG05, RG10) |
| Réponses types | Modèles d'email | Macros | Oui, raccourcis `/bonjour` (RG08) |
| Note interne | Mises à jour | Oui | Oui |
| Lien avec le CRM | Natif | Intégration | Natif : contact, piste, opportunité (RG03, F06) |
| Satisfaction | Non | CSAT | Oui, 1 à 5 à la résolution |
| Relations presse, annonces, charte | Non | Non | Oui (SD03–SD05) |

## Glossaire

| Terme | Classe |
|-------|--------|
| Canal (boîte courriel, numéro WhatsApp…) | `InboxChannel` |
| Agent d'un canal | `ChannelAgent` |
| Réponse type | `CannedResponse` |
| Conversation (fil d'un expéditeur sur un canal) | `Conversation` |
| Message (reçu, envoyé, note interne) | `Message` |
| Contact presse | `MediaContact` |
| Communiqué de presse | `PressRelease` |
| Envoi aux médias | `PressDistribution` |
| Retombée presse | `MediaCoverage` |
| Annonce interne | `Announcement` |
| Lecture d'une annonce | `AnnouncementRead` |
| Élément de marque | `BrandAsset` |
| Plan de communication | `CommunicationPlan` |
| Action du plan | `PlanAction` |

## Sous-domaines

| SD | Sous-domaine | Classes |
|----|--------------|---------|
| SD01 | Canaux et agents | InboxChannel, ChannelAgent, CannedResponse |
| SD02 | Boîte de réception | Conversation, Message |
| SD03 | Relations presse | MediaContact, PressRelease, PressDistribution, MediaCoverage |
| SD04 | Communication interne | Announcement, AnnouncementRead |
| SD05 | Marque | BrandAsset |
| SD06 | Plan de communication | CommunicationPlan, PlanAction |

## Test de profondeur

D01 référentiels (canaux, réponses types) ; D02 type de canal ; D03 exclu (pas de métadonnées variables) ; D04 webhook et saisie ; D05 réponse, note, résolution ; D06 exclu ; D07 pièces jointes par URL ; D08 attribution et réattribution ; D09 actions groupées génériques ; D10 clôture automatique (P04) ; D11 embargo, double validation (P05), données personnelles ; D12 cloisonnement par entité, annonces par service ; D13 notes internes ; D14 webhook public, API ; D15 exclu (pas de portail) ; D16 recherche par objet et expéditeur ; D17 tableau de bord ; D18 valeurs par défaut idempotentes et tâche `communication_sweep`. Le module compte 14 classes, ce qui est cohérent pour un domaine centré sur l'échange de messages.
