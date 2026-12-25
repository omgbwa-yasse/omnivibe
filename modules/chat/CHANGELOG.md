# Changelog — 15 Messagerie interne

## 0.1.0 — 23/12/2026
Première version.

- Canaux publics, privés, d'annonces ; canal « general » installé ; un canal par unité synchronisé avec les
  affectations (à chaque changement et chaque nuit).
- Messages directs (une seule conversation par paire) et discussions de groupe (au plus P02 personnes).
- Fils de réponses, réactions, mentions `@identifiant`, `@CODE-UNITÉ`, `@canal`, épingles, messages enregistrés.
- Modification et suppression par l'auteur pendant P04 minutes ; fichiers avec empreinte (plafond P05).
- Non-lus et mentions non lues par canal, sourdine, statut de présence (« ne pas déranger » coupe les notifications).
- Modération : masquer / rétablir avec motif, export d'un canal, journal.
- Conservation P07 (les messages épinglés sont gardés).
- Écran `/chat` en Next.js avec relais serveur (le jeton ne quitte pas le serveur).
- 18 tests.
