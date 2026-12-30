# Menu latéral (mode « barre de gauche »)

Proposition du 26/12/2026, à valider avant le code. Le prototype interactif accompagne ce fichier.

## 1. Le principe

Aujourd'hui, la barre du haut d'Omni porte deux choses :

1. la navigation générale (logo, applications épinglées, recherche, compte) ;
2. le menu du module ouvert (`lib/module-menus.ts` pour les modules de base, `appMenu()` lisant le schéma pour les modules `/apps`), avec des listes déroulantes et un bouton « Plus ».

Le mode latéral est **une option, désactivée par défaut**. On l'active dans le menu du compte (« Menu latéral ») ou avec le raccourci `Alt+M`. Le choix est gardé par utilisateur (cookie `omni_nav=side` et préférence du profil).

Quand le mode est actif :

- la barre du haut garde **seulement** le logo, le nom du module, la recherche, l'assistant, les notifications et le compte ;
- **aucun bouton du module ne reste dans la barre du haut** : ils sont tous dans le menu de gauche, qui devient l'autre façon de naviguer, pas un doublon ;
- le menu de gauche peut se replier en une colonne d'icônes (56 px) et se déplier (240 px). L'état est gardé.

## 2. Structure du menu de gauche

```
┌──────────────────────────┐
│ [icône] Nom du module    │  en-tête : retour à l'accueil du module
├──────────────────────────┤
│ ★ Bouton épinglé 1       │  de 3 à 5 boutons épinglés
│ ★ Bouton épinglé 2       │  (les plus utilisés au quotidien)
│ ★ Bouton épinglé 3       │
│ [+ Nouveau …]            │  une action de création, mise en avant
├──────────────────────────┤
│ ▾ CATÉGORIE 1            │  de 1 à 4 catégories repliables
│     Bouton               │  (chaque catégorie : de 2 à 7 boutons)
│     Bouton               │
│ ▸ CATÉGORIE 2            │
│ ▸ CATÉGORIE 3            │
├──────────────────────────┤
│ Statistiques             │  pied : toujours au même endroit
│ Configuration            │
└──────────────────────────┘
```

### Les règles

| Règle | Valeur | Loi UX |
|---|---|---|
| Boutons épinglés | 5 au plus, création incluse (6 si le dernier serait seul dans « Autres ») | Hick : peu de choix au premier regard |
| Catégories | 4 au plus | Miller : des blocs faciles à garder en tête |
| Boutons par catégorie | 7 au plus, sinon on scinde | Miller |
| Création | un seul bouton « Nouveau … » de couleur pleine, le seul de ce style | Von Restorff : ce qui compte se voit |
| Statistiques et Configuration | toujours en pied de menu, dans le même ordre, dans tous les modules | Jakob : le même endroit partout |
| Taille d'un bouton | 36 px de haut, toute la largeur est cliquable | Fitts |
| Compteurs (« À traiter 12 ») | seulement sur les files de travail, jamais sur les référentiels | Von Restorff, Peak-End |
| Catégories repliées | celle de la page ouverte se déplie seule, les autres restent repliées | Tesler : la complexité reste là, mais rangée |
| Ouverture d'une page | changement de vue immédiat, menu affiché sans attendre le serveur | Doherty : sous 400 ms |
| Libellés | courts (deux ou trois mots), un verbe pour les actions | Postel : on comprend vite, on clique sans hésiter |

### Ce qui est épinglé

On épingle, dans cet ordre :

1. **la file de travail du jour** : « À traiter », « Mes tâches », « Mon planning » ;
2. **la liste principale** du module : Employés, Dossiers, Opportunités ;
3. **ce qui attend une décision** : Validations, En retard, Relances à envoyer ;
4. **l'action de création principale**, en dernier, avec son style propre.

Ne sont jamais épinglés : les référentiels, les paramètres, les rapports, les lignes (sous-fiches) et les journaux techniques.

### Les catégories

