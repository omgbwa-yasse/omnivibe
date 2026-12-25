# 14 Archivage — Étape 11 : traçabilité et contrôle qualité

## Matrice de traçabilité

Tests web : `tests/e2e/test_web_flow.py`. Add-on : `addons/correspondence_documents/tests/test_attach.py`.

| Activité | Service | Endpoint | Écran | Tests |
|----------|---------|----------|-------|-------|
| A01 Plan de classement | `save_node` | `GET/POST /api/v1/archives/plan`, `PATCH …/plan/{id}` | `/archives/plan` | `test_a01_*` (2), `test_api_checklist_and_plan`, web `test_a01_a02_*` |
| A02 Liste de contrôle | `selectors.checklist`, `is_configured` | `GET …/plan/checklist` | `/archives/plan`, bandeau `/archives` | `test_a02_checklist`, `test_a03_filing_refused_until_configured`, add-on `test_inactive_until_archives_configured` |
| A03 Déposer | `file_document`, `files.check_upload` | `POST /api/v1/archives/documents` (multipart) | `/archives/new` | `test_a03_*` (5, dont 3 fichiers refusés), `test_api_file_multipart_and_errors`, web `test_a03_a07_*` |
| A04 Nouvelle version | `add_version` | `POST …/{id}/versions` | Fiche, panneau Actions | `test_a04_*`, `test_api_file_multipart_and_errors` |
| A05 Modifier la notice | `update_document` | `PATCH …/{id}` | Fiche, « Modifier la notice » | `test_a05_update_record` |
| A06 Clôturer | `close_document` | `POST …/{id}/close` | Fiche | `test_a06_*`, `test_api_lifecycle_and_due_list` |
| A07 Consulter, télécharger | `selectors.visible_documents`, `log_download` | `GET …/documents`, `…/{id}`, `…/{id}/download`, `…/{id}/history` | `/archives`, fiche, `/files/{id}` | `test_download_is_journaled`, `test_confidential_title_and_file_hidden`, `test_isolation`, web `test_a03_a07_*` |
| A08 Éligibles au sort final | `filter_documents(due=true)` | `GET …/documents?due=true` | `/archives?view=due` | `test_api_lifecycle_and_due_list` |
| A09 Détruire | `destroy_document` | `POST …/{id}/destroy_files` | Fiche, « Détruire » | `test_a09_*` (2), `test_dispose_needs_right`, web `test_a09_*` |
| A10 Conserver | `keep_document` | `POST …/{id}/keep` | Fiche | `test_a10_keep_and_review_rule` |
| A02 Stockage (fournisseur) | `save_storage_config`, `test_storage`, `use_local_storage`, `storage.for_entity/for_version` | `GET/POST /api/v1/archives/storage`, `…/test`, `…/use-local` | `/archives/storage` | `test_api_storage_needs_right`, add-ons `test_*` (S3 via moto, OneDrive, Drive, Box, Dropbox, WebDAV simulés) |
| A08 Bordereau d'élimination | `due_for_destruction`, `render_disposal_list` | `GET …/documents/disposal-list?entity=` | `/archives?view=due` | `test_api_disposal_list_pdf` |
| Antivirus à l'envoi | `files.check_upload`, `files.Scanner` | (dépôt multipart) | — | `addons/archives_antivirus_clamav/tests/test_clamav.py` (faux clamd, EICAR) |
| Add-on : joindre au courrier | `attach_to_mail` | `GET/POST /api/v1/correspondence/mails/{id}/documents` | Fiche courrier, « Pièces jointes » | `test_attach_*` (3), web `test_addon_attach_scan_to_a_mail` |

Transitions interdites : 9 cas dans `test_forbidden_on_non_active`, 2 dans `test_forbidden_final_action_on_active`, plus les refus de `test_a09_destroy_requires_reason_due_date_and_rule`.

## Résultats des contrôles (29/11/2026, configuration à 4 modules)

