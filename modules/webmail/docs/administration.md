# 138 Messagerie électronique — Guide d'administration

1. **Clé de chiffrement** : générez une clé
   `python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"` et placez-la
   dans `OMNI_SECRETS_KEY` avant de saisir le premier mot de passe. Changer la clé rend les mots de passe
   enregistrés illisibles : il faut alors les ressaisir.
2. **Sécurité** : laissez P05 à « non » ; renseignez P06 (ex. `exemple.org`) pour interdire tout autre serveur.
3. **Boîte de service** : créez le compte en cochant « boîte partagée », puis ajoutez les délégués (droit
   d'envoi au cas par cas).
4. **Planification** : `python manage.py webmail_sync` toutes les 5 minutes, et avec `--daily` chaque nuit.
5. **Surveillance** : indicateurs « comptes en erreur », « envois en échec », « doublons à trancher » ; le journal
   *Synchronisations* donne le détail de chaque passage.
