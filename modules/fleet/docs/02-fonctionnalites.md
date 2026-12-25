# 02 — Spécification fonctionnelle

## Arbre
| Code | Fonctionnalité | Priorité |
|------|----------------|----------|
| F01 | Référentiels : types de véhicules, types de documents, zones | Doit — MVP |
| F02 | Véhicules : créer, modifier, rendre indisponible, réformer | Doit — MVP |
| F03 | Chauffeurs : permis, catégories, échéance | Doit — MVP |
| F04 | Documents du véhicule et échéances | Doit — MVP |
| F05 | Relevés kilométriques | Doit — MVP |
| F06 | Carburant : pleins, consommation, anomalies | Doit — MVP |
| F07 | Dépenses et sinistres | Doit — MVP |
| F08 | Entretiens périodiques (km ou mois) | Devrait — MVP |
| F09 | Livraisons : créer, modifier, annuler, reprogrammer | Doit — MVP |
| F10 | Tournées : composer, contrôler, démarrer, clore | Doit — MVP |
| F11 | Exécution par le chauffeur : livré (preuve) ou échec (motif) | Doit — MVP |
| F12 | Lien public de suivi | Devrait — MVP |
| F13 | Rappels quotidiens | Doit — MVP |
| F14 | Rapports et indicateurs | Doit — MVP |
| — | GPS, optimisation d'itinéraire, facturation des frais, bons de travail | Add-ons |

## Grille standard (résumé)
| # | Décision |
|---|----------|
| S01–S02 | Oui ; champs verrouillés selon l'état (livraison hors « en attente » / « planifiée », tournée hors « planifiée ») |
| S03 | Non (création rapide suffisante) |
| S04–S05 | Véhicule réformé, jamais supprimé ; référentiels désactivés si utilisés ; livraison annulée, jamais supprimée |
| S06 | Livraisons P01, tournées P02 ; sans trou, remise à zéro annuelle |
| S07–S09 | Listes filtrées par statut et date ; recherche globale |
| S10 | Ajout de plusieurs livraisons à une tournée |
| S11–S12 | Import par le module 8 (Import de données) ; export des rapports |
| S13 | Signature de livraison ; pièces jointes en add-on |
| S15 | Journal du noyau sur chaque écriture ; journal de livraison visible |
| S17 | Voir matrice N01–N08 |
| S22 | Cloisonnement par entité |
| S24 | Lien public de suivi (P09) |
| S26 | Tâche quotidienne `fleet_daily` |
| S29 | Nom, adresse et téléphone du destinataire masqués dans le suivi public ; signature visible des seuls répartiteurs et gestionnaires |
| S30 | Écran chauffeur pensé pour le téléphone ; hors-ligne exclu du MVP |
| S32 | Types de véhicules et de documents configurables (T1) |
| S37 | Garde-fous : réforme impossible avec une tournée ouverte ; référentiel utilisé non supprimable (T6) |
| S39 | Empreinte SHA-256 de la preuve de livraison (T8) |

## Fiches
### F02 — Véhicules
Acteur : gestionnaire de flotte (`fleet.manage`). Champs : immatriculation (unique, RG02), type, marque, modèle, année, VIN (17 caractères, ISO 3779), énergie, capacité (kg, m³), consommation de référence (L/100 km), kilométrage, unité, chauffeur habituel. États : disponible, indisponible (motif), réformé (motif ; refusé si une tournée est ouverte, RG13).
Acceptation : *étant donné une immatriculation déjà utilisée dans l'entité, quand on crée le véhicule, alors refus.*

### F03 — Chauffeurs
Un chauffeur est un compte utilisateur de l'entité (pour voir sa tournée sur son téléphone) avec numéro de permis, catégories (B, C, CE, D…), date d'expiration, téléphone. Rappel N08 avant l'expiration (P03).

### F04 — Documents
Pour chaque véhicule : type (assurance, visite technique, carte grise, vignette…), référence, émetteur, dates, coût. Le document le plus récent d'un type fait foi. Rappels N01 à J-30 et J-7 (P03), alerte N02 à l'expiration. RG03 : un véhicule dont un document **obligatoire** est expiré ou manquant à la date de la tournée ne peut pas y être affecté (si P08).

### F05 — Relevés kilométriques
Saisis à la main, au plein (F06), au départ et au retour de tournée (F10). RG15 : jamais inférieurs au dernier relevé. Le dernier relevé met à jour `Vehicle.odometer`.

### F06 — Carburant
Plein : date, litres, montant, kilométrage, plein complet ou non, station, chauffeur. RG10 : au plein complet, consommation = litres depuis le précédent plein complet / km parcourus × 100. Anomalie (N04) si elle dépasse de plus de P04 % la consommation de référence du véhicule, ou à défaut la moyenne de ses 5 dernières mesures. Un chauffeur peut saisir un plein pour le véhicule de sa tournée du jour.

### F07 — Dépenses et sinistres
Dépenses : péage, stationnement, réparation, lavage, amende, autre. Sinistres : accident, panne, vol, amende ; gravité, responsabilité (nous, tiers, inconnue), coût, description ; déclaré par le chauffeur ou le gestionnaire (N07) ; clos par le gestionnaire. Un sinistre grave rend le véhicule indisponible si on le demande.

