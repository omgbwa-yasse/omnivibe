from django.utils.translation import get_language

FR = {"publication": "publication sur les réseaux", "Scheduled": "Programmée", "Published": "Publiée",
      "Failed": "En échec", "Cancelled": "Annulée", "content": "contenu", "Meta account": "compte Meta",
      "network": "réseau", "Empty: the channel of the content": "Vide : le canal du contenu",
      "scheduled by": "programmée par", "attempts": "tentatives", "post id": "identifiant de la publication",
      "link of the post": "lien de la publication", "published at": "publiée le", "error": "erreur",
      "comment": "commentaire", "in reply to": "en réponse à", "comment id": "identifiant du commentaire",
      "written by us": "écrit par nous", "written by": "écrit par", "author id": "identifiant de l'auteur",
      "posted at": "écrit le", "hidden": "masqué", "assigned to": "confié à", "lead": "piste",
      "connected account": "compte connecté", "page id": "identifiant de la page",
      "authorisation until": "autorisé jusqu'au", "renewed by itself": "renouvelé automatiquement",
      "To handle": "À traiter", "Answered": "Répondu", "Closed": "Classé"}

# Refusals of the rules (services.py), written in English in the code.
MESSAGES = {
    "Only Facebook, Instagram and LinkedIn are connected.":
        "Seuls Facebook, Instagram et LinkedIn sont connectés.",
    "Choose an active account of the entity.":
        "Choisissez un compte actif de l'entité.",
    "This account does not publish on this network.":
        "Ce compte ne publie pas sur ce réseau.",
    "This account is disconnected: connect it again.":
        "Ce compte est déconnecté : reconnectez-le.",
    "LinkedIn cannot hide a comment: delete it on LinkedIn.":
        "LinkedIn ne permet pas de masquer un commentaire : supprimez-le sur LinkedIn.",
    "Unknown network.":
        "Réseau inconnu.",
    "Unknown account.":
        "Compte introuvable.",
    "This network is not set up on this server yet.":
        "Ce réseau n'est pas encore configuré sur ce serveur.",
    "This connection has expired. Start again.":
        "Cette connexion a expiré. Recommencez.",
    "No page was given: you must manage a page and choose it in the window.":
        "Aucune page reçue : il faut administrer une page et la choisir dans la fenêtre de connexion.",
    "This account has no Facebook page.":
        "Ce compte n'a pas de page Facebook.",
    "Instagram needs an Instagram account and a visual.":
        "Instagram demande un compte Instagram et un visuel.",
    "This content is already closed.":
        "Ce contenu est déjà publié ou annulé.",
    "This content is already scheduled on this network.":
        "Ce contenu est déjà programmé sur ce réseau.",
    "This content must be approved first.":
        "Ce contenu doit d'abord être validé.",
    "Whoever scheduled this content may not publish it.":
        "La personne qui l'a programmé n'a pas le droit de publier.",
    "This publication is closed.":
        "Cette publication est déjà terminée.",
    "This content is cancelled.":
        "Ce contenu est annulé.",
    "Choose at least one network.":
        "Choisissez au moins un réseau.",
    "Write the text or add a visual.":
        "Écrivez le texte ou ajoutez un visuel.",
    "Invalid date or time.":
        "Date ou heure invalide.",
    "This date is already past.":
        "Cette date est déjà passée.",
    "Comments come from the networks.":
        "Les commentaires viennent des réseaux.",
    "This comment is ours.":
        "Ce commentaire est le nôtre.",
    "Write the answer.":
        "Écrivez la réponse.",
    "This person may not answer the comments of this entity.":
        "Cette personne n'a pas le droit de répondre aux commentaires de cette entité.",
    "The CRM is off for this entity.":
        "Le CRM est désactivé pour cette entité.",
    "This comment already has its lead.":
        "Ce commentaire a déjà sa piste.",
    "Give a phone number or an e-mail: ask for it in your answer.":
        "Indiquez un téléphone ou un e-mail : demandez-le dans votre réponse.",
    "The simulator only works with a demonstration account.":
        "Le simulateur ne marche qu'avec un compte de démonstration.",
    "Publish it first.":
        "Publiez-la d'abord.",
    "Switch the add-on on for this entity first.":
        "Activez d'abord l'add-on pour cette entité.",
}


def message(text: str) -> str:
    return MESSAGES.get(text, text) if (get_language() or "fr").startswith("fr") else text