Quand c'est possible, on reprend les mêmes noms d'un module à l'autre (Jakob) :

- **Activité** : le travail courant qui n'est pas épinglé ;
- **Suivi** : rapports, échéances, historiques, contrôles ;
- **Référentiels** : les listes de base (types, tarifs, lieux, barèmes) ;
- des noms propres au métier quand le module en a déjà (« Douane », « Salle de lecture », « Crédit »).

« Configuration » et « Statistiques » ne sont pas des catégories : ils sont dans le pied du menu.

## 3. La déclaration

### Modules de base (menus écrits à la main)

On ajoute un champ facultatif `side` à `ModuleMenu` dans `lib/module-menus.ts` :

```ts
export type SideGroup = { fr: string; en: string; items: MenuItem[] };
export type SideMenu = {
  pinned: MenuItem[];        // 5 au plus, la création incluse
  create?: MenuItem;         // le bouton « Nouveau … » mis en avant
  groups: SideGroup[];       // 4 au plus
  stats?: boolean;           // « Statistiques » en pied (oui par défaut)
  config?: MenuItem;         // « Configuration » en pied
};
```

En pratique, il n'y a pas de champ `side` : le menu latéral est calculé à partir de `items`. L'ordre des entrées fixe les boutons épinglés. Le bouton de création est reconnu par `/new`, « Nouveau … » ou `create: true`.

### Modules `/apps` (lus dans le schéma)

Le backend déclare déjà `group` sur chaque ressource (les catégories). Les boutons épinglés et le bouton de création se déclarent en une ligne, à la fin du `urls.py` du module :

```python
from omni.vertical import side_menu

side_menu(M, "leads", "opportunities", "activities", create="leads")   # CRM
```

Le schéma expose `pin` et `create`. `appMenu()` place les listes épinglées en tête et ajoute « Nouveau … », qui ouvre le formulaire de la liste (`?new=1`). Le menu de gauche (`components/side-nav.tsx`) les classe (voir plus bas). `tests/test_side_menu.py` vérifie les limites pour tous les modules.

### Calcul par défaut (quand rien n'est déclaré)

1. Épinglés : la première ressource de chacun des trois premiers groupes, puis « Nouveau » sur la première ressource.
2. Catégories : les groupes du schéma, dans leur ordre, sans les sous-fiches (`part_of`). S'il y en a plus de quatre, on garde les trois premiers et le reste va dans « Autres ».
3. Les groupes « Référentiels », « Paramétrage », « Configuration » vont dans « Configuration », en pied.
4. Un module sans groupes (la plupart des modules sectoriels) : les 3 premières ressources sont épinglées, le reste forme une catégorie « Activité ».

Ce calcul couvre tous les modules dès le premier jour. Le classement ci-dessous sert aux déclarations faites à la main.

## 4. Le classement par module

Notation : **Épinglés** (★ = bouton de création mis en avant) · **Catégories** · **Pied** (S = Statistiques, C = Configuration).

### 4.1 Travail quotidien