### F08 — Entretiens périodiques
Par véhicule : libellé (vidange, révision, pneus…), intervalle en km et/ou en mois, dernier fait (date, km). RG11 : échéance = dernier + intervalle ; « à prévoir » quand le kilométrage atteint l'échéance moins P06 km ou la date l'échéance moins P07 jours (N03, une fois par jour). « Marquer fait » enregistre la date, le km, le coût et une dépense de réparation.

### F09 — Livraisons
Acteur : répartiteur (`fleet.dispatch`). Destinataire (contact facultatif : nom, téléphone, adresse recopiés), adresse, zone, date prévue, créneau, colis, poids, volume, référence d'origine (ex. bon de commande), instructions. États : en attente → planifiée (dans une tournée) → en route → livrée | échouée ; annulée. RG07 : modifiable en attente ou planifiée. RG12 : une livraison échouée peut être reprogrammée (retour « en attente », nouvelle date) tant que ses tentatives sont inférieures à P05.

### F10 — Tournées
Date, véhicule, chauffeur, livraisons ordonnées. Contrôles à la création, à l'ajout de livraisons et au départ : RG03 documents, RG04 permis (valide à la date, catégorie du type de véhicule), RG05 un véhicule et un chauffeur n'ont qu'une tournée active par jour, RG06 charge ≤ capacité. Départ (RG09) : au moins une livraison, km de départ ≥ km du véhicule ; les livraisons passent « en route ». Retour : plus aucune livraison en route ; km d'arrivée ≥ km de départ ; le kilométrage du véhicule est mis à jour. N05 informe le chauffeur à la planification.

### F11 — Exécution
Sur son téléphone, le chauffeur voit sa tournée du jour. Livré : nom de la personne qui reçoit (obligatoire, RG08), signature au doigt (obligatoire si P10), note ; empreinte SHA-256 conservée. Échec : motif (absent, adresse introuvable, refusé, endommagé, autre) et note ; N06 au répartiteur.

### F12 — Suivi public
Chaque livraison a un code de suivi aléatoire. `GET /api/v1/fleet/track/{code}` (sans connexion, si P09) donne le numéro, l'état, la date prévue, l'heure de livraison. RG14 : jamais le nom, l'adresse ni le téléphone.

### F13 — Rappels quotidiens
Documents (N01, N02), permis (N08), entretiens (N03). Un même rappel n'est envoyé qu'une fois par jour.

### F14 — Rapports
Voir « Rapports ».

## Règles de gestion
| Code | Règle | Paramètre |
|------|-------|-----------|
| RG01 | Numéros sans trou | P01, P02 |
| RG02 | Immatriculation unique dans l'entité ; VIN de 17 caractères | — |
| RG03 | Documents obligatoires valides à la date de la tournée | P08 |
| RG04 | Permis valide à la date et de la catégorie requise | — |
| RG05 | Un véhicule, un chauffeur : une tournée active par date | — |
| RG06 | Poids et volume ≤ capacité du véhicule | — |
| RG07 | Livraison modifiable seulement en attente ou planifiée | — |
| RG08 | Livraison : nom du réceptionnaire ; signature si exigée | P10 |
| RG09 | Départ : ≥ 1 livraison, km cohérent ; retour : aucune livraison en route | — |
| RG10 | Consommation et anomalie | P04 |
| RG11 | Échéance d'entretien | P06, P07 |
| RG12 | Reprogrammation limitée | P05 |
| RG13 | Réforme impossible avec une tournée ouverte | — |
| RG14 | Suivi public sans données personnelles | P09 |
| RG15 | Kilométrage jamais décroissant | — |

## Notifications
| Code | Événement | Destinataires |
|------|-----------|---------------|
| N01 | `fleet.document_expiring` | Gestionnaires |
| N02 | `fleet.document_expired` | Gestionnaires |
| N03 | `fleet.service_due` | Gestionnaires |
| N04 | `fleet.fuel_anomaly` | Gestionnaires |
| N05 | `fleet.round_planned` | Chauffeur |
| N06 | `fleet.delivery_failed` | Répartiteurs |
| N07 | `fleet.incident_reported` | Gestionnaires |
| N08 | `fleet.licence_expiring` | Gestionnaires et chauffeur |

## Rapports
| Code | Rapport |
|------|---------|
| R01 | Coûts par véhicule : carburant, dépenses, sinistres, km parcourus, coût au km, consommation moyenne |
| R02 | Livraisons : total, livrées, échouées, taux de réussite, livrées à la date prévue, motifs d'échec, par zone |
| R03 | Conformité : documents expirés ou à échéance, permis à échéance, entretiens à prévoir |
| R04 | Tournées : nombre, km, livraisons par tournée |

## Droits par défaut
| Action | Chauffeur (`drive`) | Répartiteur (`dispatch`) | Gestionnaire (`manage`) | Direction (`view`, `report`) |
|--------|-----|-----|-----|-----|
| Voir sa tournée, livrer, déclarer un échec | ✓ | ✓ | ✓ | — |
| Saisir un plein, une dépense, un sinistre pour son véhicule du jour | ✓ | — | ✓ | — |
| Créer livraisons et tournées | — | ✓ | ✓ | — |
| Véhicules, chauffeurs, documents, entretiens, référentiels | — | — | ✓ | — |
| Lire flotte et livraisons | — | ✓ | ✓ | ✓ |
| Rapports | — | — | ✓ | ✓ |
