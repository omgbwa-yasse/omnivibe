# 81 Omni Studio

Constructeur sans code : chaque organisation crée **ses propres modules** (objets, champs, formules, règles), utilisables aussitôt (application générée, recherche globale, assistant IA), et peut les **publier pour la communauté**.

- **Ne modifie jamais les autres modules** : un objet Studio peut seulement *lire* un objet natif (lien, fiche complémentaire).
- **Aucun code exécuté** : formules et conditions dans un langage borné (`expressions.py`, analyse par liste blanche).
- **Droits** : par objet, dans le moteur du noyau (`studio.<module>.<objet>.<action>`) ; données personnelles masquées sans droit.
- **Paquets** signés Ed25519 et versionnés (SemVer, licence SPDX), relus avant publication, vérifiés à l'installation ; modules installés en lecture seule (dupliquer pour adapter), mises à jour sans perte de données.
- **Écrans** : `/studio` (modules, place de marché, relecture), `/studio/<module>` (concepteur), `/studio/apps/<module>/<objet>` (application).

Documentation : [docs/](docs/02-fonctionnalites.md).