| Module | Épinglés | Catégories | Pied |
|---|---|---|---|
| Courrier `/mail` | À traiter · En retard · Tous · ★ Enregistrer | **Sens** : Entrants, Sortants | S |
| Tâches `/tasks` | Mes tâches · Mon unité · Tableau · ★ Nouvelle tâche | **Suivi** : Terminées | S |
| Agenda `/calendar` | Agenda · ★ Nouvel événement | **Suivi** : Calendriers, Rapports | S |
| Contacts `/contacts` | Contacts · ★ Nouveau contact | — | S |
| Projets `/projects` | Projets · Portefeuille · Demandes de projet · ★ Nouveau projet | — | S |
| Tableaux de bord `/dashboards` | Tableaux de bord · Alertes | — | — |
| Assistant `/assistant` | Conversation · Compétences | — | C |
| Workflows `/apps/workflows` | Demandes · Étapes à décider · Circuits · ★ Nouvelle demande | **Demandes** : Listes de contrôle, Signatures, Pièces, Observateurs, Journal · **Délégations** : Délégations et intérims, Liens de décision externe · **Automatisations** : Déclencheurs, Versions, Exécutions | S · C (Catégories, Calendriers ouvrés, Jours fériés) |
| Espaces de travail `/apps/workplaces` | Espaces · Fil d'activité · Documents · Conversations | **Membres** : Membres, Groupes, Invitations, Demandes d'adhésion · **Documents** : Dossiers, Droits, Liens de partage, Favoris, Recherches · **Échanges** : Forum, Actualités | S · C |
| Bureau `/office` | Mes documents · Récents · Partagés · Favoris | Corbeille, Modèles | C |
| Webmail `/apps/webmail` | E-mails · Conversations · Pièces jointes | **Tri** : Règles, Étiquettes, Doublons · **Comptes** : Comptes, Délégués, Dossiers, Synchronisations | C |
| Discussion `/apps/chat` | Canaux · Messages enregistrés · Fichiers | **Administration** : Statuts, Journal de modération | C |
| Console IA `/apps/ai_shell` | Commandes à confirmer · Journal des commandes | **Accès** : Jetons MCP, Politiques par module | — |

### 4.2 Ressources humaines

| Module | Épinglés | Catégories | Pied |
|---|---|---|---|
| Dossiers RH `/hr` | Employés · Validations · ★ Nouvel employé | **Documents** : Attestations, Procédures disciplinaires · **Suivi** : Rapports | S · C |
| Temps et congés `/attendance` | Mon temps · Mon équipe · Validations | **Suivi** : Périodes, Rapports · **Pointage** : Zones de pointage, Tentatives, Règles de validation | S · C |
| Planning `/shifts` | Mon planning · Planification · Validations | **Organisation** : Planifications automatiques, Créneaux proposés · **Suivi** : Rapports | S · C |
| Paie `/payroll` | Bulletins · Période · Rappels | **Avances** : Prêts et avances, Échéances · **Suivi** : Rapports | S · C |
| Formation `/training` | Accueil · Sessions · Catalogue · Plan | **Compétences** : Compétences, Habilitations · **Financement** : Financements, Évaluations à froid · **En ligne** : Formations en ligne, Apprenants | S · C |
| Recrutement `/recruitment` | Accueil · Candidats · Offres · Demandes | **Suivi** : Rapports | S · C |
| Santé et sécurité `/ohs` | Accueil · Incidents · Actions · Inspections | **Prévention** : Document unique, Permis de travail, EPI, Consignations · **Santé** : Visites médicales, Produits chimiques, Expositions | S · C |
| Utilisateurs `/users` | Utilisateurs · Profils et droits | **Avancé** : Droits individuels | — |
| Organisation `/organization` | Organigramme · Postes | — | C |

### 4.3 Finance

