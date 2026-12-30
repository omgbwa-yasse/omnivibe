# Changelog

## 0.3.0 — 2026-12-30

- Comptes connectés en un clic depuis `/marketing/social/accounts` : Facebook, Instagram et LinkedIn ; déconnexion et reconnexion.
- LinkedIn : publier (texte et image) sur une page d'entreprise, lire les commentaires et y répondre ; page de démonstration.
- Alerte une semaine avant la fin d'une autorisation ; un compte déconnecté met ses publications en attente.

## 0.2.0 — 2026-12-30

- L'add-on s'appelle « Réseaux sociaux » ; écrans `/marketing/social`, `/marketing/social/new` et `/marketing/social/comments`.
- Un contenu se publie sur plusieurs réseaux et plusieurs comptes ; il passe « publié » quand plus rien n'est en attente.
- Commentaires Facebook et Instagram : reçus par le webhook ou relus toutes les 15 minutes ; répondre, masquer, confier, classer, créer une piste CRM.
- Corrigé : la validation et le droit de publier sont contrôlés avant l'envoi. Avant, un contenu non validé pouvait partir sur le réseau.
- Corrigé : un contenu annulé n'est plus envoyé ; deux tâches simultanées n'envoient plus deux fois la même publication.

## 0.1.0 — 2026-12-26

- Première version.
