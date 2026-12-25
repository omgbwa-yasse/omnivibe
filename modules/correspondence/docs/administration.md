# Correspondances — guide d'administration

Destinataire : l'administrateur du module (droit `correspondence.admin`) et l'administrateur de l'installation.

## Ordre de configuration recommandé

1. **Unités destinataires** : créer au moins une unité dans la structure organisationnelle (contrôle bloquant C01).
2. **Numérotation** (P01, P02) : Configuration → Correspondances. Gabarit avec `{SEQ:n}` une seule fois (C02), jetons `{ENTITY}`, `{YYYY}`, `{YY}`, `{MM}`. Exemple : `CE-{ENTITY}-{YYYY}-{SEQ:5}`. L'aperçu affiche le prochain numéro. **Le format est verrouillé dès le premier courrier de l'année** : le régler avant la mise en service.
3. **Délai par défaut** (P03) : 15 jours calendaires ; 0 désactive l'échéance automatique.
4. **Droits** : voir le tableau ci-dessous.
5. **Add-ons** : « Tâches de traitement » et « Documents numériques » (ce dernier exige l'Archivage configuré).

## Paramètres

| Code | Réglage | Défaut | Quand le changer |
|------|---------|--------|------------------|
| P01 | Format des entrants | `IN-{YYYY}-{SEQ:5}` | Convention de numérotation de l'organisation |
| P02 | Format des sortants | `OUT-{YYYY}-{SEQ:5}` | Idem |
| P03 | Délai de traitement | 15 jours | Charte d'accueil ou délai légal de réponse |

## Droits à attribuer

| Droit | Pour qui |
|-------|----------|
| `add_mail`, `change_mail` | Bureau du courrier |
| `assign_mail` | Secrétaire général, chef du courrier |
| `process_mail`, `close_mail` | Chefs d'unité et agents traitants, **périmètre unité** |
| `dismiss_mail` | Secrétaire général |
| `view_confidential_mail` | Le moins de personnes possible |
| `admin` | Administrateur du module |

## Copier la configuration

Configuration → Correspondances → **Exporter (YAML)**, puis **Simuler** et **Importer** dans l'autre entité.

## Exploitation

- La migration `0002_core_sequences` a repris les anciens compteurs : aucun numéro existant ne change.
- Pas de tâche planifiée au MVP.