| Contrôle | Résultat |
|----------|----------|
| pytest (projet entier) | 250 réussis ; 16 tests web ignorés sans serveurs |
| pytest (archives + 7 add-ons) | 69 réussis ; 5 parcours web ignorés sans serveurs (`OMNI_E2E_URL`) |
| Tests web (4 modules) | 15 réussis ; 1 ignoré si le document de démonstration a déjà été détruit |
| Couverture | services 95 %, contrôle des fichiers 92 %, add-on 100 % |
| ruff, mypy (203 fichiers), `makemigrations --check`, `omni check-deps` | aucune erreur |
| `tsc`, ESLint, Prettier | aucune erreur |

## Sécurité des fichiers (OWASP)

- Type détecté sur le **contenu** (signature), pas sur l'extension ni sur le type déclaré par le navigateur ; une archive ZIP n'est acceptée que comme document bureautique.
- Taille maximale (20 Mo, `OMNI_MAX_UPLOAD_MB`), vérifiée par Django et par Next.js.
- Stockage sous un **chemin opaque** (`archives/<entité>/<document>/v<n>`) : le nom d'origine ne sert jamais de chemin.
- Les fichiers ne sont **jamais servis directement** : téléchargement par l'API (droits vérifiés, `Content-Disposition: attachment`, `X-Content-Type-Options: nosniff`), relayé par une route Next.js qui garde le jeton côté serveur.
- Destruction : fichiers effacés **après** validation de la transaction ; notice, empreintes et journal conservés.
- **Antivirus** : add-on ClamAV (`INSTREAM`), activé dès qu'un scanner est enregistré. Un fichier infecté est refusé (422) ; si l'antivirus ne répond pas, l'envoi est refusé (fail-closed) sauf `OMNI_SCAN_FAIL_OPEN=1`. L'élément « antivirus joignable » apparaît alors dans la liste de contrôle.
- **Identifiants de stockage** : chiffrés en base (Fernet, `OMNI_SECRETS_KEY`), jamais renvoyés par l'API ni journalisés ; les erreurs des fournisseurs sont tronquées et ne contiennent pas de secret. Un fournisseur n'est activé qu'après un test d'écriture/lecture/suppression réussi.

## Défauts trouvés et corrigés pendant le pipeline

| Où | Défaut | Correction |
|----|--------|------------|
| Tests | L'annotation `documents` entrait en conflit avec la relation du même nom | Renommée `documents_count` |
| Test N+1 | Une requête par version (auteur du dépôt) | `Prefetch` avec `select_related("uploaded_by")` |
| Parcours web | **React 19 vidait tous les formulaires après une erreur de validation** : l'utilisateur perdait sa saisie, dans tous les modules | Composant commun `ActionForm` : pas de remise à zéro sur erreur, remise à zéro sur succès, envoi sans JavaScript conservé ; appliqué aux 13 formulaires |
| Revue d'accessibilité | Plusieurs formulaires de rubrique sur une page : identifiants en double, libellés liés au mauvais champ | Prop `id` sur `Field`, `Select`, `TextArea` |
| mypy | Taille de fichier ou nom de fichier possiblement absents | Gérés |

## Points ouverts

1. **Validation des connecteurs avec de vrais comptes** : les add-ons de stockage sont testés contre des services simulés (moto pour S3, faux serveurs Graph/Drive/Box/Dropbox/WebDAV). Une recette par fournisseur reste à faire avec un compte réel et des droits limités (écriture/lecture/suppression sur un seul dossier ou bucket).
2. **Rotation de `OMNI_SECRETS_KEY`** : changer la clé exige de rechiffrer `StorageConfig.secrets_encrypted` (aucune commande fournie).
3. **Stockage partagé en grappe** : le disque local ne convient qu'à un serveur unique ; en cluster, activer un fournisseur externe.
4. **Recherche plein texte / OCR** : add-on « OCR avancé IA ».
5. **RLS PostgreSQL**, outils MCP : comme les autres modules.
