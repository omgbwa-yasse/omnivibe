# 142 CRM — Cadrage (v0.1, 24/12/2026)

Cadrage validé par l'utilisateur le 23/12/2026, après un benchmark de monday CRM et de la page des cas d'usage de   .

| # | Information | Décision |
|---|-------------|----------|
| 1 | Numéro et nom | 142 CRM (`modules/crm`, app `omni_crm`) |
| 2 | Type | Module transversal du groupe « base », à côté de 17 Ventes |
| 3 | Problème résolu | Avant ce module, une demande commerciale n'avait aucune place dans Omni avant le devis. Les pistes se perdaient, personne ne savait qui devait rappeler, et le pipeline n'était pas mesuré. |
| 3 | Objectifs mesurables | Chaque piste a un responsable dans la minute qui suit son arrivée. Aucune affaire ouverte ne reste sans activité prévue. Le taux de transformation par étape et la prévision pondérée se lisent sans tableur. |
| 4 | Utilisateurs | Commercial, responsable commercial, chargé marketing (lecture des pistes et sources), administrateur du module, visiteur anonyme d'un site (formulaire de capture) |
| 5 | Modules requis | 9 Contacts (les comptes et les personnes **sont** des contacts, jamais copiés), 17 Ventes (devis) |
| 5 | Modules facultatifs | 140 Passerelle IA (l'IA lit et agit sur le CRM sans code spécifique), 24 Marketing (campagnes vers pistes), 73 Communication (boîte unifiée qui crée des pistes) |
| 6 | Add-ons | Facultatifs, hors v0.1 : `crm_enrichment` (enrichissement des sociétés), `crm_calendar_sync` (rendez-vous vers 10 Calendrier) |
| 7 | Contraintes | Consentement marketing tracé sur la piste (lien avec 125 Données personnelles). Endpoint public protégé : piège à robots, liste de sites autorisés, limite par IP. |
| 8 | MVP | Pistes, notation, attribution, doublons, conversion, pipelines et étapes, kanban, gagné/perdu, devis, activités, séquences, formulaires, objectifs, entonnoir, prévisions |
| 8 | Hors périmètre | Téléphonie intégrée, envoi automatique des emails des séquences (la séquence crée l'activité et le texte, l'envoi passe par 24 Marketing ou 138 Messagerie), enrichissement externe payant |
| 9 | Volumes | 50 à 5 000 pistes par mois et par entité ; 10 à 50 commerciaux |

## Ce que le benchmark monday CRM a apporté

- Les trois objets reliés : affaire, contact, compte. Le compte est trouvé à partir du domaine de l'email (RG08).
- Une vue pipeline où l'on fait glisser les affaires d'une étape à l'autre (page `/crm/pipeline`).
- L'attribution automatique des pistes et la détection des doublons, avec fusion.
- Les séquences de relance.
- La notation des pistes et l'alerte sur les affaires bloquées.
- Le formulaire qui crée la piste (cas d'usage « AI Lead generation »).

Ce qui a été écarté, et pourquoi :
- Le tableau libre à colonnes personnalisées de monday : Omni Studio (81) couvre déjà les champs personnalisés.
- L'envoi d'emails en masse dans le CRM : c'est le rôle du module 24.

## Hypothèses

- Un commercial est un utilisateur Omni qui a un poste dans l'entité.
- La devise par défaut d'une piste est XAF ; un pack pays peut la changer.
