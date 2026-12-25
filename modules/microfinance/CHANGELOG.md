# Changelog — 66 Microfinance

## 0.2.0 — 2026-12-22

Approfondissement du domaine (9 → 30 classes ; `docs/01b-referentiel.md`).

### Ajouts
- Référentiels : agences, secteurs d'activité, objets de crédit, types de garantie avec décote, schémas comptables.
- Sociétaires : cycle candidat → actif → suspendu → sorti ; parts sociales ; groupes solidaires ; ayants droit ; dirigeants.
- Épargne : cotitulaire, frais de retrait, rupture anticipée d'un DAT, renouvellement automatique, dormance, extournes, ordres permanents.
- Caisse : guichets, journées de caisse (arrêté, écart, validation quatre yeux), transferts de caisse.
- Crédit : fréquences hebdomadaire, quinzaine et mensuelle ; différé ; assurance-crédit ; analyse de capacité ; soumission ; délégation et comité de crédit ; décaissement sur compte ou en caisse ; détail d'imputation ; extourne des remboursements.
- Recouvrement : actions et promesses, restructuration, réalisation des garanties, récupérations après passage en perte.
- Arrêté mensuel des provisions ; écritures automatiques vers la comptabilité (25).
- Rapports R03–R10 et `GET /microfinance/reports/<code>` ; nouveaux indicateurs du tableau de bord ; commande `microfinance_daily`.
- Paramètres P11–P26 ; contrôles C03–C05.

### Changements
- Les sociétaires créés passent par l'admission ; la migration 0002 marque « actifs » ceux de la v0.1.
- Les montants des opérations d'épargne sont signés (retraits et frais négatifs) ; la migration convertit l'historique.
- Une demande de crédit se soumet avant d'être approuvée ; les garanties sont comptées à leur valeur retenue.
- La clôture d'un compte verse le solde restant au lieu d'exiger un solde nul.
- Kit vertical : champ facultatif `group` des ressources, utilisé par la page `/apps/<module>` et la barre du haut.

## 0.1.0 — 2026-12-21
Première version : sociétaires, épargne, produits et crédits, échéancier, garanties, remboursements, portefeuille.