| Module | Épinglés | Catégories | Pied |
|---|---|---|---|
| Comptabilité `/accounting` | Écritures · Balance · États financiers · TVA · Plan de comptes · ★ Nouvelle écriture | **Écritures liées** (add-ons actifs) : Ventes et achats, Paie, Stock · **Compléments** (add-ons actifs) : États SYSCOHADA et DSF, Consolidation, Retraitement IFRS, Archive des factures | S · Exercices et clôtures |
| Analytique `/analytic` | Résultat par section · À ventiler · Lignes analytiques | — | S · C (Axes et règles) |
| Budgets `/budgets` | Budgets et exécution · Engagements des achats | — | S |
| Immobilisations `/fixed-assets` | Biens · Registre et dotations · Inventaires | — | S · C (Catégories) |
| Paiements `/payments` | À confirmer · Encaissements · Décaissements · Lots | — | S · C (Moyens de paiement) |
| Recouvrement `/collections` | Balance âgée · Relances à envoyer · Dossiers | — | S · C (Scénarios) |
| Trésorerie `/treasury` | Position · Rapprochements · Comptes | — | S · C |
| Fiscalité `/taxes` | Déclarations · Échéances | — | S · C |
| Microfinance `/apps/microfinance` | Sociétaires · Comptes d'épargne · Crédits · Journées de caisse | **Épargne** : Opérations, Ordres permanents, Parts sociales · **Crédit** : Analyses, Garanties, Comités, Décisions, Échéances, Remboursements · **Recouvrement** : Actions, Restructurations, Provisions · **Caisse** : Transferts de caisse | S · C |
| Transfert d'argent `/apps/money_transfer` | Transferts · Opérations de change · Fonds de caisse · ★ Nouveau transfert | **Liquidité** : Mouvements, Approvisionnements, Arrêtés de caisse · **Commissions** : Relevés, Règlements · **Réseau** : Points de service, Correspondants | S · C |
| Tontines `/apps/tontines` | Séances · Cotisations · Tontines · Caisse | **Bénéficiaires** : Enchères, Versements du lot, Cessions, Échanges de rang · **Caisse** : Prêts, Remboursements, Aides, Clôture · **Séance** : Présences, Amendes, Dettes | S · C |
| Courtage d'assurance `/apps/insurance_brokerage` | Polices · Sinistres · Échéancier de prime · Demandes de cotation | **Polices** : Avenants, Attestations, Objets assurés · **Primes** : Encaissements, Bordereaux, Commissions · **Clients** : Offres, Mandats, Réclamations | S · C |

### 4.4 Commercial et communication

| Module | Épinglés | Catégories | Pied |
|---|---|---|---|
| CRM `/apps/crm` | Pipeline (kanban) · Pistes · Opportunités · Activités · ★ Nouvelle piste | **Pistes** : Doublons, Envois des formulaires · **Relances** : Séquences, Inscriptions · **Équipes** : Équipes, Territoires, Domaines · **Suivi** : Entonnoir et prévisions, Objectifs | S · C |
| Marchés publics `/apps/public_tenders` | Avis · Réponses · Pièces du dossier · Marchés · ★ Nouvel avis | **Veille** : Lots, Acheteurs, Alertes · **Réponses** : Grille de décision, Bordereau des prix, Groupement, Questions, Ouverture des plis, Recours · **Coffre** : Documents, Références, Personnel clé, Cautions · **Marchés obtenus** : Ordres de service, Avenants, Décomptes, Réceptions | S · C (Types de pièces, Critères, Motifs de perte, Règles des pays, Jours fériés) |
| Marketing `/apps/marketing` | Campagnes · Publications · Abonnés | **Audiences** : Abonnés, Segments, Exclusions · **Campagnes** : Liens suivis, Coûts · **Modèles** : Modèles de message · **Réseaux sociaux** (`/marketing/social`, add-on `marketing_social_publish`) | S · C |
| Communication `/apps/communication` | Boîte de réception · Annonces internes · Communiqués de presse | **Boîte** : Canaux, Agents, Réponses types · **Presse** : Journalistes, Envois, Retombées · **Marque** : Charte, Plans, Actions · **Comptes** : WhatsApp et Meta | S · C |
| Ventes `/apps/sales` | Pièces de vente · Paiements · ★ Nouvelle pièce | **Stock** : Sorties de stock · **Prix** : Listes de prix | S · C |
| Achats `/apps/purchases` | Bons de commande · Réassort · Appels d'offres · ★ Nouveau bon | **Prix** : Prix fournisseur | S · C |
| Contrats `/apps/contracts` | Contrats · Facturation · ★ Nouveau contrat | **Suivi** : Avenants | S · C (Types) |
| Abonnements `/apps/subscriptions` | Abonnements · Impayés et relances | — | S · C (Formules) |
| Produits `/products` | Produits · ★ Nouveau produit | — | S · C |
| Stock `/apps/stock` | Stocks disponibles · Mouvements · Inventaires | **Organisation** : Magasins, Lots, Règles de réapprovisionnement | S · C |
| Caisse `/apps/pos` | Sessions de caisse · Tickets · Règlements | — | S · C (Caisses) |
| Boutique `/apps/shop` | Promotions · Comptes fidélité | **Catalogue** : Attributs, Déclinaisons | S |
| Grossiste `/apps/wholesale` | Tournées · Retours client · Listes de prix | **Commerciaux** : Commerciaux, Tournées-types | S · C |
| Quincaillerie `/apps/hardware_store` | Comptes crédit · Paliers de prix | — | S · C (Unités de vente) |

