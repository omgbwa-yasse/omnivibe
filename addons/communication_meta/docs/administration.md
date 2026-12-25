# communication_meta — Guide d'administration

## Essayer sans compte Meta
Créez un compte avec le fournisseur **Démonstration** dans **Communication > Comptes WhatsApp et Meta**. Le bouton **Simuler un message reçu** fait arriver un message dans la boîte, exactement comme Meta l'enverrait. **Simuler remise et lecture** fait passer vos réponses à « remis » puis « lu ».

## Connecter un vrai numéro WhatsApp Business
1. Dans le gestionnaire Meta Business, créez une application de type « Business » et ajoutez le produit **WhatsApp**.
2. Relevez l'**identifiant du numéro** (Phone number ID) et l'**identifiant du compte WhatsApp Business** (WABA ID).
3. Créez un **utilisateur système**, donnez-lui l'accès au compte WhatsApp et générez un **jeton permanent** avec les droits `whatsapp_business_messaging` et `whatsapp_business_management`.
4. Relevez le **secret de l'application** (Paramètres > Général).
5. Dans Omni, connectez un compte « Numéro WhatsApp Business », fournisseur **API Graph de Meta**, avec ces quatre valeurs. Le jeton et le secret sont chiffrés et ne sont plus jamais affichés.
6. Copiez l'**adresse du webhook** et le **jeton de vérification** affichés par Omni dans la configuration WhatsApp de l'application Meta, puis abonnez le champ `messages`. Meta vérifie l'adresse : l'état « Webhook vérifié par Meta » apparaît.
7. Cliquez sur **Tester la connexion**, puis **Synchroniser les modèles**.

## Connecter une page Facebook et Instagram
Même démarche avec le produit **Messenger** (et **Instagram**) : identifiant de la page, identifiant du compte Instagram lié, jeton de page permanent (`pages_messaging`, `instagram_manage_messages`), secret de l'application. Abonnez la page aux champs `messages`, `message_deliveries` et `message_reads`. Un canal Instagram est créé dans la boîte s'il n'existe pas.

## Production
- Définissez `OMNI_SECRETS_KEY` (une clé Fernet). Sans elle, la clé dérive de `SECRET_KEY` et changer celle-ci rendrait les jetons illisibles.
- Définissez `OMNI_PUBLIC_API_URL` avec l'adresse publique en HTTPS : Meta n'appelle que des adresses HTTPS.
- Les modèles WhatsApp se créent et se font approuver dans le gestionnaire Meta ; synchronisez-les ensuite dans Omni.
