# Fonctionnalités — Marchés publics

| Code | Fonctionnalité | Écran |
|---|---|---|
| F01 | Alertes par mots, catégorie, région et montant | Alertes |
| F02 | Avis saisis ou importés d'un fichier joint à l'acheteur | Avis, Acheteurs |
| F03 | Réponse ouverte depuis l'avis, grille de décision, go ou no go | Avis, Réponses |
| F04 | Pièces du dossier avec responsable et échéance, coffre réutilisable | Pièces, Coffre |
| F05 | Contrôle de complétude à tout moment | Réponse, « Vérifier le dossier » |
| F06 | Dossier .zip en trois enveloppes | Réponse, « Préparer le dossier .zip » |
| F07 | Bordereau saisi ou importé, prix calculés depuis une marge | Bordereau, Réponse |
| F08 | Groupement, sous-traitants, cautions | Groupement, Cautions |
| F09 | Dépôt avec récépissé et preuve | Réponse |
| F10 | Ouverture des plis, résultat, leçons | Ouverture des plis, Réponse |
| F11 | Recours et dernier jour pour l'envoyer | Recours |
| F12 | Marché : ordres, avenants, décomptes, réceptions | Marchés obtenus |

## Règles de gestion
| Code | Règle | Paramètre |
|---|---|---|
| RG01 | Publication avant date limite, ouverture après. Une date limite déplacée décale les pièces à faire et prévient l'équipe | |
| RG02 | Une alerte réagit à un mot au moins (début de mot, sans accents), aucun mot exclu, puis catégorie, région, montant | |
| RG03 | Une seule réponse ouverte par avis, avant sa date limite ; les lots viennent du même avis | |
| RG04 | Tous les critères sont notés de 0 à 5. Une note sous le minimum ou un critère éliminatoire à 0 exige un motif écrit | P05, P06 |
| RG05 | Le go crée les pièces de la catégorie, avec leur échéance et le document du coffre valable à la date limite | |
| RG06 | Une pièce prête a un fichier ou un document du coffre encore valable ; une autre personne la contrôle | P07 |
| RG07 | Prêt à déposer : pièces obligatoires contrôlées, caution suffisante et assez longue, prix, parts du groupement à 100 % avec un mandataire. Le dossier est alors figé | |
| RG08 | Frais généraux sur le coût, remise sur le prix ; sous la marge minimale, une personne qui décide écrit pourquoi | P09, P10 |
| RG09 | Une part va de 0 à 100 % ; un sous-traitant est toujours nommé | |
| RG10 | Caution de soumission sur une réponse, autres garanties sur un marché, dans les limites des règles du pays | |
| RG11 | Dépôt avant la date limite, avec récépissé et preuve jointe | P08 |
| RG12 | Dernier jour d'un recours en jours ouvrables selon l'étape ; un envoi tardif reste possible et est signalé | P12 |
| RG13 | Gagné ouvre le marché ; perdu exige un motif | |
| RG14 | Montant et fin du marché suivent les avenants signés et les suspensions ; avance et retenue plafonnées | |
| RG15 | Un ordre de service fait avancer le marché et suit l'ordre des dates | |
| RG16 | Décompte : retenue, remboursement de l'avance, pénalités ; le total reste dans le montant du marché | |
| RG17 | Réception définitive après la provisoire, la garantie et la levée des réserves | |
| RG18 | Import .xlsx ou .csv : colonnes reconnues à leur titre, simulation possible, lignes refusées expliquées | |

## Notifications
| Code | Événement | Destinataire |
|---|---|---|
| N01 | Nouvel avis qui correspond à une alerte | Personne de l'alerte |
| N02 | Responsabilité, décision, dépôt, résultat | Responsable, personne qui a décidé |
| N03 | Date limite à 15, 7, 3, 1 et 0 jours ; date déplacée | Responsable, équipe |
| N04 | Pièce en retard | Responsable de la pièce |
| N05 | Document du coffre à renouveler | Personne qui le renouvelle |
| N06 | Caution bientôt terminée | Responsable |
| N07 | Dernier jour d'un recours | Responsable |
| N08 | Fin du marché, fin de la garantie | Responsable du marché |

N04 à N08 se répètent une fois par semaine au plus.

## Droits par défaut
| Action | Rédaction | Responsable | Décision | Suivi des marchés |
|---|---|---|---|---|
| Avis, pièces, prix | ✓ | ✓ | lecture | lecture |
| Contrôler une pièce (`check_piece`) | | ✓ | ✓ | |
| Déposer, résultat, recours (`submit_bid`) | | ✓ | | |
| Go, no go, marge basse, résiliation (`decide_bid`) | | | ✓ | |
| Marchés, décomptes, réceptions | | lecture | lecture | ✓ |

## Grille standard, décisions notables
Suppression : archivage seulement. Import : avis et prix. Portail externe : non. Hors ligne : non. Signature : par l'add-on Bureau ou un outil externe, le module garde le fichier signé. Données personnelles : l'accord de chaque personne clé est daté ; son CV se retire en archivant le document.