### 4.5 Qualité, conformité, juridique

| Module | Épinglés | Catégories | Pied |
|---|---|---|---|
| Qualité `/quality` | Non-conformités · Actions · Revues | **Système** : Processus | S |
| Juridique `/legal` | Dossiers · Échéances | — | S · C |
| Audit interne `/internal-audit` | Missions · Suivi des recommandations · Plan d'audit | — | S · C |
| Données personnelles `/privacy` | Registre · Demandes · Violations | — | S · C |
| Conformité LBC `/apps/compliance_aml` | Alertes · Opérations · Vigilance clients | **Listes** : Listes de surveillance, Entrées, Risque pays · **Déclarations** : Lots de déclaration | S |
| Prudentiel `/apps/compliance_finance` | Rapports prudentiels · Classement des prêts | **Référentiels** : Normes, Taux d'usure | S |
| Cabinet `/apps/professional_firm` | Dossiers · Temps passés · Notes d'honoraires · Délais | **Dossier** : Parties, Équipe, Phases, Lettres de mission, Conflits, Pièces, Identification · **Facturation** : Fonds clients, Pré-factures, Encaissements, Débours | S · C |

### 4.6 Opérations, maintenance, transport

| Module | Épinglés | Catégories | Pied |
|---|---|---|---|
| Maintenance `/maintenance` | Bons de travail · Demandes · Équipements · ★ Nouveau bon | — | S · C |
| Helpdesk `/helpdesk` | Tickets · Matériel · Licences | — | S · C |
| Interventions `/field` | Planning · Mes interventions · Interventions | **Ressources** : Sites, Techniciens | S |
| Flotte `/fleet` | Livraisons · Tournées · Ma tournée | **Parc** : Véhicules | S · C |
| Coursiers `/apps/courier` | Courses · Tournées · Incidents · ★ Nouvelle course | **Livreurs** : Livreurs, Documents, Positions · **Argent** : Remises d'espèces, Rémunération, Reversements, Marchands · **Suivi** : Historique, Notes des clients | S · C |
| Transit `/apps/freight_forwarding` | Dossiers de transit · Cotations · Déclarations en douane · Suivi | **Dossier** : Documents, Colisage, Conteneurs, Transports, Litiges · **Douane** : Articles (codes SH) · **Finances** : Débours, Provisions, Sous-traitance | S · C |
| Transport voyageurs `/apps/passenger_transport` | Billets · Départs · Colis · ★ Vendre un billet | **Ventes** : Places, Bagages, Versements d'agence, Réclamations · **Voyages** : Équipages, Incidents, Frais · **Flotte** : Bus, Documents, Chauffeurs, Plans de places | S · C (Réseau) |
| Location de véhicules `/apps/vehicle_rental` | Réservations · Contrats de location · Flotte · États des lieux | **Location** : Options, Conducteurs, Prolongations · **Flotte** : Documents, Transferts, Immobilisations · **Après location** : Cautions, Dommages, Contraventions, Sinistres | S · C |
| Entreposage `/apps/warehousing` | Réceptions · Commandes de préparation · Stock par emplacement · Vagues | **Réception** : Lignes, Écarts, Rangements · **Stock** : Mouvements, Inventaires tournants, Articles clients · **Expédition** : Prélèvements, Colis (SSCC) · **Facturation** : Contrats, Grilles, Prestations, Relevés | S · C |
| Garage `/apps/garage` | Ordres de réparation · Rendez-vous · Devis · Pièces à commander | **Atelier** : Réceptions, Pointages, Sous-traitance, Contrôles, Véhicules de courtoisie · **Clients** : Véhicules clients · **Après-vente** : Garanties, Retours, Rappels, Campagnes | S · C |
| Chantiers `/apps/construction` | Chantiers · Situations de travaux · Journal de chantier | **Études** : Devis (DQE), Unités d'ouvrage · **Suivi** : Avancement, Sous-traitance, Sorties de matériaux | S |
| Fabrication `/apps/manufacturing` | Ordres de fabrication · Opérations · Nomenclatures · **+ Nouvel OF** | **Ingénierie** : Composants, Gamme opératoire · **Production** : Composants à consommer · **Suivi** : Rebuts, Arrêts, Contrôles qualité | S |
| Église `/apps/church` | Membres · Cultes et réunions · Dîmes et offrandes · Sujets de prière · **+ Nouveau membre** | **Communauté** : Foyers, Groupes · **Vie spirituelle** : Registres, Présences · **Finances** : Engagements · **Pastorale** : Visites | S |
| Associations `/apps/associations` | Associations · Sections · Accès (comptes, profils et droits) · Add-ons (choix par association) | Menu réservé à l'administrateur (`frontend/src/lib/association-admin.ts`) ; aucun menu sur l'index. La gestion courante se fait dans le portail : `/association/<slug>/manage` | S · C |
| Mines `/apps/mining` | Production · Tirs · Pesées | **Explosifs** : Explosifs, Registre · **Sites** : Titres, Sites, Produits · **Suivi** : Environnement | S |
| Station-service `/apps/fuel_station` | Relevés de pompe · Jaugeages · Livraisons | **Installations** : Cuves, Pompes, Postes | S |
| Réparation `/apps/repair_shop` | Fiches de réparation · Pièces | — | S |

