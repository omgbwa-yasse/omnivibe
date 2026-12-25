# Compétences de rédaction de l'assistant IA

L'assistant charge à la demande un savoir-faire de rédaction administrative, puis produit si besoin un vrai fichier.

| Code | Usage | Origine |
|---|---|---|
| mail-writer | lettres, notes de service, bordereaux, comptes rendus, procès-verbaux, rapports | auteur d'Omni |
| redaction-tdr | TDR, notes de cadrage, cahiers des charges, DAO, rapports d'avancement | auteur d'Omni |
| guide-pratique-pro | guides pratiques, manuels de formation | auteur d'Omni |
| qms-analysis | qualité ISO 9001 (audit, processus, actions correctives) | auteur d'Omni |
| humanizer | relecture pour un style naturel | Siqi Chen, licence MIT (library/humanizer/LICENSE) |
| word | document Word (.docx) téléchargeable | Omni |
| excel | classeur Excel (.xlsx) téléchargeable | Omni |

Outils IA : `skills_list`, `skill_load`, `skill_file`, `document_word`, `document_excel` (console 139 : `run <outil>`).
Les fichiers produits ne sont téléchargeables que par la personne pour qui ils ont été faits
(`/assistant/files/<id>`), puis supprimés après P01 jours (30). Aucune compétence de programmation.
