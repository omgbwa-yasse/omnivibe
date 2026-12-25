# 135 Accueil des visiteurs — Étape 1 : cadrage

Statut : **validé** (29/11/2026). Aucun code existant : le module n'existe pas encore.

## 1. Récapitulatif

| # | Information | Valeur retenue |
|---|-------------|----------------|
| 1 | Module | 135 Accueil des visiteurs, identifiant `visitors` |
| 2 | Type | Module transversal (Collaboration), rattaché au domaine « Administration publique » |
| 3 | Problème résolu | Le registre papier est illisible, la liste des personnes présentes est indisponible en cas d'évacuation, l'hôte n'est pas prévenu à l'arrivée, les badges sont manuscrits et les données personnelles ne sont ni protégées ni purgées |
| 3 | Utilisateurs | Agent d'accueil / sécurité (arrivée, badge, départ), hôte (prévenu), responsable de site (registre, évacuation), délégué à la protection des données (durée de conservation) |
| 4 | Modules requis | 9 Contacts (profondeur 1) : le visiteur est une personne, la société une organisation |
| 5 | Add-ons | Registre **intégré** au module (obligatoire). Facultatifs (catalogue § 15) : badges, pré-enregistrement. Le module devient obligatoire pour les **sites sécurisés** (101 Administration publique) |
| 6 | Contraintes | Données personnelles (nom, société, téléphone, pièce d'identité, plaque) ; finalité sécurité ; durée de conservation configurable (12 mois par défaut) puis anonymisation ; accès restreint ; liste d'évacuation imprimable |
| 7 | Périmètre MVP | Voir § 2 |

## 2. Périmètre MVP

**Inclus** :

- **sites d'accueil** : nom, adresse, actif, par entité ;
- **visite** : visiteur (Contact personne), société (Contact organisation, facultatif), hôte (compte), site, motif, heure d'arrivée, heure de départ, numéro de badge, nombre d'accompagnants, plaque de véhicule (facultatif), notes ;
- **arrivée** : sélection d'un contact existant ou création à la volée avec dédoublonnage de 9 Contacts ; statut « sur site » ; notification de l'hôte par événement et liste « Mes visiteurs sur site » ;
- **départ** : statut « parti » ; **refus d'accès** : statut « refusé » avec motif ;
- **liste des personnes présentes** par site, imprimable depuis le navigateur (mise en page d'évacuation) ;
- **registre** filtrable par date, site, hôte et visiteur ; export CSV soumis au droit `export_visit` ;
- **anonymisation** après la durée de conservation (commande de gestion, journalisée) ; les statistiques agrégées restent ;
- **liste de contrôle** : au moins un site actif (`visitor_sites_defined`).

**Add-on livré avec** : aucun. Les add-ons du catalogue restent facultatifs et seront développés après le module, sur demande.

**Exclus** : badges imprimés ou QR, pré-enregistrement, photos, signature électronique, lecteurs de badges, notifications email/SMS (module 5), gestion des colis.

## 3. Décisions prises par défaut (à corriger si besoin)

1. **Droits** : `visitors.view_visit` (accueil et sécurité ; l'hôte voit ses propres visiteurs), `visitors.add_visit` (arrivée), `visitors.checkout_visit`, `visitors.change_visit`, `visitors.view_all_visit` (responsable de site), `visitors.deny_visit`, `visitors.export_visit`, `visitors.anonymize_visit` (DPO / administrateur), `visitors.manage_site`.
2. **Visiteur** : Contact existant, ou créé via le service public de 9 Contacts avec dédoublonnage. La visite conserve un **instantané** du nom et de la société pour l'intégrité du registre ; le Contact reste la fiche maître, jamais dupliquée.
3. **Pièce d'identité** : type et numéro stockés sur la visite, marqués **sensibles** et masqués dans l'API sans droit. Pas de chiffrement au repos en MVP (accès base et sauvegardes à sécuriser) ; à reprendre avec le module 6 Audit et sécurité.
4. **Durée de conservation** : 12 mois par défaut, configurable par entité. L'anonymisation efface le nom instantané, la société instantanée, la pièce, la plaque et les notes ; elle ne modifie pas le Contact. Les dates, le site, l'hôte et les statistiques sont conservés.
5. **Statuts** : `on_site` → `checked_out` ; `on_site` → `denied` (motif) ; `on_site` → `cancelled` (erreur de saisie, motif). Pas de pré-enregistrement en MVP.
6. **Hôte** : utilisateur actif de l'entité. La notification se fait par l'événement `visitor.arrived` et la liste des visiteurs sur site ; l'email/SMS viendra avec le module 5.
7. **Unicité** : un visiteur ne peut avoir qu'une seule visite « sur site » à la fois ; le numéro de badge est unique parmi les visites sur site d'un même site.
8. **Pas de suppression** : une visite est clôturée, refusée, annulée ou anonymisée, jamais effacée.
9. **Clé UUID** (`OmniModel`).

## 4. Hypothèses

- H1. Un visiteur est une personne (`Contact.kind = person`) ; une société est une organisation (`Contact.kind = company`).
- H2. L'accueil crée le contact s'il n'existe pas ; le dédoublonnage de 9 s'applique (nom, téléphone, email).
- H3. Un visiteur ne peut être sur site que dans un seul lieu à la fois.
- H4. La durée de conservation est fixée par l'administration ; 12 mois par défaut.
- H5. Le registre est un traitement de sécurité : pas de photo, pas de données de santé, pas de donnée sensible au-delà de la pièce d'identité et de la plaque.

## 5. Points ouverts

1. **Pré-enregistrement** : add-on (catalogue) ou fonction du MVP ? (recommandé : add-on, le MVP reste l'accueil de passage).
2. **Badge** : numéro seul en MVP, ou badge imprimé / QR dans un add-on ?
3. **Pièce d'identité** : obligatoire selon le site, ou toujours facultative ? (proposé : facultative, sensible).
4. **Contacts visiteurs** : créer un Contact pour chaque visiteur peut polluer le CRM ; faut-il un tag `visiteur` et une archive automatique après la visite ?
5. **Chiffrement au repos** : les champs sensibles (pièce, plaque) ne sont pas chiffrés en MVP ; à traiter avec le module 6 ou 125.