### 4.7 Archives et documentation

| Module | Épinglés | Catégories | Pied |
|---|---|---|---|
| Archives `/archives` | Fonds · Dossiers · Plan de classement · ★ Nouvelle notice | **Organisation** : Métadonnées, Magasins | S |
| Archives historiques `/apps/historical_archives` | Unités de description · Registre des entrées · Communications · Lecteurs | **Description** : Indexation, Producteurs, Relations · **Magasins** : Bâtiments, Salles, Rayonnages, Contenants, Climat · **Conservation** : Constats, Traitements, Prêts, Supports, Fichiers, Intégrité · **Salle de lecture** : Reproductions, Bordereaux, Éliminations | S · C |
| Portail archives `/apps/historical_archives_portal` | Demandes en ligne · Comptes lecteurs | **Contenu** : Pages, Actualités, Fonds mis en avant, Journal des recherches | S |
| Bibliothèque `/apps/library` | Prêts · Réservations · Notices · Lecteurs | **Fonds** : Exemplaires, Types d'exemplaire · **Suivi** : Amendes | S · C |
| Musée `/apps/museum` | Objets · Mouvements · Expositions · Prêts | **Collections** : Entrées, Dénominations · **Conservation** : Constats, Restaurations | S · C |

### 4.8 Santé

| Module | Épinglés | Catégories | Pied |
|---|---|---|---|
| Hôpital `/apps/hospital` | Patients · Consultations · Hospitalisations · ★ Nouveau patient | **Soins** : Prescriptions, Actes et fournitures · **Services** : Services d'hospitalisation | S · C (Lits) |
| Laboratoire `/apps/laboratory` | Demandes d'analyses · Résultats | — | S · C (Catalogue) |
| Pharmacie `/apps/pharmacy` | Délivrances · Ordonnances · Médicaments | **Contrôle** : Registre des stupéfiants | S |
| Dentaire `/apps/dental` | Patients · Soins · Plans de traitement | **Dossier** : Schéma dentaire | S |
| Paramédical `/apps/paramedical` | Séances · Dossiers | — | S · C (Disciplines, Forfaits) |
| Opticien `/apps/optician` | Commandes d'équipement · Ordonnances de vue | — | S |
| Vétérinaire `/apps/veterinary` | Consultations · Animaux · Vaccinations | **Soins** : Soins et médicaments | S |
| Maison de retraite `/apps/nursing_home` | Résidents · Plan de soins · Prises de médicaments | **Soins** : Traitements · **Facturation** : Factures mensuelles | S · C (Chambres) |

