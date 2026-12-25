# 117 Affaires juridiques — Référentiel métier

## Normes et références
| Référence | Élément | Couverture | Champ / fonction |
|-----------|---------|------------|------------------|
| IAS 37 — Provisions, passifs et actifs éventuels | Provision si obligation probable et estimable ; passif éventuel sinon (information) | Oui | `Matter.risk` (remote / possible / probable), `provision_amount` ; RG04 ; rapport R02 |
| Acte uniforme OHADA relatif au droit comptable (SYSCOHADA révisé), provisions pour risques et charges | Constitution et reprise de provision | Oui (montant suivi, écriture comptable par add-on) | `provision_amount`, historique dans le journal |
| Codes de procédure civile (délais d'appel, d'opposition, de pourvoi) | Délais à respecter | Oui (règles paramétrables, calcul, rappels) ; durées légales : pack pays | `DeadlineRule`, `Deadline`, P03, P04 |
| Secret professionnel / confidentialité | Accès limité au dossier | Oui | `Matter.confidential`, équipe (`members`), RG02 |
| RGPD et lois nationales de protection des données | Minimisation, durée de conservation | Oui | Parties = Contacts (module 9) ; conservation par l'archivage (add-on) |
| ISO 37301 (systèmes de management de la conformité) | Registre des obligations et des non-conformités | Partiel | Type « Réglementaire » ; le registre d'obligations complet est hors périmètre |

## Logiciels de référence
| Fonction | Legisway / Lexbase entreprise | Clio (cabinets) | Décision |
|----------|-------------------------------|------------------|----------|
| Dossiers contentieux et conseil | Oui | Oui | Retenue |
| Audiences et agenda | Oui | Oui | Retenue (agenda + rappels) |
| Délais avec rappels | Oui | Oui | Retenue |
| Provisions / exposition | Oui | Non | Retenue (cœur du besoin entreprise) |
| Frais d'avocats | Oui | Facturation | Retenue en suivi, facturation exclue |
| Demandes de conseil internes | Oui (portail) | Non | Retenue |
| Contrats | Oui | Non | Module 76, lien par add-on |
| Secrétariat juridique | Oui | Non | Add-on `legal_corporate` |

## Glossaire
| Terme | Définition | Nom technique |
|-------|------------|---------------|
| Dossier | Affaire juridique suivie (litige, conseil…) | `Matter` |
| Contentieux | Litige porté devant une juridiction | `Matter.kind = litigation` |
| Précontentieux | Litige avant saisine (mise en demeure, négociation) | `pre_litigation` |
| Conseil | Avis juridique demandé par un service | `advice` |
| Partie | Personne ou organisation impliquée (adversaire, avocat, huissier, expert) | `MatterParty` |
| Audience | Comparution devant une juridiction à une date | `Hearing` |
| Renvoi | Report d'une audience à une date ultérieure | `postpone_hearing` |
| Délai de procédure | Date limite d'un acte (appel, conclusions, paiement) | `Deadline` |
| Provision | Montant comptabilisé pour un risque probable | `provision_amount` |
| Exposition | Montant réclamé dans les litiges ouverts | `claimed_amount` |
| Issue | Résultat du dossier (gagné, perdu, transaction, désistement, avis rendu) | `Matter.outcome` |

## Liste de profondeur
| Dim. | Couverture |
|------|-----------|
| D01 Référentiels | Types de dossier, juridictions |
| D02 Types | `MatterType` : nature, préfixe, périodicité de revue |
| D03 Métadonnées | Exclu (champs fixes suffisants au MVP ; Studio 81 pour l'extension) |
| D04 Entrée | Création par un juriste ; demande de conseil par tout salarié |
| D05 Vie | Affectation, équipe, parties, audiences, délais, frais, risque, journal, suspension |
| D06 Physique | Exclu (pièces : add-on documents) |
| D07 Numérique | Add-on `legal_documents` |
| D08 Mouvements | Audiences et renvois (chaîne de reports) |
| D09 Masse | Exclu |
| D10 Sortie | Clôture avec issue et montant, annulation motivée, réouverture tracée |
| D11 Conformité | Confidentialité, provisions IAS 37 / SYSCOHADA, délais |
| D12 Organisation | Unité du dossier, droits par unité, équipe |
| D13 Collaboration | Journal chronologique, notifications |
| D14 Interopérabilité | Événements (provision modifiée → comptabilité), API |
| D15 Publication | Exclu |
| D16 Recherche | Recherche globale (numéro, titre, partie) |
| D17 Pilotage | R01–R05, 6 indicateurs |
| D18 Exploitation | Valeurs par défaut, tâche quotidienne de rappels |

## Sous-domaines
| SD | Sous-domaine | Objets |
|----|--------------|--------|
| SD01 | Référentiels | MatterType, Jurisdiction |
| SD02 | Dossiers | Matter, MatterParty, MatterNote |
| SD03 | Procédure | Hearing, Deadline |
| SD04 | Finances du dossier | Cost, risque et provision (sur Matter) |

## Test de profondeur
8 classes stockées. Domaine borné : contrats (module 76), pièces, comptabilité et secrétariat juridique sont des modules ou add-ons distincts.
