# Listes de sanctions ONU, UE, OFAC

Les listes officielles chargées chaque nuit dans les listes de surveillance du pack LBC/FT.

- Sources : ONU (XML consolidé), UE (fichier FSF 1.1, jeton gratuit `OMNI_EU_FSF_TOKEN`), OFAC (SDN.XML). Lecteurs testés le 24/12 sur les vrais fichiers ONU (1 008 inscriptions) et OFAC (19 635).
- Un téléchargement raté garde la liste précédente. Les fichiers qui déclarent des entités XML sont refusés.
- Le filtrage des transferts reste celui du pack (`compliance_aml.screen_name`) : avec les trois listes complètes, compter 1 à 2 s par contrôle.
- Écran `/sanctions-lists` : état des listes, mise à jour, vérification d'un nom.