### 4.9 Éducation et formation

| Module | Épinglés | Catégories | Pied |
|---|---|---|---|
| École `/apps/school` | Élèves · Classes · Notes · Absences | **Scolarité** : Inscriptions, Évaluations, Bulletins · **Frais** : Frais de scolarité, Factures · **Organisation** : Années, Niveaux, Matières, Trimestres | S · C |
| Université `/apps/university` | Inscriptions administratives · Notes d'examen · Sessions d'examens | **Pédagogie** : Inscriptions pédagogiques, UE, Parcours · **Diplômes** : Diplômes · **Organisation** : Facultés | S · C |
| Centre de formation `/apps/training_center` | Sessions · Inscriptions · Émargements | **Offre** : Programmes, Formateurs · **Suivi** : Attestations | S |
| E-learning `/apps/elearning` | Cours · Inscriptions · Devoirs rendus | **Contenu** : Leçons, Quiz, Questions · **Suivi** : Leçons suivies, Tentatives | S |

### 4.10 Agriculture et élevage

| Module | Épinglés | Catégories | Pied |
|---|---|---|---|
| Exploitation agricole `/apps/farming` | Interventions · Cycles culturaux · Lots de récolte | **Terres** : Parcelles, Cultures, Campagnes · **Ventes** : Ventes de lots · **Intrants** : Intrants | S · C |
| Élevage `/apps/livestock` | Animaux · Bandes · Registre sanitaire | **Suivi** : Pesées, Reproduction, Alimentation, Mortalités · **Ventes** : Ventes | S · C (Espèces) |
| Pêche `/apps/fishery` | Marées · Journal de pêche · Lots en élevage | **Aquaculture** : Bassins, Nourrissage, Pêches de contrôle, Qualité de l'eau · **Pêche** : Navires, Quotas, Repos biologique, Premières ventes | S · C |

### 4.11 Hôtellerie, loisirs, services

| Module | Épinglés | Catégories | Pied |
|---|---|---|---|
| Hôtel `/apps/hotel` | Réservations · Chambres · Ménage · ★ Nouvelle réservation | **Séjour** : Consommations | S · C (Types de chambre) |
| Restaurant `/apps/restaurant` | Commandes · Tables · Postes de cuisine | **Carte** : Plats, Recettes · **Salle** : Salles | S |
| Traiteur `/apps/catering` | Devis d'événement · Réservations de matériel | **Carte** : Lignes de menu · **Matériel** : Matériels | S |
| Boulangerie `/apps/bakery` | Ordres de production · Pertes | **Recettes** : Recettes, Ingrédients | S |
| Événements `/apps/events` | Événements · Billets · Locations | **Billetterie** : Types de billet · **Prestataires** : Prestataires, Articles de location | S |
| Cinéma `/apps/cinema` | Séances · Places vendues | **Programmation** : Spectacles, Salles | S |
| Parc de loisirs `/apps/leisure_park` | Billets · Passages à l'entrée · Files virtuelles | **Parc** : Attractions, Types de billet | S |
| Salle de sport `/apps/gym` | Passages · Réservations de cours · Cartes d'accès | **Cours** : Cours collectifs, Coachs | S |
| Club sportif `/apps/sports_club` | Licences · Matchs · Équipes | **Saison** : Saisons, Catégories d'âge, Compétitions | S |
| Salon de beauté `/apps/beauty_salon` | Passages · Soldes de forfait | **Offre** : Soins, Forfaits, Esthéticiennes | S |
| Pressing `/apps/laundry` | Dépôts · Articles déposés · Réclamations | — | S · C (Tarifs) |
| Pompes funèbres `/apps/funeral` | Dossiers funéraires · Cérémonies | **Organisation** : Prestations, Lieux de cérémonie | S |
| Agence de voyage `/apps/travel_agency` | Dossiers voyage · Prestations | **Offre** : Forfaits voyage | S |
| Rendez-vous `/apps/appointments` | Rendez-vous · Disponibilités | **Offre** : Prestations réservables, Prestataires | S |
| Adhésions `/apps/memberships` | Adhérents · Cotisations | — | S · C (Catégories) |
| Concession auto `/apps/car_dealer` | Véhicules · Essais · Ventes · Reprises | — | S |

