# 134 Helpdesk interne et parc informatique — Étape 1 : cadrage

Statut : **validé** (21/12/2026, « passe au 134 et finalise »).

| # | Information | Valeur retenue |
|---|-------------|----------------|
| 1 | Module | 134 Helpdesk interne et parc informatique, identifiant `helpdesk` |
| 2 | Type | Transversal (support interne) |
| 3 | Problème | Demandes au support perdues dans les emails, aucun délai suivi, postes et licences inconnus : achats en double, licences expirées, non-conformité aux contrats des éditeurs |
| 3 | Objectifs | 100 % des demandes tracées ; ≥ 90 % des tickets dans leur délai de résolution ; inventaire à jour (qui a quel poste) ; 0 licence expirée sans alerte ; nombre de licences utilisées ≤ acquises |
| 4 | Utilisateurs | Tout employé (déclarant), technicien support, responsable support, gestionnaire du parc, direction (rapports) |
| 5 | Requis | `tasks` (12) — profondeur 1 : une tâche peut être créée pour l'agent à l'affectation (paramètre) |
| 6 | Add-ons | Facultatifs : `helpdesk_kb` (base de connaissances publiée), `helpdesk_discovery` (inventaire automatique par agent réseau), `helpdesk_email` (création de tickets par email) |
| 7 | Contraintes | ITIL 4 (gestion des incidents, des demandes de service, des actifs IT), ISO/IEC 20000-1, ISO/IEC 19770-1 (gestion des actifs logiciels) ; clés de licence = secrets |
| 8 | Volumes | 20 à 5 000 employés ; 50 à 3 000 tickets par mois ; jusqu'à 10 000 équipements et 500 licences |

**Inclus (MVP)** : tickets (incident ou demande), catégories, priorités, délais de réponse et de résolution par catégorie × priorité, affectation à une équipe (unité) et un agent, commentaires publics ou internes, mise en attente de l'utilisateur (délai suspendu), résolution, clôture automatique, réouverture, satisfaction ; inventaire des équipements (types, étiquette, détenteur, historique des attributions, statut, garantie) ; logiciels et licences (nombre de postes, attributions à un utilisateur ou un équipement, échéance, conformité) ; rapports.

**Exclus** : gestion des problèmes et des changements ITIL (version suivante), inventaire automatique, base de connaissances publique, tickets par email (add-ons).

**Décisions** : le poste informatique n'est pas un équipement du module 35 Maintenance (pas de dépendance) ; un ticket ne se supprime jamais (annulation motivée) ; la clé de licence est un champ sensible visible seulement avec `manage_licenses`.
