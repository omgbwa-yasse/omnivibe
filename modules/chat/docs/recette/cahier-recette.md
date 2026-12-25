# 15 Messagerie interne — Cahier de recette

Couvert par `modules/chat/tests/test_chat.py` (18 tests).

| N° | Scénario | Résultat attendu |
|---|---|---|
| R01 | Contrat, données par défaut, isolement | « general » créé ; canal invisible d'une autre entité |
| R02 | Noms de canaux | Normalisés ; trop court ou ponctué refusé ; créateur administrateur (RG01) |
| R03 | Canal privé | Invisible des non-membres, y compris du gestionnaire ; visible après invitation (RG02) |
| R04 | Rejoindre, écrire, annonces, quitter | RG03, RG12 |
| R05 | Canaux d'unité | Membres = affectés ; nouvelle affectation ajoutée ; impossible de quitter (RG07) |
| R06 | Canal archivé | Lecture seule puis réactivé (RG11) |
| R07 | Messages directs et groupes | Paire unique, membres figés, plafond, personne d'une autre entité refusée (RG08) |
| R08 | Non-lus, mentions, fils, notification | Compteurs, réponse comptée, notification au mentionné seulement |
| R09 | Modifier et supprimer | Auteur seul, dans le délai ; « message supprimé » (RG04) |
| R10 | Modération | Motif obligatoire, journal, export, rétablissement (RG05) |
| R11 | @canal dans un grand canal | Réservé aux administrateurs (RG06) |
| R12 | Mention d'unité | Les membres de l'unité présents sont mentionnés |
| R13 | Réactions, épingles, enregistrés | Bascule ; épingle par l'administrateur ; enregistrés personnels |
| R14 | Fichiers | Empreinte ; trop gros refusé ; pas sur le message d'autrui (RG09) |
| R15 | Présence | « Ne pas déranger » sans notification ; statut inconnu refusé |
| R16 | Conservation | Rien à 0 ; purge au-delà, épinglés gardés (RG10) |
| R17 | Routes de l'écran | Envoi, flux incrémental, parcourir, ouvrir, annuaire, présence, canal privé refusé |
| R18 | Événements | Tous les événements publiés sont déclarés |