### 4.12 Immobilier

| Module | Épinglés | Catégories | Pied |
|---|---|---|---|
| Gestion locative `/apps/property_rental` | Baux · Appels de loyer · Encaissements · Relances | **Patrimoine** : Biens, Équipements · **Baux** : Garanties, Révisions, États des lieux, Retenues · **Propriétaires** : Mandats, Relevés de gérance · **Travaux et charges** : Incidents, Dépenses, Régularisations | S · C |
| Copropriété `/apps/condominium` | Appels de fonds · Dépenses · Assemblées générales | **Copropriété** : Copropriétés, Lots, Clés et tantièmes · **Budget** : Budgets prévisionnels · **Assemblée** : Résolutions, Votes, Travaux | S |
| Formulaires `/apps/forms` | Réponses (compteur : reçues) · Formulaires · **Nouveau formulaire** | **Formulaires** : Formulaires, Champs · **Réponses** : Réponses · Configuration : Catégories | S |
| Site web `/apps/website` | Pages · Sites · Articles · **Nouvelle page** | **Sites** : Sites, Redirections, Visites · **Contenu** : Pages, Révisions, Menus, Médiathèque · **Blog** : Articles · Configuration : Thèmes, Catégories d'articles · **Add-ons des sites** (`/apps/website/addons`, choix par site) | S |
| Agence immobilière `/apps/real_estate_agency` | Mandats · Visites · Prospects · Offres | **Ventes** : Ventes conclues, Commissions · **Biens** : Biens proposés | S |

### 4.13 Administration de la plateforme

| Module | Épinglés | Catégories | Pied |
|---|---|---|---|
| Entités `/entities` | Entités · ★ Nouvelle entité | — | — |
| Modules `/modules` | Installés · Marketplace | — | — |
| Paramètres `/settings` | Général · Webhooks | **Données** : Sauvegardes, Imports, Stockage (NAS) · **Intégrations** : Connecteurs | — |
| Journal d'audit `/audit` | Journal | — | — |
| Abonnement `/billing` | Mon abonnement | **Avancé** : Administration | — |
| Statistiques `/statistics` | Vue d'ensemble · Par module | — | — |

## 5. Les add-ons

Un add-on qui ajoute des écrans à un module (par exemple `ohs_medical` → Santé et sécurité) **ne crée pas de bouton épinglé**. Ses écrans rejoignent une catégorie du module hôte, déclarée dans son manifeste (`side_group: "Santé"`). Sans déclaration, ils vont dans une catégorie « Compléments ». On garde ainsi les cinq boutons épinglés du module, quel que soit le nombre d'add-ons installés (Hick).

## 6. Les étapes

1. Valider ce classement et le prototype.
2. Préférence « Menu latéral » (compte + `Alt+M`), cookie et profil.
3. Composant `SideNav` + masquage des boutons du module dans `TopBar` quand le mode est actif.
4. Champ `side` dans `module-menus.ts` pour les modules de base, puis `pin` / `create` dans le schéma des modules `/apps`, calcul par défaut pour les autres.
5. Compteurs sur les files de travail (À traiter, Validations, En retard).
6. Tests : bascule entre les modes, page ouverte mise en évidence, catégorie dépliée seule, mode replié au clavier.
